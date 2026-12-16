#!/usr/bin/env python3
"""
ÚLTIMA RONDA EN EL PURGATORIO — v2, con dirección de verdad.

Cambios frente a la v1 (que era foto con zoom):
- **Paralaje 2.5D**: cada plano se separa en sujeto y fondo (GrabCut + inpaint) y las capas
  se mueven a distinta velocidad → efecto *Cinematic Photo*.
- **Labios**: la boca de los primeros planos se abre con la envolvente del diálogo real.
- **Parpadeo**: cada 3-4 s, para que los personajes parezcan vivos.
- **Cámara en mano**: deriva suave, no zoom robótico.
- Guion reescrito con giro (ver GUION_LITERARIO.md) y diálogo real entre dos personajes.
"""
from __future__ import annotations

import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar
import actuacion  # noqa: E402

FF = None
BASE = "/home/user/cortometraje"
BUILD = f"{BASE}/build2"
SALIDAS = "/home/user/salidas"
FPS = 24
W, H = 1280, 720

VOCES = {"mara": "es-CR-MariaNeural", "hombre": "es-CR-JuanNeural"}
FUENTE_T = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"

# cada plano: plato, segundos, movimiento, boca (True/False), líneas [(quién, texto, t_relativo, propia)]
PLANOS = [
    # Apertura: Tomás en la puerta del diner. Sin diálogo; toda la actuación es cuerpo
    # (respiración, parpadeo, mirada) — el hook de los primeros 3 s (GRAMATICA_2026.md).
    dict(plato="plates3/puerta.jpg", dur=5.0, mov="in", boca=False, lineas=[]),
    dict(plato="plates/s1_dialogo.jpg", dur=8.0, mov="der", boca=False, lineas=[]),
    dict(plato="plates2/mara_medio.jpg", dur=12.0, mov="in", boca=True, lineas=[
        ("mara", "¿Viste a mi hermano? Se llama Tomás.", 0.9, True),
        ("hombre", "Anoche acá no entró nadie.", 6.2, False)]),
    dict(plato="plates/s7_barman.jpg", dur=12.0, mov="in", boca=True, lineas=[
        ("hombre", "Su camioneta está afuera. Eso ya lo vi.", 0.8, True),
        ("mara", "Entonces alguien la manejó hasta acá.", 7.0, False)]),
    dict(plato="plates2/taza.jpg", dur=6.0, mov="in", boca=False, lineas=[
        ("mara", "¿Y esa mancha de tu delantal?", 0.6, False)]),
    dict(plato="plates2/mano_gris.jpg", dur=6.0, mov="fijo", boca=False, lineas=[
        ("hombre", "Café.", 0.8, False)]),
    dict(plato="plates2/mara_final.jpg", dur=10.0, mov="in", boca=True, lineas=[
        ("mara", "Tomás no toma café.", 0.8, True),
        ("hombre", "Vos tampoco.", 6.0, False)]),
    dict(plato="plates2/mano_gris.jpg", dur=6.0, mov="fijo", boca=False, lineas=[],
         congelar=True, credito="ULTIMA RONDA EN EL PURGATORIO\n\nDIRECTED BY ANDRÉS ROMERO"),
]


# Cajas medidas sobre cada placa (miradas una por una con rejilla). Haar falla con el
# barman (maquillaje + grano) y devolvía una caja en el centro del cuadro: la boca se
# abría EN EL DELANTAL. Aquí van fijas y comprobadas.
PLACAS = {
    # `puerta.jpg` calibrada con FaceLandmarker (cortometraje/calibrar.py), no a ojo.
    "plates3/puerta.jpg":     dict(boca=(653, 234, 39, 40), k=1.0, cara=(592, 142, 120, 120), retardo=0,
                                   ojos=[(622, 181, 19, 7), (659, 174, 21, 9)], desenfoque=3),
    # `retardo`: fotogramas que se atrasa (o adelanta, si es negativo) la boca para
    # cuadrar con el audio. Medido plano por plano con qa/qa_perfecto.py (ver QA v6).
    "plates2/mara_medio.jpg": dict(boca=(654, 270, 74, 58), k=1.15, cara=(571, 147, 168, 168), retardo=2,
                                   ojos=[(605, 198, 36, 28), (682, 196, 36, 28)], desenfoque=2),
    "plates/s7_barman.jpg":   dict(boca=(775, 458, 150, 95), k=0.90, cara=(610, 55, 430, 430), retardo=-2,
                                   ojos=[(705, 215, 58, 40), (885, 205, 58, 38)], desenfoque=2),
    "plates2/mara_final.jpg": dict(boca=(690, 462, 150, 100), k=0.80, cara=(432, 38, 523, 523), retardo=-2,
                                   ojos=[(555, 215, 56, 42), (768, 218, 56, 42)], desenfoque=3),
}


