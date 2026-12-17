#!/usr/bin/env python3
"""
CARTELES — serie «RAZÓN»: diez piezas de un solo plano con tipografía de cartel.

La idea de diseño, en una línea: **un cartel suizo que se mueve**. No es un anuncio con
rótulos encima de un vídeo; es una composición editorial —plano a sangre, banda de color
sólido, tipografía grande y jerarquía dura— donde lo único que anima es la entrada del tipo
y el travelling de la foto.

Cada pieza responde **una objeción** del cliente, en diálogo: la pregunta la dice una voz
(es-CR-MariaNeural), la respuesta la dice la marca (es-CR-JuanNeural), y el mismo par está
escrito en pantalla (pregunta en pequeño, respuesta como titular). Cierra con el bloque de
contacto —WhatsApp 6065 1612, el sitio, sin checkout, factura electrónica— dentro de la zona
segura, en las diez.

Todo lo que se dice sale del sitio de la marca: precios base, ≈35 batidos de 14 oz por pack,
mínimo 5 kg en Poás, tarifa plana por zona. Nada inventado.

Uso:  python3 fresas/carteles.py           # las diez, en 9:16
      python3 fresas/carteles.py 3 7       # solo esas
      python3 fresas/carteles.py --16x9     # además, versiones horizontales
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import montar_fresas as M          # voz, ajustes, normalización de audio
import rotular                     # zonas seguras 2026 (una sola definición en el taller)
import musica_fresas as MU

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = f"{RAIZ}/fresas/build"
SAL = f"{RAIZ}/salidas/fresas"
FPS = 24

# ── paleta de marca (idéntica a MARCA.md) ────────────────────────────────────────
VERDE = (23, 63, 48)
CREMA = (255, 250, 243)
ROJO = (189, 45, 66)
MIEL = (244, 215, 134)
TINTA = (34, 32, 30)

# FreeSans es un clon de Helvetica: es LA tipografía de cartel del siglo XX. DejaVu Sans
# Bold es más ancha y más «de sistema»; para titular a 150 px se nota.
FUENTE = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
# FreeSans no trae el colón (₡): lo dibuja como un «?» en un cajón. Para los precios se
# cae a DejaVu, que es la tipografía con la que el resto del taller escribe los montos.
FUENTE_ALT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

DUR_CUERPO = 6.4
DUR_CIERRE = 2.0
DUR = DUR_CUERPO + DUR_CIERRE          # 8,4 s

# ── las diez razones ─────────────────────────────────────────────────────────────
# Cada una: la objeción del cliente (pregunta), la respuesta (titular), el dato que la
# sostiene, y lo que dicen las dos voces.
SPECS = [
    dict(n=1, plano="congelada", color=VERDE, acento=MIEL,
         pregunta="¿Y si no es temporada?",
         titulo=["SE CONGELA", "EL MISMO DÍA"],
         dato="Del campo al congelador el mismo día. Por eso hay fresa todo el año.",
         voz_p="¿Y si no es temporada?",
         voz_r="Se congela el mismo día. Por eso hay fresa todo el año.",
         nota="La objeción número uno del negocio: la fruta es de temporada."),
    dict(n=2, plano="batido", color=ROJO, acento=CREMA,
         pregunta="¿Cuánto cuesta un batido?",
         titulo=["₡414", "POR BATIDO"],
         dato="₡14.500 ÷ 35 batidos de 14 oz ≈ ₡414. Precio base, más IVA, solo fruta.",
         voz_p="¿Cuánto cuesta un batido?",
         voz_r="Cuatrocientos catorce colones: catorce mil quinientos entre treinta y cinco.",
         nota="La cuenta a la vista: el precio por vaso, no el precio del pack."),
    dict(n=3, plano="barra", color=TINTA, acento=MIEL,
         pregunta="¿Y lo que se me madura?",
         titulo=["LA MERMA", "NO SE SIRVE"],
         dato="Una fresa que se pasa es un batido que no se vende. Congelada, no se pasa.",
         voz_p="¿Y lo que se me madura?",
         voz_r="La merma no se sirve. Congelada, la fresa no se pasa.",
         nota="Habla del dinero que se pierde, no de la fruta que se compra."),
    dict(n=4, plano="pulpa", color=VERDE, acento=CREMA,
         pregunta="¿Cuánto tiempo pierdo limpiando?",
         titulo=["LLEGA", "LISTA"],
         dato="Pulpa y congelada: sin limpiar, sin cortar, sin hielo. Se abre y se sirve.",
         voz_p="¿Cuánto tiempo pierdo limpiando?",
         voz_r="Llega lista. Sin limpiar, sin cortar, sin hielo.",
         nota="Para la soda en hora pico: el tiempo del que atiende es el costo real."),
    dict(n=5, plano="macro", color=ROJO, acento=CREMA,
         pregunta="¿Cuánta le echo al vaso?",
         titulo=["14 ONZAS", "SIN ADIVINAR"],
         dato="Un vaso de 14 oz por batido, siempre igual. La porción deja de ser un criterio.",
         voz_p="¿Cuánta le echo al vaso?",
         voz_r="Catorce onzas por batido. Siempre igual.",
         nota="Estandarizar la porción es lo que hace que el cliente vuelva."),
    dict(n=6, plano="mermelada", color=VERDE, acento=MIEL,
         pregunta="¿Y para el pan?",
         titulo=["MERMELADA", "DE TROZOS"],
         dato="2 kg a ₡7.800 base. Trozos, no jalea: se ve la fruta en el pan.",
         voz_p="¿Y para el pan?",
         voz_r="Mermelada de trozos, dos kilos. Se ve la fruta.",
         nota="El segundo producto: la panadería compra dos cosas, no una."),
    dict(n=7, plano="manos", color=CREMA, acento=ROJO, tip=TINTA,
         pregunta="¿De dónde viene?",
         titulo=["DE POÁS", "CON NEBLINA"],
         dato="Se recoge temprano en Poás y se congela el mismo día. Sin intermediarios.",
         voz_p="¿De dónde viene?",
         voz_r="De Poás. Se recoge temprano, cuando todavía hay neblina.",
         nota="Origen con nombre propio: es lo único que un competidor no puede copiar."),
    dict(n=8, plano="entrega", color=ROJO, acento=CREMA,
         pregunta="¿Cuánto es el envío?",
         titulo=["TARIFA PLANA", "POR ZONA"],
         dato="Tarifa plana por zona · mínimo 5 kg en Poás · se pide por WhatsApp.",
         voz_p="¿Cuánto es el envío?",
         voz_r="Tarifa plana por zona. Y en Poás, desde cinco kilos.",
         nota="La duda que frena la compra: el costo escondido del envío."),
    dict(n=9, plano="heladeria", color=VERDE, acento=CREMA,
         pregunta="¿Cómo lo pido?",
         titulo=["SIN", "CHECKOUT"],
         dato="Se pide por WhatsApp 6065 1612, con factura electrónica. Nadie le pide tarjeta.",
         voz_p="¿Cómo lo pido?",
         voz_r="Por WhatsApp, con factura electrónica. Sin checkout.",
         nota="Contacto explícito: la pieza no manda a un formulario, manda a un chat."),
    dict(n=10, plano="campo", color=TINTA, acento=MIEL,
         pregunta="¿Por qué fresas?",
         titulo=["QUE NO", "FALTE"],
         dato="Soda, panadería y heladería compran lo mismo: un pack que rinde y no se pasa.",
         voz_p="¿Por qué fresas?",
         voz_r="Porque no pueden faltar. Y porque un pack rinde y no se pasa.",
         nota="Cierre de la serie: la tesis de la marca, en dos palabras."),
]

# --- ENCUENTRO, bloque E «objeciones y confianza» (52-56) y bloque F «cómo nos encuentran» (57-61) ---
# La voz de estas siete es la del que ya quiere comprar y le falta un dato para decidirse.
SPECS += [
    dict(n=52, serie="nos", plano="congelada", color=VERDE, acento=MIEL,
         pregunta="¿Y si se me derrite en el camino?",
         titulo=["LLEGA", "CONGELADA"],
         dato="Va congelada y llega congelada. Poás, tarifa plana por zona.",
         voz_p="¿Y si se me derrite en el camino?",
         voz_r="Va congelada y llega congelada. Si llega blanda, no la recibe.",
         nota="La objeción logística, resuelta con lo que sí pasa: la cadena de frío."),
    dict(n=53, serie="nos", plano="barra", color=ROJO, acento=CREMA,
         pregunta="¿Tengo que pagar en línea?",
         titulo=["NADA DE", "CHECKOUT"],
         dato="Atención humana · factura electrónica · base + IVA.",
         voz_p="¿Tengo que pagar en línea?",
         voz_r="No hay checkout: se coordina por WhatsApp y se emite factura.",
         nota="En una soda el que paga es el dueño: quiere factura, no un carrito."),
    dict(n=54, serie="nos", plano="campo", color=TINTA, acento=MIEL,
         pregunta="¿Esto es fresa de afuera?",
         titulo=["HECHA", "AQUÍ"],
         dato="Poás, Costa Rica · sin intermediarios.",
         voz_p="¿Esto es fresa de afuera?",
         voz_r="Es de Poás. Se recoge aquí y se congela aquí.",
         nota="Origen como respuesta, no como discurso: una pregunta, dos palabras."),
    dict(n=55, serie="nos", plano="macro", color=VERDE, acento=CREMA,
         pregunta="¿Y si no me gusta?",
         titulo=["HABLA", "CON ALGUIEN"],
         dato="WhatsApp 6065 1612 · atención humana.",
         voz_p="¿Y si no me gusta?",
         voz_r="Me lo dice por WhatsApp. Aquí contesta una persona.",
         nota="No se promete devolución (el sitio no la ofrece): se promete conversación."),
    dict(n=57, serie="nos", plano="batido", color=ROJO, acento=MIEL,
         pregunta="¿Y después cómo lo pido?",
         titulo=["GUARDÁ", "ESTE VIDEO"],
         dato="WhatsApp 6065 1612 · fresas-costa-rica.vercel.app",
         voz_p="¿Y después cómo lo pido?",
         voz_r="Guardá el video. El número está en pantalla y en el sitio.",
         nota="Pide el guardado, que es la señal que más pesa para que la pieza vuelva."),
    dict(n=58, serie="nos", plano="campo", color=TINTA, acento=CREMA,
         pregunta="¿Cómo los busco?",
         titulo=["FRESAS DE", "COSTA RICA"],
         dato="La fresa es de Poás · atención por WhatsApp.",
         voz_p="¿Cómo los busco?",
         voz_r="Fresas de Costa Rica. La fresa es de Poás y se pide por WhatsApp.",
         nota="El nombre completo en pantalla: es lo que se teclea en el buscador."),
    dict(n=59, serie="nos", plano="entrega", color=VERDE, acento=MIEL,
         pregunta="¿Y si vivo aquí mismo?",
         titulo=["EN POÁS", "₡0 ENVÍO"],
         dato="Mínimo 5 kg en Poás · tarifa plana por zona.",
         voz_p="¿Y si vivo aquí mismo?",
         voz_r="En Poás no se cobra envío. El mínimo son cinco kilos.",
         nota="El vecino de Poás es el cliente más barato de servir: se le dice en pantalla."),
]


CONTACTO = dict(tel="6065 1612", sitio="fresas-costa-rica.vercel.app",
                linea="PEDIDOS POR WHATSAPP · SIN CHECKOUT",
                pie="sin checkout · factura electrónica · atención humana",
                precios="pack 5 kg ₡14.500 · pulpa 1 kg ₡13.000 · mermelada 2 kg ₡7.800 · base + IVA")


# ── tipografía ───────────────────────────────────────────────────────────────────
_ALT: dict = {}
_NODEF: dict = {}


def F(px: int):
    return ImageFont.truetype(FUENTE, int(px))


def _alt(px: int):
    if px not in _ALT:
        _ALT[px] = ImageFont.truetype(FUENTE_ALT, int(px))
    return _ALT[px]


def _falta(f, ch: str) -> bool:
    """¿La fuente no tiene este carácter? Se compara con el cajón de «no existe»."""
    clave = (f.size, ch)
    if clave in _NODEF:
        return _NODEF[clave]
    def _firma(c):
        tam = max(48, int(f.size * 1.6))
        lienzo = Image.new("L", (tam, tam), 0)
        ImageDraw.Draw(lienzo).text((4, 4), c, font=f, fill=255)
        return lienzo.tobytes()

    falt = _firma(ch) == _firma("\ue000")
    _NODEF[clave] = falt
    return falt


def _fuente_para(f, ch: str):
    return _alt(f.size) if _falta(f, ch) else f


def ancho(dib, txt: str, f, track: float = 0.0) -> float:
    """Ancho real del texto, carácter por carácter y con el espaciado que se dibuja."""
    if not txt:
        return 0.0
    base = sum(dib.textlength(ch, font=_fuente_para(f, ch)) for ch in txt)
    return base + track * f.size * max(0, len(txt) - 1)


def escribe(dib, xy, txt: str, f, fill, track: float = 0.0) -> None:
    """Dibuja con espaciado entre letras (a mano: PIL no lo trae)."""
    x, y = xy
    # siempre carácter por carácter: es la única forma de sustituir el colón (₡) que
    # FreeSans no trae y DejaVu sí
    paso = track * f.size
    for ch in txt:
        fch = _fuente_para(f, ch)
        dib.text((x, y), ch, font=fch, fill=fill)
        x += dib.textlength(ch, font=fch) + paso


def lineas_de(dib, texto: str, f, maxw: float) -> list[str]:
    palabras, out, actual = texto.split(), [], ""
    for p in palabras:
        cand = (actual + " " + p).strip()
        if ancho(dib, cand, f) <= maxw or not actual:
            actual = cand
        else:
            out.append(actual)
            actual = p
    if actual:
        out.append(actual)
    return out


def _ease_out(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def _aparicion(t: float, inicio: float, dur: float = 0.42) -> float:
    return _ease_out((t - inicio) / dur)


# ── composición ──────────────────────────────────────────────────────────────────
def _velo(im: Image.Image, formato: str) -> Image.Image:
    """Degradado oscuro de abajo hacia arriba: el tipo va sobre la foto, no sobre una caja.

    Un cartel no recorta la foto con un rectángulo opaco (eso es una tarjeta, no un cartel):
    la deja a sangre y baja un velo para que el tipo tenga contraste medible.
    """
    W, H = im.size
    capa = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(capa)
    ini = int(H * 0.26) if formato == "9x16" else int(H * 0.34)
    for y in range(ini, H):
        u = (y - ini) / max(H - ini, 1)
        d.line([(0, y), (W, y)], fill=int(196 * (u ** 0.75)))
    negro = Image.new("RGB", (W, H), (8, 12, 10))
    return Image.composite(negro, im, capa)


def _sombra(dib, xy, txt, f, fill, track=0.0):
    """Texto con sombra: sobre foto siempre, aunque haya velo."""
    x, y = xy
    for dx, dy in ((2, 3), (1, 2)):
        escribe(dib, (x + dx, y + dy), txt, f, (0, 0, 0, 120), track)
    escribe(dib, xy, txt, f, fill, track)


def _barra(dib, x0, x1, y0, y1, color):
    dib.rectangle([x0, y0, x1, y1], fill=color + (255,))


def dibujar_cuerpo(im: Image.Image, t: float, spec: dict, formato: str) -> Image.Image:
    """Compone el cartel de un fotograma: foto a sangre, barras de color y bloque de contacto."""
    W, H = im.size
    vertical = formato == "9x16"
    # si el cartel es de fondo claro (CREMA) el texto tiene que ser tinta: con crema sobre
    # crema el titular desaparece (pasó con la pieza 36 y se vio en la hoja de contacto)
    tip = spec.get("tip", TINTA if spec["color"] == CREMA else CREMA)
    acento = spec["acento"]
    im = _velo(im, formato)

    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    # la zona segura vertical es 120..880: el tipo no puede empezar en 84 (se lo come el
    # margen izquierdo). La barra de color sí va a sangre; el texto, dentro.
    # columna de texto vertical: 120..760. A la derecha de 780 están los botones de
    # TikTok desde y=840; la barra de color sí sangra, el texto no.
    Mx = 120 if vertical else 64
    Der = (760 if vertical else W - 64)

    if vertical:
        y_kick, y_preg, px_preg = 300, 600, 38
        y_bar, alto_bar, px_tit = 662, 166, 140
        y_dato, px_dato = 1008, 29
        y_regla = 1132
    else:
        y_kick, y_preg, px_preg = 54, 112, 26
        y_bar, alto_bar, px_tit = 150, 104, 78
        y_dato, px_dato = 376, 22
        y_regla = 466

    # 1 · cabecera
    a = _aparicion(t, 0.24)
    if a > 0:
        f_k = F(23 if vertical else 18)
        col = tuple(list(acento) + [int(245 * a)])
        _sombra(d, (Mx, y_kick), "FRESAS DE COSTA RICA", f_k, col, 0.16)
        num = (f"{spec['n']:02d}/10" if spec.get("serie", "razon") == "razon"
               else f"pieza {spec['n']:02d}")
        _sombra(d, (Der - ancho(d, num, f_k, 0.16), y_kick), num, f_k, col, 0.16)

    # 2 · la objeción del cliente; entra la primera
    a = _aparicion(t, 0.16)
    if a > 0:
        f_p = F(px_preg)
        dy = int((1 - a) * 18)
        # la pregunta también se apoya en la foto y también se mide: si detrás hay una
        # bolsa blanca, el crema se pierde (pieza 51). Mismo criterio que el dato.
        y1_p = y_preg + dy + int(px_preg * 1.32)
        fr = im.convert("L").crop((0, max(0, y_preg - 12), W, min(H, y1_p + 8)))
        q = list(fr.resize((96, 20)).getdata())
        p75p = sorted(q)[int(len(q) * 0.75)]
        alfap = 0 if p75p <= 78 else int(min(200, (1.0 - 78.0 / p75p) * 330))
        if alfap:
            velo_p = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(velo_p).rectangle([0, y_preg - 24, W, y1_p + 14],
                                             fill=(6, 8, 7, alfap))
            from PIL import ImageFilter as _IF2
            im = Image.alpha_composite(
                im.convert("RGBA"),
                velo_p.filter(_IF2.GaussianBlur(10))).convert("RGB")
        _sombra(d, (Mx, y_preg + dy), f"«{spec['pregunta']}»", f_p,
                tuple(list(CREMA if alfap else tip) + [int(240 * a)]))

    # 3 · la respuesta, en barras de color a sangre: el gesto de cartel de la serie
    for i, ln in enumerate(spec["titulo"]):
        a = _aparicion(t, 0.34 + 0.14 * i)
        if a <= 0:
            continue
        yb = y_bar + i * alto_bar
        dy = int((1 - a) * (30 if vertical else 18))
        _barra(d, 0, W, yb + dy, yb + dy + alto_bar - (6 if vertical else 4), spec["color"])
        # el hueco de 6 px entre las dos barras dejaba ver la foto: sobre una bolsa blanca
        # (pieza 51) se leía como un fallo de render, una línea brillante partiendo el
        # titular. El ritmo de dos barras se queda; el hueco se cierra con el mismo color.
        if i > 0 and a > 0:
            _barra(d, 0, W, yb + dy - (6 if vertical else 4), yb + dy,
                   tuple(spec["color"]))
        f_ln = F(px_tit)
        while ancho(d, ln, f_ln) > Der - Mx and f_ln.size > 40:
            f_ln = F(f_ln.size - 4)
        yy = yb + dy + (alto_bar - int(f_ln.size * 1.16)) // 2 + (4 if vertical else 2)
        escribe(d, (Mx, yy), ln, f_ln, tuple(list(tip) + [int(255 * a)]), -0.005)

    # el bloque de contacto se apoya en la FOTO, no en una barra: el color se elige
    # midiendo la franja (si es oscura, crema; si es clara, tinta). Antes se usaba `tip`
    # y el teléfono desaparecía sobre fotos oscuras (pieza 36).
    franja = im.convert("L").crop((0, y_dato - 30, W, min(H, y_regla + 110)))
    lum = sum(franja.resize((64, 32)).getdata()) / 2048
    col_foto = CREMA if lum < 118 else TINTA

    def _lum(c):
        return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

    # el número va en el acento del cartel; si ese acento no contrasta con la foto,
    # pasa a miel (el color con el que la marca dice los precios)
    col_tel = (acento if abs(_lum(acento) - lum) > 85
               else max([MIEL, CREMA, TINTA], key=lambda c: abs(_lum(c) - lum)))

    # 4 · el dato que sostiene la respuesta
    a = _aparicion(t, 0.94)
    if a > 0:
        f_d = F(px_dato)
        lineas_d = lineas_de(d, spec["dato"], f_d, Der - Mx)[:2]
        y1_d = y_dato + int(px_dato * 1.32) * max(1, len(lineas_d))
        # El color elegido por la MEDIA de la franja falla cuando la foto mezcla una bolsa
        # blanca con pulpa oscura: la media sale clara, el texto va en tinta y desaparece
        # sobre la parte oscura (pieza 51, se vio en la hoja de contacto). Aquí se mira el
        # PERCENTIL 75 —la parte clara que de verdad va a quedar detrás de las letras— y,
        # si pasa de 70, se pone un velo oscuro medido y se escribe siempre en crema.
        franja_d = im.convert("L").crop((0, max(0, y_dato - 12), W, min(H, y1_d + 12)))
        px_d = list(franja_d.resize((96, 24)).getdata())
        p75 = sorted(px_d)[int(len(px_d) * 0.75)]
        alfa = 0 if p75 <= 70 else int(min(205, (1.0 - 70.0 / p75) * 330))
        if alfa:
            velo_d = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(velo_d).rectangle([0, y_dato - 26, W, y1_d + 18],
                                             fill=(6, 8, 7, alfa))
            from PIL import ImageFilter as _IF
            im = Image.alpha_composite(
                im.convert("RGBA"),
                velo_d.filter(_IF.GaussianBlur(9))).convert("RGB")
        col_dato = CREMA if alfa else col_foto
        yy = y_dato
        for ln in lineas_d:
            _sombra(d, (Mx, yy), ln, f_d, tuple(list(col_dato) + [int(245 * a)]))
            yy += int(px_dato * 1.32)

    # 5 · contacto: regla, etiqueta y el número. Siempre en la zona segura, en las diez.
    a = _aparicion(t, 1.10)
    if a > 0:
        d.rectangle([0, y_regla, W, y_regla + 2],
                    fill=tuple(list(acento) + [int(240 * a)]))
        f1 = F(19 if vertical else 14)
        _sombra(d, (Mx, y_regla + (14 if vertical else 10)), CONTACTO["linea"], f1,
                tuple(list(col_tel) + [int(235 * a)]), 0.14)
        etq = CONTACTO["sitio"]
        # el sitio sólo cabe a la derecha si no pisa la etiqueta; si no, vive en el cierre
        if ancho(d, CONTACTO["linea"], f1, 0.14) + ancho(d, etq, f1, 0.06) + 60 < Der - Mx:
            _sombra(d, (Der - ancho(d, etq, f1, 0.06), y_regla + (14 if vertical else 10)),
                    etq, f1, tuple(list(col_foto) + [int(215 * a)]), 0.06)
        f2 = F(58 if vertical else 34)
        escribe(d, (Mx, y_regla + (38 if vertical else 26)), CONTACTO["tel"], f2,
                tuple(list(col_tel) + [int(255 * a)]), 0.01)

    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


def dibujar_cierre(im: Image.Image, t: float, spec: dict, formato: str) -> Image.Image:
    """El cierre: el cartel se come el cuadro. Número, tesis y contacto, nada más."""
    W, H = im.size
    vertical = formato == "9x16"
    # si el cartel es de fondo claro (CREMA) el texto tiene que ser tinta: con crema sobre
    # crema el titular desaparece (pasó con la pieza 36 y se vio en la hoja de contacto)
    tip = spec.get("tip", TINTA if spec["color"] == CREMA else CREMA)
    acento = spec["acento"]
    p = _ease_out((t - DUR_CUERPO) / 0.42)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(capa).rectangle([0, 0, W, H], fill=spec["color"] + (int(255 * p),))
    im = Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")
    if p < 0.3:
        return im

    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    Mx = 120 if vertical else 76
    Der = 760 if vertical else W - 76
    if vertical:
        escribe(d, (Mx, 300), f"FRESAS DE COSTA RICA · SERIE {_serie_nombre(spec)}", F(24),
               tuple(list(acento) + [int(235 * _ease_out((t - DUR_CUERPO - 0.28) / 0.4))]), 0.16)
        a = _ease_out((t - DUR_CUERPO - 0.34) / 0.5)
        escribe(d, (Mx, 348), f"{spec['n']:02d}", F(240),
               tuple(list(acento) + [int(255 * a)]), -0.02)
        a = _ease_out((t - DUR_CUERPO - 0.48) / 0.45)
        yy = 690
        for ln in spec["titulo"]:
            f_ln = F(92)
            while ancho(d, ln, f_ln) > Der - Mx and f_ln.size > 40:
                f_ln = F(f_ln.size - 4)
            escribe(d, (Mx, yy), ln, f_ln, tuple(list(tip) + [int(255 * a)]), -0.005)
            yy += 100
        for i, (txt, px, col, track) in enumerate((
                (CONTACTO["linea"], 24, tip, 0.14),
                (CONTACTO["tel"], 92, acento, 0.01),
                (CONTACTO["sitio"], 26, tip, 0.02),
                (CONTACTO["precios"], 21, tip, 0.01),
                (CONTACTO["pie"], 20, tip, 0.01))):
            a = _ease_out((t - DUR_CUERPO - 0.60 - 0.06 * i) / 0.36)
            if a <= 0:
                continue
            col_a = tuple(list(col) + [int((255 if i < 3 else 195) * a)])
            escribe(d, (Mx, 1020 + (0, 32, 138, 184, 216)[i]), txt, F(px), col_a, track)
    else:
        escribe(d, (Mx, 92), f"FRESAS DE COSTA RICA · SERIE {_serie_nombre(spec)}", F(16),
               tuple(list(acento) + [int(235 * _ease_out((t - DUR_CUERPO - 0.28) / 0.4))]), 0.16)
        a = _ease_out((t - DUR_CUERPO - 0.34) / 0.5)
        escribe(d, (Mx, 122), f"{spec['n']:02d}", F(150),
               tuple(list(acento) + [int(255 * a)]), -0.02)
        a = _ease_out((t - DUR_CUERPO - 0.48) / 0.45)
        yy = 322
        for ln in spec["titulo"]:
            escribe(d, (Mx, yy), ln, F(60), tuple(list(tip) + [int(255 * a)]), -0.005)
            yy += 64
        for i, (txt, px, col, track) in enumerate((
                (CONTACTO["linea"], 17, tip, 0.14),
                (CONTACTO["tel"], 54, acento, 0.01),
                (CONTACTO["sitio"], 17, tip, 0.02),
                (CONTACTO["precios"], 15, tip, 0.01))):
            a = _ease_out((t - DUR_CUERPO - 0.60 - 0.06 * i) / 0.36)
            if a <= 0:
                continue
            col_a = tuple(list(col) + [int((255 if i < 3 else 195) * a)])
            escribe(d, (Mx, 470 + (0, 22, 88, 114)[i]), txt, F(px), col_a, track)
    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


# ── render ───────────────────────────────────────────────────────────────────────
def _x_recorte(plano: str) -> int:
    ruta = f"{BUILD}/recortes.json"
    x = 437
    if os.path.exists(ruta):
        for ln in open(ruta):
            try:
                d = json.loads(ln)
                if d["nombre"] == f"{plano}_cartel":
                    return int(d["x"])
            except Exception:
                pass
    return x


def _fuente_frames(plano: str, formato: str):
    src = f"{BUILD}/shot_{plano}_cartel.mp4"
    if not os.path.exists(src):
        raise SystemExit(f"falta {src}: corre  python3 fresas/rodar_fresas.py --carteles")
    if formato == "9x16":
        vf = f"crop=405:720:{_x_recorte(plano)}:0,scale=1080:1920:flags=lanczos"
    else:
        vf = "scale=1280:720:flags=lanczos"
    return subprocess.Popen([M.ffmpeg(), "-v", "error", "-i", src, "-vf", vf,
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                            stdout=subprocess.PIPE)


def render(spec: dict, formato: str, solo_fondo: bool = False) -> tuple:
    W, H = (1080, 1920) if formato == "9x16" else (1280, 720)
    clave = f"cartel{spec['n']:02d}" + ("_v" if formato == "9x16" else "")
    mudo = f"{BUILD}/{clave}_fondo.mp4" if solo_fondo else f"{BUILD}/{clave}_mudo.mp4"
    lee = _fuente_frames(spec["plano"], formato)
    esc = subprocess.Popen([M.ffmpeg(), "-y", "-v", "error",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", mudo],
                           stdin=subprocess.PIPE)
    tam = W * H * 3
    n = 0
    while True:
        buf = lee.stdout.read(tam)
        if len(buf) < tam:
            break
        t = n / FPS
        im = Image.frombytes("RGB", (W, H), buf)
        if not solo_fondo:
            im = dibujar_cuerpo(im, t, spec, formato)
            if t >= DUR_CUERPO:
                im = dibujar_cierre(im, t, spec, formato)
        esc.stdin.write(im.tobytes())
        n += 1
    esc.stdin.close()
    esc.wait()
    lee.wait()
    dur_real = n / FPS
    print(f"  · cuadro {clave}: {n} fotogramas ({dur_real:.1f} s)")
    return mudo, dur_real


# ── audio: diálogo de dos voces + música ─────────────────────────────────────────
def _voz(texto: str, voz: str, destino: str) -> str:
    return M.voz_a_wav(texto, destino, voz=voz)


def audio(spec: dict, clave: str, dur: float) -> str:
    """Diálogo: pregunta (cliente) — pausa — respuesta (marca), con música por debajo."""
    p = f"{BUILD}/{clave}_p.wav"
    r = f"{BUILD}/{clave}_r.wav"
    _voz(spec["voz_p"], "es-CR-MariaNeural", p)
    _voz(spec["voz_r"], "es-CR-JuanNeural", r)
    dp, dr = M.dur_wav(p), M.dur_wav(r)
    t_p, t_r = 0.35, 0.35 + dp + 0.30
    slot_r = DUR_CUERPO - t_r - 0.25
    if dr > slot_r:                        # se acelera como mucho un 15 %, nunca se corta
        r_ok = f"{BUILD}/{clave}_r_ok.wav"
        M.ajustar_voz(r, r_ok, slot_r)
        r = r_ok
    mus = f"{BUILD}/musica.wav"
    if not os.path.exists(mus):
        MU.generar(dur + 4, mus)
    salida = f"{BUILD}/{clave}_mix.wav"
    subprocess.run([M.ffmpeg(), "-y", "-loglevel", "error", "-i", p, "-i", r, "-i", mus,
                    "-filter_complex",
                    f"[0:a]aresample=48000,adelay={int(t_p*1000)}|{int(t_p*1000)}[a];"
                    f"[1:a]aresample=48000,adelay={int(t_r*1000)}|{int(t_r*1000)}[b];"
                    f"[2:a]aresample=48000,volume=0.20,atrim=0:{dur:.2f},asetpts=N/SR/TB[m];"
                    f"[a][b][m]amix=inputs=3:normalize=0:dropout_transition=0,"
                    f"alimiter=limit=0.95[out]",
                    "-map", "[out]", "-ar", "48000", "-ac", "2", salida], check=True)
    return salida


def montar(spec: dict, formato: str) -> dict:
    mudo, dur = render(spec, formato)
    clave = f"cartel{spec['n']:02d}" + ("_v" if formato == "9x16" else "")
    mix = audio(spec, clave, dur)
    final_wav = f"{BUILD}/{clave}_final.wav"
    M.normalizar(mix, final_wav, dur)
    serie = spec.get("serie", "razon")
    nombre = f"FRESAS_{serie}{spec['n']:02d}_{int(dur)}s_{formato.replace('x', 'x')}.mp4"
    final = f"{SAL}/{nombre}"
    subprocess.run([M.ffmpeg(), "-y", "-v", "error", "-i", mudo, "-i", final_wav,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", final], check=True)
    # LAZO CERRADO sobre el MP4, igual que en los montajes: `normalizar()` trabaja sobre el
    # wav y se queda corta en las piezas donde la voz entra tarde (54 y 55 salieron a −16,7
    # LUFS: dentro del wav, fuera de la norma del archivo final). Aquí se mide el archivo.
    M.ajustar_mp4(final)
    print(f"  ✓ {nombre} · {os.path.getsize(final)/1048576:.2f} MB")
    return dict(pieza=clave, archivo=final, formato=formato, duracion=round(dur, 2),
                voz=[dict(linea=0, texto=spec["voz_p"], dur=round(M.dur_wav(f'{BUILD}/{clave}_p.wav'), 2)),
                     dict(linea=1, texto=spec["voz_r"], dur=round(M.dur_wav(f'{BUILD}/{clave}_r.wav'), 2))],
                info=[dict(plano=spec["plano"], t0=0.3, t1=DUR_CUERPO - 0.15,
                           rotulo=f"«{spec['pregunta']}» / {' '.join(spec['titulo'])}",
                           voz=spec["voz_r"], estilo="banda")])


def _serie_nombre(spec: dict) -> str:
    return "RAZÓN" if spec.get("serie", "razon") == "razon" else "ENCUENTRO"


def nombre_de(spec: dict, formato: str) -> str:
    serie = spec.get("serie", "razon")
    return f"{SAL}/FRESAS_{serie}{spec['n']:02d}_8s_{formato}.mp4"


def ficha(spec: dict, formato: str) -> dict:
    """Entrada de registro para una pieza que ya existe en disco."""
    ruta = nombre_de(spec, formato)
    if not os.path.exists(ruta):
        return {}
    sys.path.insert(0, RAIZ)
    import panel as _P
    dur = _P.specs(ruta)["dur"]
    clave = f"cartel{spec['n']:02d}" + ("_v" if formato == "9x16" else "")
    return dict(pieza=clave, archivo=ruta, formato=formato, duracion=round(dur, 2),
                voz=[dict(linea=0, texto=spec["voz_p"]), dict(linea=1, texto=spec["voz_r"])],
                info=[dict(plano=spec["plano"], t0=0.3, t1=DUR_CUERPO - 0.15,
                           rotulo=f"«{spec['pregunta']}» / {' '.join(spec['titulo'])}",
                           voz=spec["voz_r"], estilo="banda")])


def geometria(spec: dict, formato: str) -> dict:
    """Rectángulo del tipo, para que el QA compruebe contraste y zona segura."""
    W, H = (1080, 1920) if formato == "9x16" else (1280, 720)
    if formato == "9x16":
        rect = [120, 592, 760, 1246]
    else:
        rect = [64, 104, 1280 - 64, 662]
    # el bloque de contacto se apoya en la foto igual que el dato: también se mide
    y_regla = 1132 if formato == "9x16" else 466
    mx = 120 if formato == "9x16" else 64
    der = 760 if formato == "9x16" else W - 64
    # el rectángulo real del bloque: etiqueta + número. La primera estimación (+122) se
    # salía 44 px por debajo de la zona (1248) y el auditor lo marcó como fallo: medía el
    # rectángulo, no el texto. El texto sí cabe.
    contacto = [mx, y_regla + 10, der, y_regla + 108]
    # el dato es la línea que sostiene la respuesta y también se apoya en la foto: se mide
    # igual que el contacto (exento del suelo de 4,5 %, que es para rótulos grandes)
    y_dato, px_dato = (1008, 29) if formato == "9x16" else (376, 22)
    px_preg = 38 if formato == "9x16" else 26
    dato = [mx, y_dato - 6, der, y_dato + int(px_dato * 1.32) * 2]
    return dict(formato=formato, zona=rotular.ZONA[formato],
                cajas=[dict(plano=spec["plano"], t0=0.3, t1=DUR_CUERPO - 0.4,
                            estilo="banda", px=148, lineas=spec["titulo"], rect=rect),
                       dict(plano=spec["plano"] + " · pregunta", t0=0.3,
                            t1=DUR_CUERPO - 0.4, estilo="pregunta", px=px_preg,
                            lineas=[f"«{spec['pregunta']}»"],
                            rect=[mx, (600 if formato == "9x16" else 112) - 6,
                                  der, (600 if formato == "9x16" else 112)
                                  + int(px_preg * 1.4)], pie=True),
                       dict(plano=spec["plano"] + " · dato", t0=0.9,
                            t1=DUR_CUERPO - 0.4, estilo="dato", px=px_dato,
                            lineas=[spec["dato"][:40]], rect=dato, pie=True),
                       dict(plano=spec["plano"] + " · contacto", t0=0.6,
                            t1=DUR_CUERPO - 0.4, estilo="banda", px=58,
                            lineas=["6065 1612"], rect=contacto, pie=True)])


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    querer = [int(a) for a in args if a.isdigit()] or [s["n"] for s in SPECS]
    formatos = ["9x16"] + (["16x9"] if "--16x9" in sys.argv else [])
    if "--fondos" in sys.argv:
        # fondo de referencia para el QA: mismo plano, mismo pipeline, sin una sola letra.
        # Es el instrumento con el que se comprueba que el grado no tapó negros que la
        # foto no tenía: se compara el cartel contra su propio fondo, no contra la placa.
        for spec in SPECS:
            if spec["n"] in querer:
                render(spec, "9x16", solo_fondo=True)
        print("✓ fondos de referencia")
        return
    if "--solo-registro" in sys.argv:
        # vuelve a escribir el registro de lo que ya está en disco, sin re-renderizar
        reg = [ficha(s, f) for s in SPECS for f in formatos
               if os.path.exists(nombre_de(s, f))]
        reg = [r for r in reg if r]
        ruta = f"{BUILD}/montaje.json"
        previo = ([m for m in json.load(open(ruta)) if m["pieza"] not in {r["pieza"] for r in reg}]
                  if os.path.exists(ruta) else [])
        json.dump(previo + reg, open(ruta, "w"), ensure_ascii=False, indent=1)
        json.dump(SPECS, open(f"{BUILD}/carteles.json", "w"), ensure_ascii=False, indent=1)
        print(f"✓ registro con {len(previo) + len(reg)} entradas (sin re-renderizar)")
        return
    reg = []
    for spec in SPECS:
        if spec["n"] not in querer:
            continue
        print(f"\nRAZÓN {spec['n']:02d} · {spec['plano']}")
        for formato in formatos:
            reg.append(montar(spec, formato))
            clave = f"cartel{spec['n']:02d}" + ("_v" if formato == "9x16" else "")
            json.dump(geometria(spec, formato), open(f"{BUILD}/{clave}_rotulos.json", "w"),
                      ensure_ascii=False)
    # registro: se fusiona con lo que ya hay. Lo que NO se acaba de montar se respeta:
    # antes, montar una sola pieza borraba del registro a las demás (y el QA medía 1).
    ruta = f"{BUILD}/montaje.json"
    nuevas = {m["pieza"] for m in reg}
    previo = []
    if os.path.exists(ruta):
        previo = [m for m in json.load(open(ruta)) if m["pieza"] not in nuevas]
    json.dump(previo + reg, open(ruta, "w"), ensure_ascii=False, indent=1)
    json.dump(SPECS, open(f"{BUILD}/carteles.json", "w"), ensure_ascii=False, indent=1)
    print(f"\n✓ {len(reg)} piezas · registro con {len(previo) + len(reg)} entradas")


# --- serie ENCUENTRO (32-61): «que nos encuentren y sepan quiénes somos» -------------
SPECS += [
    dict(n=32, serie="nos", plano="manos", color=VERDE, acento=MIEL,
         pregunta="¿Y ustedes quiénes son?",
         titulo=["SOMOS", "LA FINCA"],
         dato="De Poás, sin intermediarios. Se pide por WhatsApp, contesta una persona.",
         voz_p="¿Y ustedes quiénes son?",
         voz_r="Fresas de Costa Rica. La fresa se recoge en Poás y se congela el mismo día.",
         nota="La pieza de presentación: quién habla, de dónde sale la fruta y por dónde se pide."),
    dict(n=37, serie="nos", plano="campo", color=TINTA, acento=MIEL,
         pregunta="¿Por qué la de Poás sabe distinto?",
         titulo=["AQUÍ NO", "SECA NUNCA"],
         dato="Tierra de volcán y neblina todo el año: la fruta madura despacio.",
         voz_p="¿Por qué la fresa de Poás sabe distinto?",
         voz_r="Porque aquí la neblina no deja secar la tierra, y la fruta madura despacio.",
         nota="El origen como argumento de sabor, no como postal."),
    dict(n=42, serie="nos", plano="batido", color=ROJO, acento=CREMA,
         pregunta="¿Cuánto me gano por vaso?",
         titulo=["35", "VASOS"],
         dato="₡14.500 ÷ 35 vasos de 14 oz = ₡414 por vaso. Precio base, más IVA.",
         voz_p="¿Cuánto me gano yo por vaso?",
         voz_r="Un pack rinde treinta y cinco vasos de catorce onzas. Ahí empieza su cuenta.",
         nota="El dato que más se reenvía: el rendimiento, con la cuenta al lado."),
]


# --- ENCUENTRO, bloque C «La cuenta» (43-46): precio, rendimiento y envío -------------
# Los cuatro guiones del bloque C de `GUIONES_30.md`. La cuenta se dice una vez y se deja en
# pantalla: es lo que la gente guarda y reenvía (ver `TENDENCIAS_2026.md`).
SPECS += [
    dict(n=43, serie="nos", plano="congelada", color=VERDE, acento=MIEL,
         pregunta="¿Qué trae el pack?",
         titulo=["5 KG", "5 BOLSAS"],
         dato="Fresa ₡14.500 · pulpa ₡13.000, en bolsas de 1 kg. Precio base, más IVA.",
         voz_p="¿Qué trae el pack de cinco kilos?",
         voz_r="Cinco kilos de fresa congelada. La pulpa viene en cinco bolsas de un kilo.",
         nota="La pregunta que frena la compra por mayor: qué hay adentro del pack."),
    dict(n=44, serie="nos", plano="mermelada", color=TINTA, acento=MIEL,
         pregunta="¿Y para el pan?",
         titulo=["MERMELADA", "DE TROZOS"],
         dato="Cubeta de 2 kg · ₡7.800 base. Cliente frecuente ₡7.200, más IVA.",
         voz_p="¿Y para el pan?",
         voz_r="Mermelada artesanal con trozos, cubeta de dos kilos, siete mil ochocientos base.",
         nota="El segundo producto, no como anexo: la mermelada abre la mañana."),
    dict(n=45, serie="nos", plano="entrega", color=ROJO, acento=CREMA,
         pregunta="¿Y el envío cuánto es?",
         titulo=["TARIFA PLANA", "POR ZONA"],
         dato="Poás ₡0 · Alajuela ₡2.500 · San José ₡4.500 · Liberia ₡9.500. Más IVA.",
         voz_p="¿Y el envío cuánto cuesta?",
         voz_r="Tarifa plana por zona: Poás sin costo, Alajuela dos mil quinientos, San José "
               "cuatro mil quinientos, Liberia nueve mil quinientos.",
         nota="La objeción más caro del recorrido, resuelta con la tarifa a la vista."),
    dict(n=46, serie="nos", plano="macro", color=VERDE, acento=MIEL,
         pregunta="¿Cuánta fresa le echo al vaso?",
         titulo=["14 ONZAS", "POR VASO"],
         dato="Un vaso de 14 oz por batido. Un pack de 5 kg rinde ≈35.",
         voz_p="¿Cuánta fresa le echo al vaso?",
         voz_r="Un vaso de catorce onzas por batido. Un pack de cinco kilos rinde unos "
               "treinta y cinco.",
         nota="Cierra el bloque C con la medida exacta: sin adivinar el rendimiento."),
]

# --- ENCUENTRO, bloque D «Cómo se usa» (49): la mermelada en la mañana -----------------
SPECS += [
    dict(n=49, serie="nos", plano="mermelada", color=VERDE, acento=MIEL,
         pregunta="¿Y la mermelada aguanta?",
         titulo=["AGUANTA", "EL PAN"],
         dato="Cubeta de 2 kg · ₡7.800 base. De trozos y de fresa de verdad.",
         voz_p="¿Y la mermelada aguanta el pan caliente?",
         voz_r="Es de trozos y de fresa de verdad. Aguanta el pan caliente sin desaparecer.",
         nota="La mermelada se prueba en el pan, no en la cuchara: la objeción real de la mañana."),
    dict(n=51, serie="nos", plano="pulpa", color=TINTA, acento=CREMA,
         pregunta="¿Es fresa de verdad?",
         titulo=["SOLO", "FRUTA"],
         dato="Pulpa 100 % natural: triturada y congelada. 5 kg ₡13.000 base + IVA.",
         voz_p="¿Es fresa de verdad o es sirope?",
         voz_r="Pulpa triturada y congelada. Solo fruta, sin nada más.",
         nota="Cierra el bloque D con lo que la gente sospecha de una pulpa: que no lleve fruta."),
]


# --- ENCUENTRO, bloque A y B (33-41): quiénes somos y el volcán -----------------------
SPECS += [
    dict(n=33, serie="nos", plano="barra", color=TINTA, acento=MIEL,
         pregunta="¿Y quién me contesta?",
         titulo=["CONTESTA", "UNA PERSONA"],
         dato="Sin checkout, sin carrito y sin cuenta: se conversa y se coordina la entrega.",
         voz_p="¿Y quién me va a contestar?",
         voz_r="Una persona. Se pide por WhatsApp, se conversa y se coordina la entrega.",
         nota="El canal es la promesa: en un país donde llenar un formulario es sospechoso."),
    dict(n=34, serie="nos", plano="entrega", color=ROJO, acento=CREMA,
         pregunta="¿Me dan factura?",
         titulo=["FACTURA", "ELECTRÓNICA"],
         dato="Para cafeterías, sodas y cocinas que llevan cuenta. Precio base, más IVA.",
         voz_p="¿Me dan factura?",
         voz_r="Sí, factura electrónica. Precio base, más IVA, como debe ser.",
         nota="La factura no es burocracia: es estatus. Habla con el que lleva libros."),
    dict(n=35, serie="nos", plano="pulpa", color=VERDE, acento=CREMA,
         pregunta="¿Y si soy pequeño?",
         titulo=["DESDE", "5 KILOS"],
         dato="Mínimo 5 kg en Poás y 10 kg en las demás zonas. Nadie tiene que empezar grande.",
         voz_p="¿Y si soy pequeño?",
         voz_r="En Poás se empieza desde cinco kilos. En las demás zonas, desde diez.",
         nota="Baja la barrera de entrada sin prometer nada que el sitio no diga."),
    dict(n=36, serie="nos", plano="campo", color=CREMA, acento=TINTA,
         pregunta="¿Y esto quién lo hace?",
         titulo=["ESTO ES", "UNA FINCA"],
         dato="En Poás, a la orilla del volcán. Recogida temprano, congelada el mismo día.",
         voz_p="¿Y esto quién lo hace?",
         voz_r="Una finca en Poás, a la orilla del volcán. La fruta se recoge temprano y se congela el mismo día.",
         nota="La pieza de presentación: el lugar hace de logotipo."),
    dict(n=38, serie="nos", plano="manos", color=ROJO, acento=CREMA,
         pregunta="¿A qué hora la recogen?",
         titulo=["ANTES QUE", "EL SOL"],
         dato="Recogida temprano y al congelador el mismo día. La hora es el sabor.",
         voz_p="¿A qué hora la recogen?",
         voz_r="Temprano: antes de que el sol caliente, y al congelador el mismo día.",
         nota="La madrugada como prueba de frescura, sin decir «fresco»."),
    dict(n=39, serie="nos", plano="congelada", color=TINTA, acento=MIEL,
         pregunta="¿Y cuánto tarda en congelarse?",
         titulo=["DEL VOLCÁN", "AL FRÍO"],
         dato="El mismo día. Esa es toda la distancia: de la mata al congelador.",
         voz_p="¿Cuánto tarda del campo al congelador?",
         voz_r="El mismo día. Esa es toda la distancia: de la mata al frío.",
         nota="El proceso contado como distancia, no como promesa."),
    dict(n=40, serie="nos", plano="macro", color=ROJO, acento=CREMA,
         pregunta="¿Por qué la congelada sabe mejor?",
         titulo=["MADURA", "NO VERDE"],
         dato="Se congela madura: no tiene que aguantar el viaje hasta una góndola.",
         voz_p="¿Por qué la congelada sabe mejor que la fresca del súper?",
         voz_r="Porque esa se recoge verde para que aguante el viaje. Esta madura en la mata.",
         nota="La comparación incómoda, dicha sin insultar a nadie."),
    dict(n=41, serie="nos", plano="entrega", color=VERDE, acento=MIEL,
         pregunta="¿Y quién la trae?",
         titulo=["SIN", "INTERMEDIARIOS"],
         dato="Ruta desde Poás, tarifa plana por zona. De la finca a la puerta.",
         voz_p="¿Y quién la trae hasta aquí?",
         voz_r="Nosotros. De la finca a la puerta, sin intermediarios en medio.",
         nota="Cierra el bloque de origen con la logística: el que siembra es el que entrega."),
]

if __name__ == "__main__":
    main()
