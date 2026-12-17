#!/usr/bin/env python3
"""
REGISTRAR — reconstruye el registro de piezas a partir de lo que hay en disco.

El registro (`fresas/build/montaje.json`) lo escribe el montador, y hasta hoy se escribía con
la clave de la CLI: montar `d47` en 2:3 sobrescribía la ficha de `d47` en 9:16. Este script
mira los MP4 que existen, deduce pieza, formato, duración y peso del nombre y del archivo, y
**añade o corrige** la ficha sin tocar las que ya están bien. Los rótulos y la voz (lo que lee
el QA) se recuperan de `build/<clave>_rotulos.json` cuando existe.

Uso: python3 fresas/registrar.py [--prune]
     --prune   quita fichas cuyo archivo ya no está en el taller (piezas archivadas en Drive)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = f"{RAIZ}/fresas/build"
SAL = f"{RAIZ}/salidas/fresas"
REG = f"{BUILD}/montaje.json"
FORMATOS = ("9x16", "16x9", "1x1", "4x5", "2x3")


def _info(path: str) -> tuple[float, int, int]:
    """Duración, ancho y alto leídos del contenedor (sin ffprobe)."""
    from imageio_ffmpeg import get_ffmpeg_exe
    e = subprocess.run([get_ffmpeg_exe(), "-hide_banner", "-i", path],
                       capture_output=True, text=True).stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", e)
    dur = (int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))) if d else 0.0
    return round(dur, 2), int(v.group(1)) if v else 0, int(v.group(2)) if v else 0


def _clave(nombre: str) -> tuple[str, str]:
    """«FRESAS_d47_15s_2x3» -> (clave de la pieza, formato)."""
    m = re.match(r"FRESAS_(.+)_(\d+)s_(\d+x\d+)$", nombre)
    if not m:
        return "", ""
    base, _, fmt = m.groups()
    # la clave del montador es la corta: d47, d56, pov, pov26_16…
    if base.startswith("pov_congelador"):
        return "", ""            # las del cortometraje se registran desde su propio índice
    return base, fmt


def main() -> None:
    fichas = {}
    if os.path.exists(REG):
        for d in json.load(open(REG)):
            fichas[d["pieza"]] = d
    nuevos = 0
    vivos = set()
    for f in sorted(os.listdir(SAL)):
        if not f.endswith(".mp4"):
            continue
        nombre = f[:-4]
        base, fmt = _clave(nombre)
        if not base:
            continue
        pieza = base if fmt == "9x16" else f"{base}_{fmt}"
        path = f"{SAL}/{f}"
        dur, w, h = _info(path)
        geos = None
        for cand in (f"{BUILD}/{base if fmt == '9x16' else base + '_' + fmt}_rotulos.json",
                     f"{BUILD}/{base}_rotulos.json"):
            if os.path.exists(cand):
                geos = json.load(open(cand))
                break
        info = []
        if geos:
            info = [dict(plano=c["plano"], t0=c["t0"], t1=c["t1"],
                         rotulo=" / ".join(c.get("lineas", [])), voz="",
                         estilo=c.get("estilo", "sub"))
                    for c in geos.get("cajas", []) if not c.get("pie")]
        previa = fichas.get(pieza, {})
        fichas[pieza] = dict(pieza=pieza, archivo=path, formato=fmt, duracion=dur,
                             mb=round(os.path.getsize(path) / 1048576, 2),
                             info=info or previa.get("info", []),
                             voz=previa.get("voz", []))
        vivos.add(pieza)
        nuevos += pieza not in previa or previa.get("archivo") != path
    if "--prune" in sys.argv:
        antes_n = len(fichas)
        fichas = {k: v for k, v in fichas.items()
                  if os.path.exists(v.get("archivo", ""))}
        print(f"  · podadas {antes_n - len(fichas)} fichas sin archivo (viven en Drive)")
    json.dump(list(fichas.values()), open(REG, "w"), ensure_ascii=False, indent=1)
    print(f"  ✓ registro: {len(fichas)} piezas · {nuevos} fichas nuevas o corregidas")


if __name__ == "__main__":
    main()
