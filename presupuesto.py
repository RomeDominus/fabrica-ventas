#!/usr/bin/env python3
"""Presupuesto del taller: 128 MB y 10.000 archivos. Se pasa, se rompe la copia.

Uso:
    python3 fresas/presupuesto.py            # informe
    python3 fresas/presupuesto.py --detalle  # y los diez archivos más gordos

La lección del 17-dic-2026: el taller llegó a 233 MB y la copia de la sesión dejó
21 archivos fuera sin avisar. Desde entonces, antes de rodar una tanda nueva se
mira este número; si pasa de 115 MB se archiva una pieza en Drive
(ver `fresas/ARCHIVO_DRIVE.md`).
"""
from __future__ import annotations

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TECHO_MB, TECHO_ARCHIVOS, AVISO_MB = 128.0, 10_000, 115.0
SALTAR = {".cache", "node_modules", "__pycache__", ".venv", ".npm", ".mypy_cache",
          ".pytest_cache", ".playwright-cli", "dist", "coverage"}


def medir() -> tuple[float, int, list[tuple[float, str]]]:
    total, cuenta, grandes = 0, 0, []
    for base, dirs, archivos in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in SALTAR]
        for a in archivos:
            ruta = os.path.join(base, a)
            try:
                tam = os.path.getsize(ruta)
            except OSError:
                continue
            total += tam
            cuenta += 1
            grandes.append((tam / 1048576, os.path.relpath(ruta, RAIZ)))
    grandes.sort(reverse=True)
    return total / 1048576, cuenta, grandes


def main() -> None:
    mb, archivos, grandes = medir()
    pct = 100 * mb / TECHO_MB
    if mb > TECHO_MB:
        luz = "ROJO — por encima del techo: archiva ya"
    elif mb > AVISO_MB:
        luz = "ÁMBAR — queda poco: la próxima tanda no cabe"
    else:
        luz = "VERDE — hay sitio"
    print(f"taller: {mb:.0f} MB de {TECHO_MB:.0f} ({pct:.0f} %) · {archivos} archivos")
    print(f"estado: {luz}")
    if "--detalle" in sys.argv or mb > AVISO_MB:
        print("\nlo más pesado:")
        for tam, ruta in grandes[:10]:
            print(f"  {tam:7.1f} MB  {ruta}")
        print("\nregla: MP4 ya entregados y pesados → Drive (ver fresas/ARCHIVO_DRIVE.md);"
              "\n       intermedios (*_fondo, *_mudo, shot_*, *.wav de mezcla, placa_*.png)"
              "\n       se borran: se regeneran con el pipeline.")
    sys.exit(1 if mb > TECHO_MB else 0)


if __name__ == "__main__":
    main()