# Parámetros que decide el cerebro (qa/cerebro.py) tras medir. Si no existen, se usan
# los valores históricos: el rodaje nunca depende de que el cerebro haya corrido.
import json as _json
PARAMS = {}
try:
    with open(os.path.join(BASE, "parametros.json")) as _f:
        PARAMS = _json.load(_f)
except Exception:
    PARAMS = {}
PROFUNDO = PARAMS.get("paralaje", {}).get("metodo") == "profundidad"
GRANO = float(PARAMS.get("grano", {}).get("valor", 0.0))
# Mandos que el reparador (qa/reparar.py) puede mover tras medir. Si no existen, los
# valores históricos: el rodaje nunca depende de que el cerebro haya corrido.
K_CAMARA = float(PARAMS.get("camara", {}).get("amplitud", 1.0))
K_SIGMA = float(PARAMS.get("foco", {}).get("sigma", 1.4))
K_PARPADEO = float(PARAMS.get("grado", {}).get("parpadeo", 0.012))
K_ARANIAZO = float(PARAMS.get("grado", {}).get("araniazo", 0.09))


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"falló {' '.join(cmd)[:140]}\n{r.stderr[-600:]}")
    return r


def ffmpeg_exe() -> str:
    global FF
    if FF is None:
        import imageio_ffmpeg
        FF = imageio_ffmpeg.get_ffmpeg_exe()
    return FF


