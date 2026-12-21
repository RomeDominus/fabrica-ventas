#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""imagenes.py — todo lo que convierte un póster en bytes del sitio.

Estaba dentro de `galeria.py`, mezclado con la carga de datos, los tokens y el sitemap. Se separó
por una razón concreta: es la parte que más va a cambiar (AVIF, `srcset`, segundo ancho, póster
automático) y cambiarla no debería obligar a leer 900 líneas de compilador.

Aquí no se decide nada del sitio: entran rutas y números, salen bytes. Eso lo hace probable de
forma aislada —`python3 motor/imagenes.py <póster>` imprime lo que pesa cada versión— sin compilar
nada.

Regla que se conserva tal cual: el póster es del propio vídeo, no un fotograma de banco. Si no
existe el archivo, se devuelve vacío en vez de inventar una imagen.
"""
from __future__ import annotations

import base64
import io
import os

from PIL import Image, ImageStat


def _jpeg(im: Image.Image, ancho: int, calidad: int) -> bytes:
    if im.width > ancho:
        im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=calidad, optimize=True, progressive=True)
    return b.getvalue()


def _avif(im: Image.Image, ancho: int, calidad: int = 50, esfuerzo: int = 4) -> bytes:
    """AVIF: −35 % medido contra JPEG q50 en los pósters de fresas.

    `esfuerzo` 4 es la rodilla de la curva: de 4 a 6 se paga 5× el tiempo por un 3 % de bytes,
    y en compilación (una vez por imagen) el tiempo no es el problema, el peso del archivo sí.
    """
    if im.width > ancho:
        im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.convert("RGB").save(b, "AVIF", quality=calidad, effort=esfuerzo)
    return b.getvalue()


def thumb_avif(ruta: str, ancho: int, calidad: int = 50) -> str:
    """AVIF en base64: mismo papel que `thumb` pero un tercio más liviano.

    En modo inline no hay `<picture>`: se manda un solo formato. AVIF corre en todos los
    navegadores desde 2023 (Chrome 85+, Firefox 93+, Safari 16.4+) y aquí no hay JS que falle,
    así que el respaldo JPEG solo tiene sentido en modo archivos, donde cuesta una línea.
    """
    if not ruta or not os.path.exists(ruta):
        return ""
    return "data:image/avif;base64," + base64.b64encode(
        _avif(Image.open(ruta), ancho, calidad)).decode()


def escribir_avif(ruta: str, destino: str, ancho: int, calidad: int = 50) -> bool:
    if not ruta or not os.path.exists(ruta):
        return False
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "wb") as f:
        f.write(_avif(Image.open(ruta), ancho, calidad))
    return True


def thumb(ruta: str, ancho: int, calidad: int = 50) -> str:
    """JPEG en base64. Se recorta a lo ancho pedido y se comprime.

    Base64 solo para catálogos chicos (`modo inline`): el HTML queda autocontenido y el sitio
    funciona con cero peticiones de imagen, que es lo que hace que la portada se sienta rápida.
    """
    if not ruta or not os.path.exists(ruta):
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(
        _jpeg(Image.open(ruta), ancho, calidad)).decode()


def escribir_thumb(ruta: str, destino: str, ancho: int, calidad: int) -> bool:
    """La misma miniatura, pero como archivo suelto (`modo archivos`)."""
    if not ruta or not os.path.exists(ruta):
        return False
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "wb") as f:
        f.write(_jpeg(Image.open(ruta), ancho, calidad))
    return True


def escribir_og(ruta: str, destino: str) -> bool:
    """Corte central de 4:2,1: la proporción que piden las redes al compartir.

    No se recorta a ciegas desde el centro: el rótulo del vídeo suele vivir en el tercio alto,
    así que cuando la imagen es más alta que ancha el corte se centra al 42 % del alto. Es lo que
    hace que el `og:image` muestre el texto de la pieza y no un pedazo de fondo.
    """
    if not ruta or not os.path.exists(ruta):
        return False
    im = Image.open(ruta).convert("RGB")
    objetivo = 1200 / 630
    if im.width / im.height > objetivo:
        alto = im.height
        ancho = round(alto * objetivo)
        caja = ((im.width - ancho) // 2, 0, (im.width + ancho) // 2, alto)
    else:
        ancho = im.width
        alto = round(ancho / objetivo)
        centro = int(im.height * 0.42)          # el rótulo suele vivir en el tercio alto
        top = max(0, min(im.height - alto, centro - alto // 2))
        caja = (0, top, ancho, top + alto)
    im = im.crop(caja).resize((900, 473), Image.LANCZOS)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=68, optimize=True, progressive=True)
    with open(destino, "wb") as f:
        f.write(b.getvalue())
    return True


def poster_util(ruta: str, piso: float = 20.0) -> bool:
    """Un póster plano (desviación < 20 sobre gris) es un rótulo que no se dibujó.

    Es la puerta `posters`: prefiere un falso positivo —pedir otro fotograma— antes que publicar
    una ficha con un rectángulo de color.
    """
    if not ruta or not os.path.exists(ruta):
        return False
    im = Image.open(ruta).convert("L").resize((160, 160))
    return ImageStat.Stat(im).stddev[0] >= piso


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        sys.exit("uso: python3 motor/imagenes.py <póster.jpg>")
    ruta = sys.argv[1]
    im = Image.open(ruta)
    print(f"\n  {os.path.basename(ruta)} · {im.width}x{im.height}")
    for ancho, cal in ((152, 44), (360, 50), (460, 62), (480, 50)):
        j = len(_jpeg(Image.open(ruta), ancho, cal)) / 1e3
        a = len(_avif(Image.open(ruta), ancho, max(50, cal))) / 1e3
        print(f"    {ancho:>4}px q{cal}: JPEG {j:6.1f} KB · AVIF {a:6.1f} KB ({(a/j-1)*100:+.0f} %)")
    print(f"    utilizable (no plano): {'sí' if poster_util(ruta) else 'NO'}")
