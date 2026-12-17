#!/usr/bin/env python3
"""
HOJA DE QA — una sola imagen con las piezas de la tanda, para mirarlas a ojo.

El auditor mide números; esta hoja contesta la pregunta que los números no hacen:
¿se ve bien? Seis fotogramas por pieza, tomados de la MITAD de cada rótulo declarado
(en `*_rotulos.json`), que es cuando la tipografía está quieta y se puede juzgar el
contraste real sobre la foto. Si no hay geometría declarada, se toman al 25 % y 75 %.

Uso: python3 fresas/hoja_qa.py d47 d50 nos49 [--salida SHEET_x.jpg]
Salida: fresas/qa_visual/<salida>.jpg
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ANCHO = 300          # ancho de cada miniatura
FILAS = 2            # fotogramas por pieza
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def ffmpeg() -> str:
    from imageio_ffmpeg import get_ffmpeg_exe
    return get_ffmpeg_exe()


def _dur(path: str) -> float:
    import re
    e = subprocess.run([ffmpeg(), "-hide_banner", "-i", path],
                       capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0


def _cajas(clave: str, base: str) -> list:
    """Geometría declarada de la pieza (la que midió el auditor), si existe."""
    for cand in (f"{base}/build/{clave}_rotulos.json",
                 f"{base}/build/{clave.lower()}_rotulos.json"):
        if os.path.exists(cand):
            return json.load(open(cand)).get("cajas", [])
    return []


def _foto(path: str, t: float, destino: str, alto: int) -> str:
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", path,
                    "-frames:v", "1", "-vf", f"scale={ANCHO}:-2:flags=lanczos",
                    destino], check=True)
    return destino


def main(claves: list[str], salida: str) -> None:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    piezas = []
    for k in claves:
        nombre = next((f for f in os.listdir(f"{base}/salidas/fresas")
                       if f.startswith("FRESAS_") and k in f and f.endswith(".mp4")), None)
        if not nombre:
            print(f"  ! {k}: no hay MP4")
            continue
        path = f"{base}/salidas/fresas/{nombre}"
        dur = _dur(path)
        cajas = _cajas(nombre.replace(".mp4", ""), base)
        # el primero y el ÚLTIMO rótulo: el primero es el gancho y el último es donde vive el
        # pie de contacto, que es justo lo que hay que mirar antes de subir
        mitades = [(c["t0"] + c["t1"]) / 2 for c in cajas]
        tiempos = ([mitades[0], mitades[-1]] if len(mitades) > 1 else mitades) if cajas \
            else [dur * 0.25, dur * 0.75]
        piezas.append((k, nombre, path, tiempos))

    if not piezas:
        raise SystemExit("nada que enseñar")

    tmp = "/tmp/hoja_qa"
    os.makedirs(tmp, exist_ok=True)
    primera = Image.open(_foto(piezas[0][2], piezas[0][3][0], f"{tmp}/p.jpg", ANCHO))
    aw, ah = primera.size
    cab, pie = 34, 26
    hoja = Image.new("RGB", (ANCHO * len(piezas) + 8 * (len(piezas) + 1),
                             (ah * FILAS) + cab + pie + 8 * FILAS + 8), (18, 18, 18))
    d = ImageDraw.Draw(hoja)
    ft, fp = ImageFont.truetype(FUENTE, 21), ImageFont.truetype(FUENTE, 16)

    for col, (k, nombre, path, tiempos) in enumerate(piezas):
        x = 8 + col * (ANCHO + 8)
        d.text((x + 4, 7), f"{k.upper()} · {nombre.split('_')[1]}", font=ft, fill=(240, 240, 240))
        for fila, t in enumerate(tiempos[:FILAS]):
            y = cab + 8 + fila * (ah + 8)
            f = _foto(path, t, f"{tmp}/{k}_{fila}.jpg", ANCHO)
            im = Image.open(f).convert("RGB").resize((aw, ah))
            hoja.paste(im, (x, y))
            d.text((x + 6, y + ah - 22), f"{t:.1f}s", font=fp, fill=(255, 235, 140))
    os.makedirs(f"{base}/fresas/qa_visual", exist_ok=True)
    out = f"{base}/fresas/qa_visual/{salida}"
    hoja.save(out, quality=88)
    print(f"  ✓ {out} · {hoja.size[0]}x{hoja.size[1]} · {os.path.getsize(out)//1024} KB")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sal = "SHEET.jpg"
    for a in sys.argv[1:]:
        if a.startswith("--salida"):
            sal = a.split("=", 1)[1] if "=" in a else sal
    if any(a.startswith("--salida=") for a in sys.argv):
        sal = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--salida="))
    main(args, sal)
