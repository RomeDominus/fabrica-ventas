#!/usr/bin/env python3
"""Monta un spot vertical u horizontal con material real + voz + subtítulos quemados.

Sin libass en este FFmpeg: los rótulos van con drawtext y textfile (sin infiernos de escapado).
El tamaño de letra se calcula desde el ancho útil, no desde el alto (bug corregido en el tráiler).
"""
from __future__ import annotations

import json
import os
import subprocess
import textwrap

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falló: {' '.join(cmd)[:200]}\n{(r.stderr or '')[-800:]}")
    return r


def _fuente_px(W: int, H: int) -> int:
    return int(min(H * 0.040, W * 0.058))


def _wrap(W: int, px: int) -> int:
    return max(16, int(0.88 * W / (0.58 * px)))


def _trozos(texto: str, dur: float, max_palabras: int = 2) -> list[tuple[str, float, float]]:
    """Parte la línea en trozos de 1-2 palabras y reparte su duración por longitud.
    Es la base de la tipografía cinética: cada trozo aparece cuando se dice."""
    palabras = texto.split()
    grupos = [" ".join(palabras[i:i + max_palabras]) for i in range(0, len(palabras), max_palabras)]
    if not grupos:
        return []
    # Un trozo no puede quedarse colgando de una palabra vacía ("DE LA", "CON", "Y").
    # Se pega al vecino: en pantalla se lee mejor y no parece un subtítulo roto.
    vacias = {"de", "del", "la", "el", "los", "las", "un", "una", "y", "o", "a", "en",
              "con", "por", "para", "que", "al", "se", "su", "más", "tu", "mi"}
    unidos = []
    for g in grupos:
        if unidos and (g.lower().strip("¡!¿?.,") in vacias
                       or unidos[-1].lower().strip("¡!¿?.,") in vacias):
            unidos[-1] = unidos[-1] + " " + g
        else:
            unidos.append(g)
    grupos = unidos
    total = sum(len(g) for g in grupos) or 1
    fuera, t = [], 0.0
    for g in grupos:
        d = dur * len(g) / total
        fuera.append((g, t, min(t + d, dur)))
        t += d
    return fuera


