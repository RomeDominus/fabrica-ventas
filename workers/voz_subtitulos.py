#!/usr/bin/env python3
"""Voz en off gratis (edge-tts) con subtítulos sincronizados sin GPU.

Truco central: en lugar de transcribir el audio para saber cuándo va cada frase,
se sintetiza LÍNEA A LÍNEA y se mide cada trozo con ffprobe. Así los tiempos del
subtítulo son exactos por construcción (0 error de alineación, 0 modelos).
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess

import edge_tts
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
VOZ_DEFECTO = "es-CR-MariaNeural"
# Voces verificadas contra edge_tts.list_voices() el 14-dic-2026 (45 voces es-*).
VOCES_ES = {
    "es-CR-MariaNeural": "F", "es-CR-JuanNeural": "M",
    "es-MX-DaliaNeural": "F", "es-MX-JorgeNeural": "M",
    "es-ES-ElviraNeural": "F", "es-ES-AlvaroNeural": "M",
    "es-AR-ElenaNeural": "F", "es-AR-TomasNeural": "M",
    "es-CO-SalomeNeural": "F", "es-CO-GonzaloNeural": "M",
    "es-US-PalomaNeural": "F", "es-US-AlonsoNeural": "M",
}
_ES_VALIDA = None


def normalizar_voz(v: str | None) -> str:
    """El LLM suele devolver una DESCRIPCIÓN ("voz femenina cálida"), no un id válido.
    Se resuelve contra la lista real de voces y, si no hay coincidencia, se usa la de casa."""
    global _ES_VALIDA
    if _ES_VALIDA is None:
        try:
            import asyncio as _a
            _ES_VALIDA = {x["ShortName"] for x in _a.run(edge_tts.list_voices()) if x["Locale"].startswith("es-")}
        except Exception:
            _ES_VALIDA = set(VOCES_ES)
    if v and v.strip() in _ES_VALIDA:
        return v.strip()
    t = (v or "").lower()
    fem = any(k in t for k in ("femen", "mujer", "female", "cálida", "calida", "suave"))
    mas = any(k in t for k in ("mascul", "hombre", "male", "grave", "profund"))
    if "mx" in t or "méxico" in t or "mexico" in t:
        return "es-MX-DaliaNeural" if fem else "es-MX-JorgeNeural"
    if "españa" in t or "castell" in t:
        return "es-ES-ElviraNeural" if fem else "es-ES-AlvaroNeural"
    if mas:
        return "es-CR-JuanNeural"
    return VOZ_DEFECTO if fem or not t else VOZ_DEFECTO
PAUSA = 0.28  # silencio entre líneas (s)


def _dur(path: str) -> float:
    r = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True)
    for l in r.stderr.splitlines():
        if "Duration:" in l:
            h, m, s = l.split("Duration:")[1].split(",")[0].strip().split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


async def _una_linea(texto: str, voz: str, rate: str, destino: str) -> float:
    com = edge_tts.Communicate(texto, voz, rate=rate)
    with open(destino, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
    return _dur(destino)


def sintetizar(lineas: list[dict], voz: str = VOZ_DEFECTO, salida_dir: str = "/home/user/build/voz") -> dict:
    """lineas: [{'voz': str, 'segundos': float, 'plano': str}] → audio único + SRT + tiempos."""
    os.makedirs(salida_dir, exist_ok=True)
    voz = normalizar_voz(voz)
    partes, cues, t = [], [], 0.0
    for i, l in enumerate(lineas):
        txt = (l.get("voz") or "").strip()
        if not txt:
            continue
        ritmo = l.get("ritmo") or ""
        rate = "+8%" if ritmo == "rápido" else ("-10%" if ritmo == "lento" else "+0%")
        mp3 = os.path.join(salida_dir, f"l{i:02d}.mp3")
        try:
            d = asyncio.run(_una_linea(txt, voz, rate, mp3))
        except Exception as e:
            print(f"  ! voz línea {i}: {str(e)[:120]}")
            continue
        if d <= 0.05:
            continue
        partes.append(mp3)
        cues.append({"i": i, "texto": txt, "inicio": round(t, 3), "fin": round(t + d, 3),
                     "segundos": round(d, 3), "plano": l.get("plano"), "archivo": mp3})
        t += d + PAUSA

    if not partes:
        raise RuntimeError("no se pudo sintetizar ninguna línea")

    # concatenar audio con silencios intercalados
    lista = os.path.join(salida_dir, "lista_audio.txt")
    with open(lista, "w") as f:
        for c in cues:
            f.write(f"file '{c['archivo']}'\n")
            f.write(f"file '{_silencio(salida_dir)}'\n")
    wav = os.path.join(salida_dir, "voz.wav")
    subprocess.run([FF, "-y", "-f", "concat", "-safe", "0", "-i", lista,
                    "-ar", "48000", "-ac", "2", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", wav],
                   capture_output=True, text=True, check=False)
    dur_total = _dur(wav)

    srt = os.path.join(salida_dir, "subtitulos.srt")
    with open(srt, "w", encoding="utf-8") as f:
        for n, c in enumerate(cues, 1):
            f.write(f"{n}\n{_ts(c['inicio'])} --> {_ts(c['fin'])}\n{c['texto']}\n\n")

    return {"audio": wav, "srt": srt, "cues": cues, "duracion_audio": round(dur_total, 3),
            "voz": voz}


def _silencio(d: str) -> str:
    p = os.path.join(d, "pausa.wav")
    if not os.path.exists(p):
        subprocess.run([FF, "-y", "-f", "lavfi", "-i",
                        f"anullsrc=r=48000:cl=stereo", "-t", str(PAUSA), p],
                       capture_output=True, text=True)
    return p


def _ts(s: float) -> str:
    h = int(s // 3600); m = int((s % 3600) // 60); sec = s % 60
    return f"{h:02d}:{m:02d}:{sec:06.3f}".replace(".", ",")


if __name__ == "__main__":
    demo = [{"voz": "Tu cafetería merece verse como huele.", "segundos": 3, "plano": "detalle"},
            {"voz": "Grabamos, editamos y entregamos listo para publicar.", "segundos": 4, "plano": "acción"}]
    r = sintetizar(demo)
    print(json.dumps({k: v for k, v in r.items() if k != "cues"}, indent=1, ensure_ascii=False))
    print(json.dumps(r["cues"], indent=1, ensure_ascii=False)[:400])
