#!/usr/bin/env python3
"""
RODAJE FRESAS — la biblioteca de planos, una sola vez.

Cada placa se anima con lo que ya está medido y arreglado en el cortometraje: paralaje por
profundidad (Depth Anything V2), movimiento de cámara REAL con curva de suavizado (la
autopsia nos dejó la norma: ≥2 % de recorrido por plano), foco con banda ancha y unsharp, y
un grado limpio de marca (no el teal de cine).

Sin rótulos: los subtítulos se queman en el montaje, a la medida de cada formato.

Uso:  python3 fresas/rodar_fresas.py            # todos los planos
      python3 fresas/rodar_fresas.py macro      # uno
"""
from __future__ import annotations

import os
import subprocess
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{RAIZ}/cortometraje")
import animar          # noqa: E402
import profundidad as P  # noqa: E402

BASE = f"{RAIZ}/fresas"
BUILD = f"{BASE}/build"
FPS = 24
W, H = 1280, 720
ANCHO_V = int(H * 9 / 16)      # 405

# nombre, placa, segundos, gesto, centro del recorte vertical (x), intensidad
# La intensidad no es un gusto: un plano general (barra) mueve menos píxeles que un macro
# con el mismo gesto, y la norma es de % del ancho. Los generales van más fuertes.
SHOTS = [
    ("campo",     "01_campo",        4.0, "in",  640, 1.15),
    ("manos",     "02_manos",        4.0, "der", 690, 1.35),
    ("macro",     "03_macro_fresas", 4.0, "in",  640, 1.15),
    ("congelada", "04_congelada",    4.0, "in",  620, 1.15),
    ("pulpa",     "05_pulpa",        4.0, "in",  660, 1.35),
    ("mermelada", "06_mermelada",    4.0, "in",  620, 1.25),
    ("batido",    "07_batido",       4.0, "in",  600, 1.25),
    ("entrega",   "08_entrega",      4.0, "der", 560, 1.25),
    ("barra",     "09_barra",        4.0, "der", 700, 1.30),
    # placa de la historia «Que no falte» (5 placas nuevas, rodaje de 2026-12-17)
    ("mesa_vacia",  "10_mesa_vacia",   4.0, "in",  600, 1.25),
    ("mesa_familia", "11_mesa_familia", 4.0, "der", 640, 1.35),
    ("pan",         "12_pan_mermelada", 4.0, "in",  860, 1.30),
    ("heladeria",   "13_heladeria",    4.0, "in",  520, 1.30),
    ("mesa_llena",  "14_mesa_llena",   4.0, "in",  640, 1.20),
]


def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def grado_fresas() -> str:
    """Grado de marca: limpio, con color de verdad. Nada de noche de cine.

    La autopsia del cortometraje enseñó que el fogonazo y la viñeta fuerte se leen como
    error de encode: aquí viñeta suave (PI/6), grano mínimo y saturación contenida.
    """
    return ("eq=saturation=1.06:contrast=1.05:brightness=0.008:gamma=1.04,"
            "unsharp=5:5:0.55:3:3:0.22,"
            "noise=alls=5:allf=t+u,vignette=PI/6,format=yuv420p")


# La historia «Que no falte» usa planos de 6-7 s: un plano de 4 s no da para un plano de
# relato. Se ruedan versiones largas de los nueve planos que la historia necesita, sin tocar
# las de 4 s que ya están validadas en las otras piezas.
LARGOS = ["mesa_vacia", "campo", "manos", "congelada", "entrega",
          "mesa_familia", "pan", "heladeria", "mesa_llena"]

# Los carteles (serie «RAZÓN») necesitan 8,5 s de plano: son un solo plano con el tipo
# entrando encima. Se ruedan aparte con la amplitud escalada, igual que los largos.
CARTELES = ["congelada", "batido", "barra", "pulpa", "macro",
            "mermelada", "manos", "entrega", "heladeria", "campo"]


def rodar(nombre: str, placa: str, dur: float, mov: str, cx: int,
          inten: float = 1.15, sufijo: str = "") -> str:
    os.makedirs(f"{BUILD}/f_{nombre}{sufijo}", exist_ok=True)
    img = animar.cargar(f"{BASE}/plates/{placa}.jpg", W, H)
    D = P.profundidad(img, f"fresas_{placa}")
    n = int(dur * FPS)
    carpeta = f"{BUILD}/f_{nombre}{sufijo}"
    for k in range(n):
        capa = P.cuadro(img, D, mov, k, n, intensidad=inten)
        cuadro = P.desenfocar_por_profundidad(capa, D, 1.05, cara=None)
        cv2.imwrite(f"{carpeta}/{k:05d}.png", cuadro)
    salida = f"{BUILD}/shot_{nombre}{sufijo}.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", f"{carpeta}/%05d.png", "-vf", grado_fresas(),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-pix_fmt", "yuv420p", salida], check=True)
    # El recorte vertical se hace en el montaje, sobre este mismo plano: así hay UN solo
    # encode por formato en vez de dos (el segundo costaba dos minutos por plano).
    import shutil
    shutil.rmtree(carpeta, ignore_errors=True)
    x = int(max(0, min(W - ANCHO_V, cx - ANCHO_V / 2)))
    with open(f"{BUILD}/recortes.json", "a") as f:
        import json
        f.write(json.dumps(dict(nombre=nombre + sufijo, x=x)) + "\n")
    print(f"  ✓ {nombre}: {dur:.1f} s · {mov} · recorte vertical x={x}")
    return salida


def main() -> None:
    pedidos = [a for a in sys.argv[1:] if not a.startswith("-")]
    if "--carteles" in sys.argv:
        quiero = pedidos or CARTELES
        for (nombre, placa, dur, mov, cx, inten) in SHOTS:
            if nombre in quiero:
                rodar(nombre, placa, 8.5, mov, cx, inten * 3.4, sufijo="_cartel")
        return
    seg = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--seg=")), None)
    if seg:
        # planos largos para las piezas que piden cortes de 8 a 12 s (institucional, LinkedIn).
        # Todos con el mismo sufijo `_seg`: el montador elige uno solo y no hay que adivinar
        # qué versión larga corresponde a cada pieza.
        for (nombre, placa, dur, mov, cx, inten) in SHOTS:
            if not pedidos or nombre in pedidos:
                rodar(nombre, placa, float(seg), mov, cx, inten * (float(seg) / 4.0) * 0.86,
                      sufijo="_seg")
        return
    if "--largos" in sys.argv:
        quiero_l = pedidos or LARGOS      # con nombres, se ruedan ESOS a 7 s
        for (nombre, placa, dur, mov, cx, inten) in SHOTS:
            if nombre in quiero_l:
                # el mismo gesto repartido en 7 s movería la mitad de píxeles por plano;
                # para que el plano respire y siga midiendo recorrido, se sube la amplitud
                rodar(nombre, placa, 7.0, mov, cx, inten * 2.9, sufijo="_largo")
        return
    os.makedirs(BUILD, exist_ok=True)
    for (nombre, placa, dur, mov, cx, inten) in SHOTS:
        if pedidos and nombre not in pedidos:
            continue
        rodar(nombre, placa, dur, mov, cx, inten)


if __name__ == "__main__":
    main()