def segmento(clip: str, entrada: float, dur: float, W: int, H: int, fps: int, *,
             texto: str | None, grano: int, vineta: bool, zoom: float,
             color: str, tmp: str, idx: int, kinetic: bool = True) -> str:
    salida = os.path.join(tmp, f"seg{idx:03d}.mp4")
    px = _fuente_px(W, H)
    cadena = [
        f"scale={W}:{H}:force_original_aspect_ratio=increase",
        f"crop=w='iw/{zoom:.3f}':h='ih/{zoom:.3f}':x='(iw-ow)/2+6*sin(t/3.1)':y='(ih-oh)/2+4*cos(t/4.3)'",
        f"scale={W}:{H}",
    ]
    if color:
        cadena.append(color)
    if grano:
        cadena.append(f"noise=alls={grano}:allf=t+u")
    if vineta:
        cadena.append("vignette=PI/4.8")
    # ancla del subtítulo: nunca en la banda que tapa la interfaz de la app
    import diseno
    zs = diseno.zona_segura(W, H)
    ancla_sub = int(H * (1 - zs["abajo"] - 0.015))
    if texto and kinetic:
        # Tipografía cinética: un trozo cada vez, en dorado, con un pequeño golpe de
        # escala al entrar. Antes la línea entera se quedaba fija durante todo el plano.
        pxc = int(px * 1.45)
        for j, (trozo, a, b) in enumerate(_trozos(texto, dur)):
            capj = os.path.join(tmp, f"cap{idx:03d}_{j:02d}.txt")
            with open(capj, "w", encoding="utf-8") as f:
                f.write(textwrap.fill(trozo.upper(), max(_wrap(W, pxc) - 6, 12)))
            cadena.append(
                f"drawtext=textfile='{capj}':fontfile='{FONT}':fontcolor=0xFFE25C:fontsize={pxc}:"
                f"borderw=4:bordercolor=black@0.9:line_spacing=4:"
                f"x=(w-text_w)/2:y={ancla_sub}-text_h:"
                f"enable='between(t,{a:.3f},{b:.3f})'")
    elif texto:
        cap = os.path.join(tmp, f"cap{idx:03d}.txt")
        with open(cap, "w", encoding="utf-8") as f:
            f.write(textwrap.fill(texto, _wrap(W, px)))
        cadena.append(
            f"drawtext=textfile='{cap}':fontfile='{FONT}':fontcolor=white:fontsize={px}:"
            f"borderw=3:bordercolor=black@0.85:line_spacing=6:"
            f"x=(w-text_w)/2:y={ancla_sub}-text_h")
    cadena.append("format=yuv420p")
    sh([FF, "-y", "-ss", f"{max(entrada, 0):.3f}", "-t", f"{dur:.3f}", "-i", clip,
        "-an", "-vf", ",".join(cadena), "-r", str(fps), "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        salida])
    return salida


def tarjeta(texto: str, dur: float, W: int, H: int, fps: int, tmp: str, idx: int,
            piensa: str = "0x08090b") -> str:
    salida = os.path.join(tmp, f"seg{idx:03d}.mp4")
    px = int(_fuente_px(W, H) * 1.35)
    cap = os.path.join(tmp, f"cap{idx:03d}.txt")
    with open(cap, "w", encoding="utf-8") as f:
        f.write(textwrap.fill(texto, _wrap(W, px)))
    vf = (f"drawtext=textfile='{cap}':fontfile='{FONT}':fontcolor=white:fontsize={px}:"
          f"line_spacing=12:x=(w-text_w)/2:y=(h-text_h)/2,"
          f"fade=t=in:st=0:d=0.4,fade=t=out:st={max(dur - 0.5, 0):.2f}:d=0.5,format=yuv420p")
    sh([FF, "-y", "-f", "lavfi", "-i", f"color=c={piensa}:s={W}x{H}:r={fps}",
        "-t", f"{dur:.3f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", salida])
    return salida


def montar(cortes: list[dict], audio: str, salida: str, *, W=1080, H=1920, fps=30,
           grano=5, vineta=True, zoom=1.05, color="eq=contrast=1.05:saturation=0.98",
           tarjeta_final: str | None = None, creditos: str | None = None,
           objetivo: float | None = None, kinetic: bool = True,
           marca: dict | None = None, titular: str | None = None, lufs: float | None = -14.0,
           subtitulo: str | None = None, cierre: str | None = None,
           tmp: str = "/home/user/build/spot_tmp") -> dict:
    os.makedirs(tmp, exist_ok=True)
    for f in os.listdir(tmp):
        if f.endswith(".mp4"):
            os.remove(os.path.join(tmp, f))
    piezas = []
    if marca and titular:
        import diseno
        piezas.append(diseno.tarjeta_titulo(
            marca, titular, subtitulo or marca.get("claim", ""), 2.4, W, H, fps, tmp))
    for i, c in enumerate(cortes):
        if not c.get("clip") or not os.path.exists(c["clip"]):
            continue
        piezas.append(segmento(c["clip"], c.get("in", 0.0), c["segundos"], W, H, fps,
                               texto=c.get("texto"), grano=grano, vineta=vineta,
                               zoom=(c.get("zoom") or zoom), color=color, tmp=tmp, idx=i,
                               kinetic=kinetic))
    if cierre and marca:
        import diseno
        piezas.append(diseno.tarjeta_cierre(marca, cierre, 3.0, W, H, fps, tmp, creditos=creditos))
    elif tarjeta_final:
        piezas.append(tarjeta(tarjeta_final + ("\n\n" + creditos if creditos else ""),
                              2.6, W, H, fps, tmp, 900))
    if not piezas:
        raise RuntimeError("no hay cortes válidos para montar")
    lista = os.path.join(tmp, "lista.txt")
    with open(lista, "w") as f:
        for p in piezas:
            f.write(f"file '{p}'\n")
    mudo = os.path.join(tmp, "video_mudo.mp4")
    sh([FF, "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", mudo])
    # audio: se rellena con silencio hasta la duración objetivo (apad) y el vídeo se
    # recorta a ese objetivo. Antes, -shortest acortaba el vídeo a la voz y no se
    # respetaba la duración pedida en el brief (lo detectó el QA).
    cola = ["-af", "apad"]
    if objetivo:
        cola += ["-t", f"{objetivo:.3f}"]
    else:
        cola += ["-shortest"]
    dur_total = objetivo or medir(mudo).get("duracion") or 0
    filtros = []
    if marca:
        import diseno
        filtros = diseno.filtros_persistentes(marca, W, H, dur_total, tmp)
    orden_v = ["-map", "0:v:0", "-map", "1:a:0"]
    if filtros:
        orden_v += ["-vf", ",".join(filtros), "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "24", "-pix_fmt", "yuv420p"]
    else:
        orden_v += ["-c:v", "copy"]
    sh([FF, "-y", "-i", mudo, "-i", audio, *orden_v,
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
        *cola, "-movflags", "+faststart", salida])
    datos = medir(salida)
    if lufs:
        # sonoridad de entrega: -14 LUFS / -1.5 dBTP (dos pasadas medidas, no a ojo)
        import audio_master
        datos["audio_lufs"] = audio_master.normalizar(salida, objetivo=lufs)
        n = datos["audio_lufs"]
        if n.get("aplicado"):
            # el QA debe juzgar el archivo FINAL, no el de antes de subir la ganancia
            datos["db_pico_medido"] = n["despues"].get("pico_dbfs")
            datos["db_pico"] = n["despues"].get("pico_dbfs")
            datos["lufs_medido"] = n["despues"].get("lufs")
            print(f"  [Audio] {n['antes']['lufs']} → {n['despues']['lufs']} LUFS "
                  f"({n['ganancia_db']:+.1f} dB) · pico {n['despues']['pico_dbfs']} dBFS")
        else:
            print(f"  [Audio] sin cambios: {n.get('motivo')}")
    return datos


def medir(path: str) -> dict:
    info = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True).stderr
    d = {"archivo": path, "bytes": os.path.getsize(path)}
    for l in info.splitlines():
        if "Duration:" in l:
            h, m, s = l.split("Duration:")[1].split(",")[0].strip().split(":")
            d["duracion"] = round(int(h) * 3600 + int(m) * 60 + float(s), 3)
        if "Video:" in l and "x" in l:
            import re
            m = re.search(r"(\d{2,5})x(\d{2,5})", l)
            if m:
                d["ancho"], d["alto"] = int(m.group(1)), int(m.group(2))
            m = re.search(r"(\d+(?:\.\d+)?) fps", l)
            if m:
                d["fps"] = float(m.group(1))
        if "Audio: aac" in l:
            d["audio"] = "aac"
    vol = subprocess.run([FF, "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    for l in vol.splitlines():
        if "mean_volume:" in l:
            d["db_medio"] = float(l.split("mean_volume:")[1].replace("dB", "").strip())
        if "max_volume:" in l:
            d["db_pico"] = float(l.split("max_volume:")[1].replace("dB", "").strip())
    return d
