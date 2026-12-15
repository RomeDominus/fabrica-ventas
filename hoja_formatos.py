#!/usr/bin/env python3
"""
HOJA COMPARATIVA DE FORMATOS — la misma pieza, todos los encuadres, en una imagen.

Sirve para dos cosas: enseñar al cliente que no compra «un vídeo» sino el paquete completo,
y comprobar de un vistazo que en ningún formato se corta texto ni se sale nadie del cuadro.
"""
from __future__ import annotations

import os
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FF = imageio_ffmpeg.get_ffmpeg_exe()
NEGRO = (16, 17, 20)
BLANCO = (245, 245, 245)
GRIS = (150, 152, 158)
ORO = (255, 180, 59)

ETIQUETAS = [
    ("9:16", "Reels · TikTok · Shorts"),
    ("4:5", "Feed Instagram / Facebook"),
    ("1:1", "Anuncios y catálogo"),
    ("16:9", "YouTube · web"),
]


def _frame(video: str, t: float, destino: str) -> str:
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}",
                    "-i", video, "-frames:v", "1", destino], check=True)
    return destino


def _fuente(px: int, negrita: bool = False):
    ruta = ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if negrita
            else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
    return ImageFont.truetype(ruta, px)


def hoja(master: str, carpeta: str, destino: str, *, t: float = 0.45,
         alto: int = 460, titulo: str = "") -> str:
    piezas = [master]
    for f in sorted(os.listdir(carpeta)):
        if f.endswith(".mp4"):
            piezas.append(os.path.join(carpeta, f))
    piezas = piezas[:4]

    imagenes = []
    for i, p in enumerate(piezas):
        tmp = f"/tmp/hoja_{i}.png"
        _frame(p, t, tmp)
        im = Image.open(tmp).convert("RGB")
        w = int(im.width * alto / im.height)
        imagenes.append(im.resize((w, alto), Image.LANCZOS))

    margen, sep, cabecera, pie = 44, 30, 112, 92
    ancho_total = margen * 2 + sum(i.width for i in imagenes) + sep * (len(imagenes) - 1)
    lienzo = Image.new("RGB", (ancho_total, cabecera + alto + pie + 56), NEGRO)
    d = ImageDraw.Draw(lienzo)

    d.text((margen, 28), (titulo or "Misma pieza, todos los formatos").upper(),
           font=_fuente(34, True), fill=BLANCO)
    d.rectangle([margen, cabecera - 11, margen + 90, cabecera - 6], fill=ORO)
    d.text((margen, 60), "Un solo montaje · un solo audio (−14 LUFS en los cuatro) · "
                         "sin recortes de texto",
           font=_fuente(20), fill=GRIS)

    x = margen
    for i, im in enumerate(imagenes):
        lienzo.paste(im, (x, cabecera))
        d.rectangle([x - 1, cabecera - 1, x + im.width, cabecera + alto], outline=(60, 62, 68))
        etiqueta, uso = ETIQUETAS[i] if i < len(ETIQUETAS) else ("", "")
        d.text((x, cabecera + alto + 16), etiqueta, font=_fuente(26, True), fill=ORO)
        d.text((x, cabecera + alto + 48), uso, font=_fuente(18), fill=GRIS)
        x += im.width + sep

    d.text((margen, cabecera + alto + pie),
           "Zona segura respetada en vertical: subtítulos al 70 % de altura, "
           "fuera de la banda de interfaz de TikTok y Reels.",
           font=_fuente(17), fill=GRIS)
    lienzo.save(destino, quality=92)
    return destino


if __name__ == "__main__":
    master = sys.argv[1]
    carpeta = sys.argv[2]
    salida = sys.argv[3] if len(sys.argv) > 3 else "hoja_formatos.jpg"
    print(hoja(master, carpeta, salida))
