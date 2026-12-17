#!/usr/bin/env python3
"""CARRUSEL «POV: hay fresa en enero» · 6 placas para guardar.

Por qué un carrusel y no solo el vídeo: en 2026 el foto-mode y los carruseles son de lo que
más alcance da, y lo que se **guarda** es la información, no el vídeo (ver
`fresas/TENDENCIAS_2026.md`). Estas seis placas repiten el corto en el orden en que se
guarda: promesa → origen → proceso → resultado → cuenta → cómo se pide.

Salida: `salidas/fresas/carrusel/pov_01…06.jpg` (1080×1350) + un PDF de 6 páginas.
Las fotos salen de los planos rodados (limpios, sin subtítulo quemado).
"""
from __future__ import annotations

import os
import subprocess
from io import BytesIO

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = f"{RAIZ}/fresas/build"
SALIDA = f"{RAIZ}/salidas/fresas/carrusel"

VERDE = (23, 63, 48)
CREMA = (255, 250, 243)
MIEL = (244, 215, 134)
TINTA = (22, 26, 24)
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1080, 1350

# una placa = (plano, texto grande, pie pequeño)
PLACAS = [
    ("macro", ["HAY FRESA", "EN ENERO"], "y no es de invernadero"),
    ("congelada", ["SE CONGELÓ", "EL MISMO DÍA"], "del campo al frío, sin escala"),
    ("pulpa", ["3 CUCHARADAS", "DE PULPA"], "100 % fruta, sin azúcar añadida"),
    ("batido", ["LECHE", "Y HIELO"], "nada más. 20 segundos"),
    ("heladeria", ["≈₡414", "EL VASO"], "5 kg = ≈35 vasos de 14 oz"),
]


def ff() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def foto(plano: str, t: float = 1.6) -> Image.Image:
    """Fotograma limpio del rodaje, recortado a 4:5 y escalado a 1080×1350."""
    buf = subprocess.run([ff(), "-v", "error", "-ss", f"{t}", "-i",
                          f"{BUILD}/shot_{plano}.mp4", "-frames:v", "1",
                          "-vf", "crop=576:720:352:0,scale=1080:1350:flags=lanczos",
                          "-f", "image2pipe", "-vcodec", "ppm", "-"],
                         capture_output=True).stdout
    return Image.open(BytesIO(buf)).convert("RGB")


def placa_foto(plano: str, titulo: list[str], pie: str, n: int) -> Image.Image:
    im = foto(plano)
    # degradado inferior: el texto tiene que leerse sobre cualquier foto (lección 9)
    velo = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(velo)
    ini = int(H * 0.42)
    for y in range(ini, H):
        a = int(232 * ((y - ini) / (H - ini)) ** 1.15)
        d.line([(0, y), (W, y)], fill=a)
    im = Image.composite(Image.new("RGB", (W, H), TINTA), im, velo)

    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    # antetítulo con placa (el logo sobre cielo no se lee)
    f_k = ImageFont.truetype(FUENTE, 26)
    kx, ky = 64, 60
    bb = d.textbbox((kx, ky), "FRESAS DE COSTA RICA · POÁS", font=f_k)
    d.rounded_rectangle([bb[0] - 14, bb[1] - 10, bb[2] + 14, bb[3] + 10],
                        radius=8, fill=(10, 14, 12, 140))
    d.text((kx, ky), "FRESAS DE COSTA RICA · POÁS", font=f_k, fill=MIEL + (240,))

    f_t = ImageFont.truetype(FUENTE, 104)
    y = H - 360
    for ln in titulo:
        d.text((60, y), ln, font=f_t, fill=CREMA + (255,))
        y += 116
    f_p = ImageFont.truetype(FUENTE, 34)
    d.text((62, y + 6), pie, font=f_p, fill=MIEL + (235,))
    f_n = ImageFont.truetype(FUENTE, 28)
    d.text((W - 96, H - 64), f"{n}/6", font=f_n, fill=CREMA + (170,))
    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


def placa_cierre(n: int) -> Image.Image:
    im = Image.new("RGB", (W, H), VERDE)
    d = ImageDraw.Draw(im)
    d.text((64, 60), "FRESAS DE COSTA RICA · POÁS", font=ImageFont.truetype(FUENTE, 26),
           fill=MIEL)
    d.text((64, 180), "GUARDÁ", font=ImageFont.truetype(FUENTE, 112), fill=CREMA)
    d.text((64, 292), "ESTE CARRUSEL", font=ImageFont.truetype(FUENTE, 112), fill=CREMA)
    d.line([64, 560, W - 64, 560], fill=MIEL, width=4)
    d.text((64, 600), "PEDIDOS POR WHATSAPP · SIN CHECKOUT",
           font=ImageFont.truetype(FUENTE, 26), fill=CREMA)
    d.text((64, 650), "6065 1612", font=ImageFont.truetype(FUENTE, 96), fill=MIEL)
    d.text((64, 800), "fresas-costa-rica.vercel.app",
           font=ImageFont.truetype(FUENTE, 28), fill=(207, 224, 216))
    d.text((64, 850), "precios base + IVA · factura electrónica · atención humana",
           font=ImageFont.truetype(FUENTE, 22), fill=(175, 196, 186))
    d.line([64, 950, W - 64, 950], fill=(46, 92, 72), width=2)
    d.text((64, 980), "MÍNIMO 5 KG EN POÁS · 10 KG RESTO DEL PAÍS",
           font=ImageFont.truetype(FUENTE, 24), fill=CREMA)
    d.text((64, 1024), "PACK 5 KG ₡14.500 · PULPA 5 KG ₡13.000 · MERMELADA 2 KG ₡7.800",
           font=ImageFont.truetype(FUENTE, 22), fill=(207, 224, 216))
    d.text((W - 96, H - 64), f"{n}/6", font=ImageFont.truetype(FUENTE, 28),
           fill=CREMA + (0,) if False else (170, 196, 182))
    return im


def main() -> None:
    os.makedirs(SALIDA, exist_ok=True)
    placas = []
    for i, (plano, titulo, pie) in enumerate(PLACAS, start=1):
        im = placa_foto(plano, titulo, pie, i)
        ruta = f"{SALIDA}/pov_{i:02d}.jpg"
        im.save(ruta, quality=90, optimize=True)
        placas.append(im)
        print(f"  ✓ {ruta}")
    cierre = placa_cierre(6)
    cierre.save(f"{SALIDA}/pov_06.jpg", quality=90, optimize=True)
    placas.append(cierre)
    print(f"  ✓ {SALIDA}/pov_06.jpg")
    placas[0].save(f"{SALIDA}/pov_carrusel.pdf", save_all=True, append_images=placas[1:],
                   resolution=150.0)
    kb = os.path.getsize(f"{SALIDA}/pov_carrusel.pdf") / 1024
    print(f"✓ {SALIDA}/pov_carrusel.pdf · {kb:.0f} KB · 6 placas 1080x1350")


if __name__ == "__main__":
    main()
