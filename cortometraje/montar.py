#!/usr/bin/env python3
"""Monta una tanda ya rodada (los p*.mp4 del build) en un proceso limpio.

El render y el montaje juntos no caben en 2 GB de RAM (exit 137 a mitad del montaje).
Uso: python3 cortometraje/montar.py 1-7 TANDA1_v7
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rodar2 as R


def main():
    rango = sys.argv[1] if len(sys.argv) > 1 else "1-7"
    nombre = sys.argv[2] if len(sys.argv) > 2 else "TANDA1_v7"
    x, y = (rango.split("-") + [rango])[:2] if "-" in rango else (rango, rango)
    sel = list(range(int(x), int(y) + 1))
    R.BUILD = f"{R.BASE}/build2_t{sel[0]}_{sel[-1]}"
    planos = [R.PLANOS[i - 1] for i in sel]
    clips = [f"{R.BUILD}/p{i - 1:02d}.mp4" for i in sel]
    faltan = [c for c in clips if not os.path.exists(c)]
    if faltan:
        raise SystemExit(f"faltan planos: {faltan}")
    t, lineas = 0.0, []
    for p in planos:
        for (quien, texto, tt, _propia) in p["lineas"]:
            lineas.append((quien, texto, t + tt))
        t += p["dur"]
    R.montaje(clips, t, lineas, nombre)


if __name__ == "__main__":
    main()
