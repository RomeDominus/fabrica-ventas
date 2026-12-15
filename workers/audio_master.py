"""
MAESTRO DE AUDIO — sonoridad de entrega para redes.

El problema: una pieza a -21 dB de media suena floja al lado del siguiente vídeo del feed.
Las plataformas normalizan la reproducción (YouTube hacia ~-14 LUFS, TikTok y Reels por
medición comunitaria), así que entregar bajo = sonar bajo; entregar alto y aplastado = el
filtro lo baja igual y encima pierde transitorios.

Lo correcto y medible: **-14 LUFS integrado, pico real <= -1 dBTP** (aquí usamos -1.5 de
margen para el re-encode AAC del móvil). Se hace en dos pasadas de `loudnorm`: la primera
mide, la segunda aplica con los valores medidos (una sola pasada en modo dinámico cambia
la dinámica; en lineal solo aplica ganancia). Después se vuelve a medir para no fiarse.
"""
from __future__ import annotations

import json
import os
import re
import subprocess

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
OBJETIVO_LUFS = -14.0
TOPE_DBTP = -1.5


def medir(path: str) -> dict:
    """LUFS integrado y pico real medidos con ebur128 (la referencia de la industria)."""
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", path,
                        "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    texto = r.stderr
    i = re.findall(r"I:\s+(-?\d+\.\d+)\s+LUFS", texto)
    pico = re.findall(r"Peak:\s+(-?\d+\.\d+)\s+dBFS", texto)
    return {"lufs": float(i[-1]) if i else None,
            "pico_dbfs": float(pico[-1]) if pico else None}


def _primera_pasada(path: str, objetivo: float, tope: float, lra: float) -> dict | None:
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", path,
                        "-af", f"loudnorm=I={objetivo}:TP={tope}:LRA={lra}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    try:
        return json.loads(m[-1])
    except json.JSONDecodeError:
        return None


def normalizar(path: str, *, objetivo: float = OBJETIVO_LUFS, tope: float = TOPE_DBTP,
               lra: float = 7.0, bitrate: str = "192k") -> dict:
    """Lleva el archivo a la sonoridad de entrega sin tocar el vídeo (-c:v copy)."""
    antes = medir(path)
    if antes["lufs"] is None:
        return {"antes": antes, "despues": antes, "aplicado": False,
                "motivo": "no se pudo medir la sonoridad"}
    medido = _primera_pasada(path, objetivo, tope, lra)
    tmp = path + ".norm.mp4"
    if medido:
        cadena = (f"loudnorm=I={objetivo}:TP={tope}:LRA={lra}"
                  f":measured_I={medido['input_i']}:measured_TP={medido['input_tp']}"
                  f":measured_LRA={medido['input_lra']}:measured_thresh={medido['input_thresh']}"
                  f":offset={medido['target_offset']}:linear=true")
    else:
        cadena = f"loudnorm=I={objetivo}:TP={tope}:LRA={lra}"
    r = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", path,
                        "-af", cadena, "-c:v", "copy", "-c:a", "aac", "-b:a", bitrate,
                        "-ar", "48000", "-ac", "2", "-movflags", "+faststart", tmp],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(tmp):
        return {"antes": antes, "despues": antes, "aplicado": False,
                "motivo": (r.stderr or "ffmpeg falló")[-200:]}
    despues = medir(tmp)
    # Solo se acepta si de verdad se acercó al objetivo; si empeoró, se descarta.
    if despues["lufs"] is None or abs(despues["lufs"] - objetivo) > abs(antes["lufs"] - objetivo):
        os.remove(tmp)
        return {"antes": antes, "despues": antes, "aplicado": False,
                "motivo": "la normalización no mejoró la medición"}
    os.replace(tmp, path)
    return {"antes": antes, "despues": despues, "aplicado": True,
            "objetivo_lufs": objetivo, "tope_dbtp": tope,
            "ganancia_db": round(despues["lufs"] - antes["lufs"], 2)}


def evaluar(medicion: dict) -> dict:
    """Para el QA: ¿cumple lo que piden las plataformas?"""
    lufs, pico = medicion.get("lufs"), medicion.get("pico_dbfs")
    return {"lufs_ok": lufs is not None and -16.0 <= lufs <= -12.0,
            "pico_ok": pico is not None and pico <= -1.0,
            "lufs": lufs, "pico": pico}
