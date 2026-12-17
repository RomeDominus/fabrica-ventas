#!/usr/bin/env python3
"""
ARCHIVAR — sacar una pieza del taller sin perder su ficha.

Cuando la pieza ya está en Drive, el MP4 se borra para hacer sitio (el techo son 128 MB).
Lo que se aprendió a golpes: si se borra el MP4 sin apuntar **tamaño y póster**, el panel
enseña una tarjeta sin imagen y con «0 MB», y ya no se puede recuperar (el archivo no está).
Así que el archivado se hace SIEMPRE con este script y en este orden:

  1 · leer del MP4: duración, tamaño real y un póster (fotograma al 35 %)
  2 · escribir la entrada en `archivo_drive.json` (con drive/id si se pasa)
  3 · borrar el MP4 y sus intermedios de `build/`

Uso:
  python3 fresas/archivar.py FRESAS_nos49_8s_9x16 --drive=1AbC...   # una pieza
  python3 fresas/archivar.py --todas-con-drive                       # lo que ya tiene id
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDAS = f"{RAIZ}/salidas"
BUILD = f"{RAIZ}/fresas/build"
ARCH = f"{BUILD}/archivo_drive.json"
TAM = {"9x16": (1080, 1920), "16x9": (1920, 1080), "1x1": (1080, 1080), "4x5": (1080, 1350)}


def ffmpeg() -> str:
    from imageio_ffmpeg import get_ffmpeg_exe
    return get_ffmpeg_exe()


def informacion(path: str) -> dict:
    e = subprocess.run([ffmpeg(), "-hide_banner", "-i", path],
                       capture_output=True, text=True).stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", e)
    return dict(dur=round(int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 +
                          float(dur.group(3)), 1) if dur else 0.0,
                w=int(v.group(1)) if v else 0, h=int(v.group(2)) if v else 0,
                mb=round(os.path.getsize(path) / 1048576, 2))


def poster(path: str, nombre: str) -> str:
    rel = f"poster/{nombre}.jpg"
    os.makedirs(f"{SALIDAS}/poster", exist_ok=True)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-ss", "1.0", "-i", path,
                    "-frames:v", "1", "-q:v", "3", f"{SALIDAS}/{rel}"], check=True)
    return rel


def archivar(nombre: str, drive: str = "") -> bool:
    path = f"{SALIDAS}/fresas/{nombre}.mp4"
    if not os.path.exists(path):
        path = f"{SALIDAS}/{nombre}.mp4"
    if not os.path.exists(path):
        print(f"  ! {nombre}: no hay MP4")
        return False
    info = informacion(path)
    fmt = "9x16" if nombre.endswith("9x16") else "16x9" if nombre.endswith("16x9") else \
          "4x5" if nombre.endswith("4x5") else "1x1" if nombre.endswith("1x1") else "9x16"
    rel = poster(path, nombre)
    arch = json.load(open(ARCH)) if os.path.exists(ARCH) else {}
    arch[nombre] = dict(poster=rel, dur=info["dur"], w=info["w"] or TAM[fmt][0],
                        h=info["h"] or TAM[fmt][1], mb=info["mb"],
                        formato=fmt.replace("x", ":"), drive=drive)
    json.dump(arch, open(ARCH, "w"), ensure_ascii=False, indent=1)
    os.remove(path)
    for resto in (f"{BUILD}/{nombre}_v_rotulos.json", f"{BUILD}/{nombre}_rotulos.json"):
        pass          # la geometría se queda: es la prueba de lo que se midió
    print(f"  ✓ archivada {nombre} · {info['mb']} MB · póster {rel} · Drive {drive or '—'}")
    return True


def main() -> None:
    drive = ""
    for a in sys.argv[1:]:
        if a.startswith("--drive="):
            drive = a.split("=", 1)[1]
    pedidos = [a for a in sys.argv[1:] if not a.startswith("-")]
    if "--todas-con-drive" in sys.argv:
        dc = json.load(open(f"{BUILD}/drive_carteles.json"))
        for k, v in dc.items():
            if os.path.exists(f"{SALIDAS}/fresas/{k}.mp4"):
                archivar(k, v if isinstance(v, str) else str(v))
        return
    for n in pedidos:
        archivar(n, drive)


if __name__ == "__main__":
    main()