def voz_a_wav(texto: str, voz: str, destino: str) -> str:
    import asyncio
    import edge_tts
    mp3 = destino.replace(".wav", ".mp3")

    async def _f():
        await edge_tts.Communicate(texto, voz).save(mp3)
    asyncio.run(_f())
    sh([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000", "-ac", "1", destino])
    return destino


def duracion_wav(path: str) -> float:
    import wave
    with wave.open(path, "rb") as f:
        return f.getnframes() / float(f.getframerate())


def cara_y_boca(img: np.ndarray):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    caras = cas.detectMultiScale(gris, 1.08, 5, minSize=(140, 140))
    if len(caras) == 0:
        # respaldo: boca en el centro-bajo del cuadro (los primeros planos están centrados)
        return None, (int(W * 0.40), int(H * 0.52), int(W * 0.20), int(H * 0.16)), []
    x, y, w, h = max(caras, key=lambda c: c[2] * c[3])
    caja = (int(x + w * 0.5 - w * 0.20), int(y + h * 0.72 - h * 0.13), int(w * 0.40), int(h * 0.26))
    return (x, y, w, h), caja, animar.detectar_ojos(img, (x, y, w, h))


def grado_ffmpeg() -> str:
    """Tratamiento de película, igual que en la v1 pero aplicado al plano ya animado."""
    return (
        # Medido en `puerta.jpg`: el grado anterior dejaba la cara en luma 35,6 sobre una
        # placa de 49,8 (el vignette y el contraste se comían la luz del rostro). Con
        # gamma 1,10 y viñeta PI/5.6 la cara queda en 52,7 (+6 % sobre placa) y el cuadro
        # conserva el aire nocturno (23,8 → 38,5).
        "eq=saturation=1.18:contrast=1.08:brightness=0.02:gamma=1.10,"
        "noise=alls=11:allf=t+u,vignette=PI/5.6,"
        # arañazo de película: bajado de 0,14 a 0,09 (la autopsia medía parpadeo de luz
        # 0,022-0,030 en 4 planos: más que textura, se leía como mal encode)
        f"drawbox=x='mod(t*263,iw)':y=0:w=1:h=ih:color=white@{K_ARANIAZO}:t=fill:"
        "enable='lt(mod(t,6.1),0.35)',"
        f"drawbox=x=0:y=0:w=iw:h=ih:color=white@{K_PARPADEO}:t=fill:"
        "enable='lt(mod(t,0.41),0.025)',"
        "format=yuv420p"
    )


def _seg_por_texto(texto: str) -> float:
    return max(1.7, min(4.6, 0.075 * len(texto) + 0.8))


def subtitulos(carpeta: str, plano_i: int, lineas, t_ini: float) -> str:
    """Quema el diálogo en pantalla, como un subtítulo de cine (no karaoke).
    Sin esto el espectador oye hablar pero no sabe quién dice qué."""
    cadena = []
    for j, (quien, texto, t, _propia) in enumerate(lineas):
        ini = t
        fin = t + _seg_por_texto(texto)
        txt = f"{carpeta}/sub_{plano_i}_{j}.txt"
        import textwrap
        lineas_txt = textwrap.fill(texto, 46)
        open(txt, "w", encoding="utf-8").write(lineas_txt)
        cadena.append(
            "drawtext=textfile='" + txt + "':fontfile='" + FUENTE_T + "'"
            ":fontcolor=0xF6EFE2:fontsize=27:line_spacing=8"
            ":borderw=2:bordercolor=black@0.85"
            ":box=1:boxcolor=black@0.28:boxborderw=12"
            ":x=(w-text_w)/2:y=h-118"
            f":enable='between(t,{ini:.2f},{fin:.2f})'")
    return ",".join(cadena) + "," if cadena else ""


def render_plano(i: int, p: dict, capas_cache: dict) -> str:
    img = animar.cargar(os.path.join(BASE, p["plato"]), W, H)
    clave = p["plato"]
    global profundidad_mod
    if PROFUNDO:
        import profundidad as PROF
        profundidad_mod = PROF
        if clave not in capas_cache:
            D = PROF.profundidad(img, clave.replace("/", "_"))
            capas_cache[clave] = ("profundidad", D)
            print(f"    · profundidad {p['plato']} (Depth Anything V2, cpu)")
        _, D = capas_cache[clave]
    elif clave not in capas_cache:
        fg, bg = animar.separar(img)
        d = PLACAS.get(clave, {})
        bg = animar.desenfocar_fondo(bg, d.get("desenfoque", 0))
        capas_cache[clave] = (fg, bg)
        print(f"    · capas separadas: {p['plato']} (GrabCut + inpaint + foco)")
    fg, bg = capas_cache[clave]

    d = PLACAS.get(clave)
    if d:
        bx, by, bw, bh = d["boca"]
        caja = (bx - bw // 2, by - bh // 2, bw, bh)
        ojos = [tuple(int(v) for v in o) for o in d["ojos"]]
        k_boca = float(d["k"])
    else:
        _, caja, ojos = cara_y_boca(img)
        k_boca = 1.0

    alpha = fg[..., 3:4] if not PROFUNDO else None

    # --- audio de cada réplica (se usa para la envolvente y para Wav2Lip) ---
    env = np.zeros(int(p["dur"] * FPS), np.float32)
    wavs = {}
    for (quien, texto, t, propia) in p["lineas"]:
        wav = f"{BUILD}/linea_{i}_{int(t * 10)}.wav"
        voz_a_wav(texto, VOCES[quien], wav)
        wavs[(quien, texto, t)] = wav
        if propia and p["boca"]:
            env = np.maximum(env, animar.envolvente(wav, FPS, p["dur"], t))

    # --- Wav2Lip de verdad (ONNX en CPU). Si no está, cae al método procedural ---
    boca_w2l: dict[int, np.ndarray] = {}      # solo el parche de boca, no el cuadro entero
    usa_w2l = False
    if p["boca"] and d and d.get("cara"):
        try:
            import wav2lip_onnx as W2L
            W2L.sesion()
            usa_w2l = True
            for (quien, texto, t, propia) in p["lineas"]:
                if not propia:
                    continue
                wav = wavs[(quien, texto, t)]
                n_lip = int(round(duracion_wav(wav) * FPS))
                # máscara + ganancia + retardo medidos con landmarks (qa/qa_perfecto.py):
                # el modelo mira una ventana de mel de 200 ms hacia delante → la boca
                # adelantaba el sonido 83 ms (2 fotogramas) y abría poco (MAR 0,076).
                mp = W2L.mascara_desde_boca(tuple(d["boca"]), tuple(d["cara"]), img.shape)
                caja_parche = W2L.caja_parche(img, tuple(d["cara"]))
                trozos = W2L.hablar(img, tuple(d["cara"]), wav, fps=FPS,
                                    n_frames=n_lip, progreso=None,
                                    ganancia=1.30, grano=GRANO,
                                    retardo_frames=int(d.get("retardo", 2)),
                                    devolver_parche=True, **mp)
                k0 = int(round(t * FPS))
                for j, fr in enumerate(trozos):
                    if k0 + j < int(p["dur"] * FPS):
                        boca_w2l[k0 + j] = fr
                print(f"    · wav2lip {quien}: {len(trozos)} fotogramas · retardo "
                      f"{d.get('retardo', 2):+d} f · mascara cy {mp['m_cy']:.2f} · «{texto[:32]}…»")
        except Exception as e:
            print(f"    · wav2lip no disponible ({type(e).__name__}: {str(e)[:70]}) → procedural")

    n = int(p["dur"] * FPS)
    carpeta = f"{BUILD}/f{i:02d}"
    os.makedirs(carpeta, exist_ok=True)
    primero = None
    for k in range(n):
        prog = (k / max(n - 1, 1))
        if p.get("congelar") and primero is not None:
            cuadro = primero
        else:
            if PROFUNDO:
                if k in boca_w2l:
                    base = img.copy()
                    px, py, pw, ph = caja_parche
                    base[py:py + ph, px:px + pw] = boca_w2l[k]
                else:
                    base = img
                capa = profundidad_mod.cuadro(base, D, p["mov"], k, n, intensidad=K_CAMARA)
                # con cara calibrada la elipse protege el rostro y el fondo puede
                # desenfocarse más; en un plano de detalle (sin cara) el desenfoque tiene
                # que ser más suave o el sujeto se va con el fondo (medido: 0,38 → 0,74)
                _sig = K_SIGMA if (d and d.get("cara")) else min(K_SIGMA, 1.05)
                cuadro = profundidad_mod.desenfocar_por_profundidad(
                    capa, D, _sig, cara=(d["cara"] if d else None))
            else:
                capa_fg = fg
                if k in boca_w2l:
                    capa_fg = np.concatenate([boca_w2l[k].astype(np.float32), alpha], axis=2)
                cuadro = animar.paralaje(capa_fg, bg, W, H, p["mov"], prog, k).astype(np.uint8)
            if p["boca"] and not usa_w2l and env[k] > 0.02:
                cuadro = animar.abrir_boca(cuadro, caja, float(env[k]) * k_boca)
            # ACTUACIÓN: respiración, parpadeo humano, sacadas, cabeceo con inercia y
            # acentos en la sílaba fuerte (ver cortometraje/actuacion.py). Sustituye al
            # metrónomo fijo de parpadeo cada 3,4 s.
            if ojos or p["boca"]:
                cuadro = actuacion.actuar(cuadro, k, n, None, env, ojos=ojos)
            if k == 0:
                primero = cuadro.copy()
        cv2.imwrite(f"{carpeta}/{k:05d}.png", cuadro)

    salida = f"{BUILD}/p{i:02d}.mp4"
    # unsharp suave: recupera el filo que se pierde al remuestrear y al codificar
    # (la autopsia medía planos a 0,16 de la nitidez de su placa)
    vf = ("unsharp=5:5:0.70:3:3:0.30," + subtitulos(BUILD, i, p["lineas"], 0.0)
          + grado_ffmpeg())
    if p.get("credito"):
        txt = f"{BUILD}/cred{i}.txt"
        open(txt, "w", encoding="utf-8").write(p["credito"])
        vf = ("drawtext=textfile='" + txt + "':fontfile='" + FUENTE_T +
              f"':fontcolor=0xF2E4C8:fontsize=32:line_spacing=16:x=(w-text_w)/2:y=h-190:"
              "borderw=2:bordercolor=black@0.8:enable='gt(t,1.2)'," + vf)
    sh([ffmpeg_exe(), "-y", "-loglevel", "error", "-framerate", str(FPS),
        "-i", f"{carpeta}/%05d.png", "-vf", vf, "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", salida])
    return salida


def musica_y_ambiente(dur_total: float) -> dict:
    """Jukebox roto (acorde menor con trémolo), zumbido de neón y sala."""
    juke = f"{BUILD}/m_juke.wav"
    sh([ffmpeg_exe(), "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", f"sine=frequency=98:duration={dur_total:.1f}",
        "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={dur_total:.1f}",
        "-f", "lavfi", "-i", f"sine=frequency=196:duration={dur_total:.1f}",
        "-filter_complex",
        "[0:a][1:a][2:a]amix=inputs=3:duration=first,tremolo=f=5.2:d=0.9,"
        "lowpass=f=900,aecho=0.8:0.7:220:0.25,volume=0.13,tremolo=f=0.33:d=0.2",
        "-ar", "48000", juke])
    sala = f"{BUILD}/m_sala.wav"
    sh([ffmpeg_exe(), "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", f"anoisesrc=d={dur_total:.1f}:color=brown:a=0.25",
        "-af", "lowpass=f=420,volume=0.20", "-ar", "48000", sala])
    neon = f"{BUILD}/m_neon.wav"
    sh([ffmpeg_exe(), "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", f"sine=frequency=120:duration={dur_total:.1f}",
        "-af", "volume=0.05,tremolo=f=0.7:d=0.6", "-ar", "48000", neon])
    return {"juke": juke, "sala": sala, "neon": neon}


def montaje(clips: list[str], t_global: float, lineas_globales, nombre: str) -> str:
    """Une los planos y mezcla voz + jukebox + sala + neón.
    Va aparte de `main` porque en esta máquina (2 GB) hacer el montaje en el MISMO proceso
    que el render revienta por memoria (exit 137): el render deja los p*.mp4 y aquí se
    monta en un proceso limpio."""
    lista = f"{BUILD}/lista.txt"
    with open(lista, "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")
    mudo = f"{BUILD}/mudo.mp4"
    sh([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
        "-i", lista, "-c", "copy", mudo])
    print(f"  montaje: {t_global:.1f} s · {len(lineas_globales)} líneas")
    entradas, filtros, etiquetas = [], [], []
    for j, (quien, texto, t_abs) in enumerate(lineas_globales):
        wav = f"{BUILD}/mix_{j}.wav"
        voz_a_wav(texto, VOCES[quien], wav)
        entradas += ["-i", wav]
        ms = int(t_abs * 1000)
        filtros.append(f"[{j}:a]aresample=48000,adelay={ms}|{ms},volume=1.0[v{j}]")
        etiquetas.append(f"[v{j}]")
    amb = musica_y_ambiente(t_global)
    n = len(lineas_globales)
    entradas += ["-i", amb["juke"], "-i", amb["sala"], "-i", amb["neon"]]
    filtros.append(f"[{n}:a]volume=1.0[mj]")
    filtros.append(f"[{n + 1}:a]volume=1.0[ms]")
    filtros.append(f"[{n + 2}:a]volume=1.0[mn]")
    filtros.append("".join(etiquetas) + f"[mj][ms][mn]amix=inputs={n + 3}:normalize=0:"
                                        f"duration=longest[mix]")
    filtros.append(f"[mix]apad,atrim=0:{t_global:.3f},asetpts=N/SR/TB[out]")
    pista = f"{BUILD}/mix.wav"
    sh([ffmpeg_exe(), "-y", *entradas, "-filter_complex", ";".join(filtros),
        "-map", "[out]", "-ar", "48000", "-ac", "2", pista])
    os.makedirs(SALIDAS, exist_ok=True)
    final = f"{SALIDAS}/{nombre}.mp4"
    sh([ffmpeg_exe(), "-y", "-i", mudo, "-i", pista, "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", final])
    sys.path.insert(0, "/home/user/fabrica_ventas/workers")
    import audio_master
    r = audio_master.normalizar(final)
    print(f"  audio: {r['antes']['lufs']} → {r['despues']['lufs']} LUFS · "
          f"pico {r['despues']['pico_dbfs']}")
    print(f"  LISTO → {final} · {os.path.getsize(final) / 1048576:.1f} MB")
    return final


def main(solo: list[int] | None = None, nombre: str = "ULTIMA_RONDA_v2_16x9",
         build_dir: str | None = None):
    global BUILD
    idx = solo if solo else list(range(1, len(PLANOS) + 1))
    if build_dir:
        BUILD = build_dir
    elif solo:
        BUILD = f"{BASE}/build2_t{idx[0]}_{idx[-1]}"
    os.makedirs(BUILD, exist_ok=True)
    ffmpeg_exe()
    capas_cache: dict = {}
    clips, t_global = [], 0.0
    lineas_globales = []
    for i in idx:
        p = PLANOS[i - 1]
        print(f"  plano {i}/{len(PLANOS)} · {os.path.basename(p['plato'])} · {p['mov']}")
        clips.append(render_plano(i - 1, p, capas_cache))
        for (quien, texto, t, _propia) in p["lineas"]:
            lineas_globales.append((quien, texto, t_global + t))
        t_global += p["dur"]
    montaje(clips, t_global, lineas_globales, nombre)


if __name__ == "__main__":
    # uso: python3 rodar2.py --planos 1-7 --nombre TANDA1
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--planos", default="", help="rango 1-7 o lista 1,2,5")
    ap.add_argument("--nombre", default="ULTIMA_RONDA_v2_16x9")
    ap.add_argument("--build", default="", help="carpeta de build (para regrabar planos sueltos)")
    a = ap.parse_args()
    sel = None
    if a.planos:
        if "-" in a.planos:
            x, y = a.planos.split("-")
            sel = list(range(int(x), int(y) + 1))
        else:
            sel = [int(v) for v in a.planos.split(",") if v]
    main(sel, a.nombre, a.build or None)
