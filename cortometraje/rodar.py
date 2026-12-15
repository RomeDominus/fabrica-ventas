#!/usr/bin/env python3
"""
ÚLTIMA RONDA EN EL PURGATORIO — rodaje del blueprint de 8 escenas.
Romero × Tarantino · 60 s · 1970s 35mm Technicolor · 4 fps (stop-motion)

El guion estaba escrito y no existía. Esto lo rueda:
- 8 fotogramas generados → movimiento Ken Burns con paso de 4 fps (el "240 frames" del guion).
- Tratamiento de película: saturación Technicolor, grano, viñeta, raya que cruza, parpadeo.
- Diálogo en español (edge-tts, dos voces), disparo y salpicadura sintetizados, jukebox roto.
- Rótulos de cine: título, "DIRECTED BY", créditos.
- Máster 16:9 + versión 9:16 + tira de control.
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
BASE = "/home/user/cortometraje"
PLATES = f"{BASE}/plates"
BUILD = f"{BASE}/build"
SALIDAS = "/home/user/salidas"

FUENTE_T = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
FUENTE_C = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

TITULO = "ULTIMA RONDA EN EL PURGATORIO"
SUBTITULO = "UN EXPLOITATION DE ROMERO x TARANTINO"
FICHA = "35MM · TECHNICOLOR · 4 FPS · 1970s"

# (fotograma, segundos, movimiento)  — 8 escenas × 6,5 s = 52 s + título + créditos = 60 s
ESCENAS = [
    ("s1_dialogo.jpg", 6.5, "in"),    # 1. El diálogo: plano secuencia
    ("s2_trunk.jpg", 6.5, "up"),      # 2. El trunk shot
    ("s3_split.jpg", 6.5, "in"),      # 3. La amenaza: split diopter
    ("s4_standoff.jpg", 6.5, "out"),  # 4. El mexican standoff
    ("s5_impacto.jpg", 6.5, "in"),    # 5. La explosión de violencia
    ("s6_baile.jpg", 6.5, "der"),     # 6. El baile de la muerte
    ("s7_barman.jpg", 6.5, "in"),     # 7. El barman revelado
    ("s8_final.jpg", 6.5, "freeze"),  # 8. El final sangriento
]
TITULO_S = 3.5
CREDITOS_S = 4.5
FPS_PELICULA = 4   # el guion pide 4 fps: 240 fotogramas en 60 s
FPS_CONTENEDOR = 24

# Diálogo: (escena que lo contiene, quién, texto)
DIALOGO = [
    (0, "barman", "¿Sabés cómo le dicen a una hamburguesa con queso en París?"),
    (2, "cliente", "No me importa cómo le dicen."),
    (3, "barman", "Le dicen Royale con queso."),
    (5, "cliente", "Vos no atendés acá, ¿verdad?"),
    (6, "barman", "Nunca atendí."),
]
VOCES = {"barman": "es-CR-JuanNeural", "cliente": "es-CR-MariaNeural"}


def sh(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"falló: {' '.join(cmd)[:160]}\n{r.stderr[-700:]}")


def voz(texto: str, voz_id: str, salida: str) -> str:
    import edge_tts

    async def _f():
        await edge_tts.Communicate(texto, voz_id).save(salida)

    asyncio.run(_f())
    return salida


def _dur(path: str) -> float:
    r = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True)
    import re
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0.0


def _grano_y_raya(W: int, H: int, dur: float) -> str:
    """Tratamiento de película: grano, rayas que cruzan y parpadeo de proyector."""
    raya_x = f"mod(t*{W * 0.19:.0f},{W})"
    return (
        f"eq=saturation=1.22:contrast=1.14:brightness=-0.015,"
        f"noise=alls=16:allf=t+u,vignette=PI/4.4,"
        # raya vertical: aparece a ratos y cruza la pantalla
        f"drawbox=x='{raya_x}':y=0:w=1:h={H}:color=white@0.16:t=fill:"
        f"enable='lt(mod(t,5.3),0.45)',"
        # parpadeo de proyector: un velo blanco de 1 fotograma cada ~0,37 s
        f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.035:t=fill:enable='lt(mod(t,0.37),0.028)'"
    )


def escena(nombre: str, dur: float, mov: str, W: int, H: int, idx: int) -> str:
    """Fotograma → plano con movimiento, a 4 fps reales (paso de stop-motion)."""
    src = os.path.join(PLATES, nombre)
    dst = os.path.join(BUILD, f"e{idx:02d}.mp4")
    subir = int(max(W, H) * 1.25)     # entero: zoompan no acepta "1600.0x1600.0"
    if mov == "in":
        z = f"min(zoom+0.00055,1.14)"
    elif mov == "out":
        z = f"if(lte(zoom,1.0),1.14,max(1.001,zoom-0.00055))"
    else:
        z = f"min(zoom+0.00040,1.10)"
    if mov == "up":
        x, y = "'iw/2-(iw/zoom/2)'", f"'max(0,ih-(ih/zoom)-(ih*0.0009*on))'"
    elif mov == "der":
        x, y = f"'min(iw-(iw/zoom),iw*0.0009*on)'", "'ih/2-(ih/zoom/2)'"
    else:
        x, y = "'iw/2-(iw/zoom/2)'", "'ih/2-(ih/zoom/2)'"

    # 1) se encuadra al tamaño final con un 25 % de margen para que el zoom no enseñe bordes
    # 2) zoompan mueve dentro de ese lienzo y entrega a 4 fps (paso de stop-motion)
    # 3) se sube a 24 fps duplicando fotogramas: el salto de 4 fps se conserva
    vw, vh = int(W * 1.25), int(H * 1.25)
    vf = (
        f"scale={vw}:{vh}:force_original_aspect_ratio=increase,crop={vw}:{vh},"
        f"zoompan=z='{z}':x={x}:y={y}:d=1:s={W}x{H}:fps={FPS_PELICULA},"
        f"fps={FPS_CONTENEDOR},"
        f"{_grano_y_raya(W, H, dur)},format=yuv420p"
    )
    if mov == "freeze":
        # el final se congela: imagen fija, como el exploitation manda
        vf = vf.replace(f"fps={FPS_CONTENEDOR},", "")
    sh([FF, "-y", "-loop", "1", "-i", src, "-t", f"{dur:.3f}", "-vf", vf,
        "-r", str(FPS_CONTENEDOR), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", dst])
    return dst


def rotulo(texto: str, dur: float, W: int, H: int, idx: int, *, principal: bool,
           pie: str = "") -> str:
    """Rótulo de cine (título o créditos) sobre negro con el mismo grano."""
    dst = os.path.join(BUILD, f"r{idx:02d}.mp4")
    cap = os.path.join(BUILD, f"t{idx:02d}.txt")
    with open(cap, "w", encoding="utf-8") as f:
        f.write(texto)
    px = int(min(H * 0.075, W * 0.085)) if principal else int(min(H * 0.042, W * 0.05))
    vf = (
        f"drawtext=textfile='{cap}':fontfile='{FUENTE_T}':fontcolor=0xF2E4C8:fontsize={px}:"
        f"line_spacing={int(px * 0.35)}:x=(w-text_w)/2:y=(h-text_h)/2-{int(H * 0.06)},"
    )
    if pie:
        capd = os.path.join(BUILD, f"p{idx:02d}.txt")
        with open(capd, "w", encoding="utf-8") as f:
            f.write(pie)
        vf += (f"drawtext=textfile='{capd}':fontfile='{FUENTE_C}':fontcolor=0xE8B23A:"
               f"fontsize={int(px * 0.34)}:x=(w-text_w)/2:y=(h-text_h)/2+{int(H * 0.14)},")
    vf += _grano_y_raya(W, H, dur) + ",format=yuv420p"
    sh([FF, "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS_CONTENEDOR}",
        "-t", f"{dur:.3f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "20", "-pix_fmt", "yuv420p", dst])
    return dst


def efectos() -> dict:
    """Disparo, salpicadura y jukebox roto: sintetizados, sin muestras externas."""
    os.makedirs(BUILD, exist_ok=True)
    disparo = f"{BUILD}/fx_disparo.wav"
    sh([FF, "-y", "-f", "lavfi", "-i", "sine=frequency=58:duration=0.55",
        "-f", "lavfi", "-i", "anoisesrc=d=0.35:color=white:a=0.55",
        "-filter_complex", "[0:a]volume=0.9,afade=t=out:st=0.25:d=0.3[a];"
                           "[1:a]lowpass=f=1800,afade=t=out:st=0.05:d=0.3[b];"
                           "[a][b]amix=inputs=2:duration=first,volume=1.4",
        "-ar", "48000", disparo])
    sangre = f"{BUILD}/fx_sangre.wav"
    sh([FF, "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.4:color=pink:a=0.4",
        "-af", "highpass=f=900,lowpass=f=5200,volume=0.5,afade=t=out:st=0.1:d=0.3",
        "-ar", "48000", sangre])
    # jukebox roto: acorde menor con trémolo y filtro de altavoz viejo
    jukebox = f"{BUILD}/fx_jukebox.wav"
    sh([FF, "-y", "-f", "lavfi", "-i", f"sine=frequency=110:duration={TITULO_S + 52:.1f}",
        "-f", "lavfi", "-i", f"sine=frequency=164.81:duration={TITULO_S + 52:.1f}",
        "-f", "lavfi", "-i", f"sine=frequency=220:duration={TITULO_S + 52:.1f}",
        "-filter_complex",
        "[0:a][1:a][2:a]amix=inputs=3:duration=first,"
        "tremolo=f=6.5:d=0.85,lowpass=f=1100,highpass=f=90,"
        "volume=0.16,tremolo=f=0.4:d=0.25",
        "-ar", "48000", jukebox])
    return {"disparo": disparo, "sangre": sangre, "jukebox": jukebox}


def audio(final: str, dur_total: float, fx: dict) -> str:
    """Mezcla: diálogo manda, efectos puntúan, jukebox por debajo."""
    pista = f"{BUILD}/dialogo.wav"
    entradas, filtros, etiquetas = [], [], []
    t_base = TITULO_S
    for i, (esc, quien, texto) in enumerate(DIALOGO):
        p = voz(texto, VOCES[quien], f"{BUILD}/v{i}.mp3")
        entradas += ["-i", p]
        ini = t_base + esc * 6.5 + 0.6
        idx = len(entradas) // 2  # cada -i añade 2 elementos
        filtros.append(f"[{idx}:a]aresample=48000,adelay={int(ini * 1000)}|{int(ini * 1000)},"
                       f"volume=1.0[v{i}]")
        etiquetas.append(f"[v{i}]")
        print(f"    · {quien:<8} {_dur(p):.1f}s en {ini:.1f}s → «{texto[:42]}…»")

    entradas += ["-i", fx["disparo"], "-i", fx["sangre"], "-i", fx["jukebox"]]
    n = len(DIALOGO)
    t5 = t_base + 4 * 6.5 + 0.9
    t6 = t_base + 5 * 6.5 + 0.4
    filtros.append(f"[{n}:a]adelay={int(t5 * 1000)}|{int(t5 * 1000)},volume=1.0[dis]")
    filtros.append(f"[{n + 1}:a]adelay={int(t5 * 1000 + 120)}|{int(t5 * 1000 + 120)},"
                   f"volume=0.8[san]")
    filtros.append(f"[{n + 2}:a]adelay=0|0,volume=0.5[juk]")
    filtros.append("".join(etiquetas) + f"[dis][san][juk]amix=inputs={n + 3}:normalize=0:"
                                        f"duration=longest[mix]")
    filtros.append(f"[mix]apad,atrim=0:{dur_total:.3f},asetpts=N/SR/TB[out]")
    sh([FF, "-y", *entradas, "-filter_complex", ";".join(filtros),
        "-map", "[out]", "-ar", "48000", "-ac", "2", pista])
    sh([FF, "-y", "-i", final, "-i", pista, "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final.replace(".mp4", "_a.mp4")])
    return final.replace(".mp4", "_a.mp4")


def montar(W: int, H: int, etiqueta: str) -> str:
    os.makedirs(BUILD, exist_ok=True)
    piezas = [rotulo(f"{TITULO}", TITULO_S, W, H, 90, principal=True,
                     pie=f"{SUBTITULO}\n{FICHA}")]
    for i, (nombre, dur, mov) in enumerate(ESCENAS):
        piezas.append(escena(nombre, dur, mov, W, H, i))
        print(f"  escena {i + 1}/8 · {nombre} · {mov}")
    piezas.append(rotulo("DIRECTED BY\nANDRÉS ROMERO", CREDITOS_S, W, H, 91, principal=False,
                         pie="FOTOGRAFÍA: FÁBRICA STOP-MOTION · 2027"))

    lista = f"{BUILD}/lista_{etiqueta}.txt"
    with open(lista, "w") as f:
        for p in piezas:
            f.write(f"file '{p}'\n")
    mudo = f"{BUILD}/mudo_{etiqueta}.mp4"
    sh([FF, "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", mudo])
    fx = efectos()
    total = _dur(mudo)
    con_audio = audio(mudo, total, fx)
    os.makedirs(SALIDAS, exist_ok=True)
    final = f"{SALIDAS}/ULTIMA_RONDA_PURGATORIO_{etiqueta}.mp4"
    sh([FF, "-y", "-i", con_audio, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    return final


if __name__ == "__main__":
    sys.path.insert(0, "/home/user/fabrica_ventas/workers")
    import audio_master

    modo = sys.argv[1] if len(sys.argv) > 1 else "horizontal"
    W, H = (1280, 720) if modo == "horizontal" else (720, 1280)
    print(f"=== RODAJE {modo} · {W}x{H} · {len(ESCENAS)} escenas · {FPS_PELICULA} fps")
    f = montar(W, H, "16x9" if modo == "horizontal" else "9x16")
    r = audio_master.normalizar(f)
    print(f"  audio: {r['antes']['lufs']} → {r['despues']['lufs']} LUFS")
    print(f"  LISTO → {f} · {os.path.getsize(f) / 1048576:.1f} MB · {_dur(f):.1f} s")
