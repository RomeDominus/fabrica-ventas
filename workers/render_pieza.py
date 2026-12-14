#!/usr/bin/env python3
"""Renderiza UNA pieza de la entrega a partir del manifiesto.

Diseñado para correr dentro de un job de GitHub Actions (4 vCPU / 16 GB).
El paralelismo lo da el workflow: 20 jobs, un manifiesto, cero coordinación.

Uso:  python3 workers/render_pieza.py --manifiesto entrega.json --id pieza-03
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

SALIDA = "salida"


def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:                                   # entorno sin ffmpeg del sistema
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        sys.exit("ffmpeg no disponible")


def correr(cmd: list[str]) -> None:
    print("»", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def render(pieza: dict) -> str:
    os.makedirs(SALIDA, exist_ok=True)
    destino = os.path.join(SALIDA, f"{pieza['id']}.mp4")
    ancho, alto = pieza.get("resolucion", [1280, 720])
    dur = float(pieza.get("duracion_s", 5))

    entrada = pieza.get("imagen")
    filtros = []

    if entrada and os.path.exists(entrada):
        # movimiento lento (Ken Burns) sobre la lámina + grano sutil
        filtros.append(
            f"scale={int(ancho*1.15)}:-2,zoompan=z='min(zoom+0.0008,1.12)':"
            f"d={int(dur*24)}:s={ancho}x{alto}:fps=24,"
            f"noise=alls=6:allf=t+u,format=yuv420p"
        )
        src = ["-loop", "1", "-framerate", "24", "-t", str(dur), "-i", entrada]
    else:
        # sin imagen: degradado animado (siempre funciona, sirve de marcador)
        filtros.append(
            f"geq=r='40+80*sin(2*PI*T/6)':g='30+60*sin(2*PI*T/4+1)':b='70+70*sin(2*PI*T/3+2)',"
            f"format=yuv420p"
        )
        src = ["-f", "lavfi", "-i", f"color=c=black:s={ancho}x{alto}:d={dur}:r=24"]

    if pieza.get("texto"):
        texto = pieza["texto"].replace(":", r"\:").replace("'", "")
        filtros.append(
            f"drawtext=text='{texto}':fontcolor=white:fontsize={int(alto*0.06)}:"
            f"x=(w-text_w)/2:y=h*0.82:box=1:boxcolor=black@0.45:boxborderw=14"
        )

    filtro = ",".join(filtros)
    audio = pieza.get("audio")
    cmd = [ffmpeg(), "-y", *src]
    if audio and os.path.exists(audio):
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-shortest",
                "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-vf", filtro, "-t", str(dur), "-c:v", "libx264", "-preset", "medium",
            "-crf", "20", "-g", "48", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", destino]
    correr(cmd)
    return destino


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifiesto", default="entrega.json")
    ap.add_argument("--id")
    ap.add_argument("--listar", action="store_true")
    a = ap.parse_args()

    with open(a.manifiesto, encoding="utf-8") as f:
        man = json.load(f)
    piezas = man["piezas"]

    if a.listar:
        print(json.dumps([p["id"] for p in piezas]))
        return
    if not a.id:
        sys.exit("--id es obligatorio salvo con --listar")

    pieza = next((p for p in piezas if p["id"] == a.id), None)
    if not pieza:
        sys.exit(f"pieza {a.id} no está en el manifiesto")

    salida = render(pieza)
    tam = os.path.getsize(salida)
    print(f"OK {salida} ({tam/1024:.0f} KB)")
    # resumen para el artefacto
    with open(os.path.join(SALIDA, f"{pieza['id']}.json"), "w", encoding="utf-8") as f:
        json.dump({"id": pieza["id"], "archivo": salida, "bytes": tam,
                   "duracion_s": pieza.get("duracion_s", 5)}, f)


if __name__ == "__main__":
    main()
