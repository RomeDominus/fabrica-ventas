#!/usr/bin/env python3
"""
GRÁFICOS DE MARCA — el sello (guion 17) y las placas fijas del carrusel (guion 18).

Son las dos piezas que no se resuelven con una placa fotográfica: el sello es un medallón
dibujado con PIL que se anima como un tampón de tinta (entra, se asienta, se queda) y el
carrusel necesita un mapa de tarifas que no existe en ninguna foto.

Norma del taller, la misma de siempre: nada se cuenta que no esté en el sitio de la marca
—precios base, zona por zona, mínimos— y todo el tipo vive dentro de `rotular.ZONA`, para
que el auditor mida lo mismo que en los vídeos.

Uso:
  python3 fresas/graficos_fresas.py --sello        # d17: 1:1, 8 s, con marimba
  python3 fresas/graficos_fresas.py --carrusel     # 5 placas fijas 4:5 (2 a 6)
  python3 fresas/graficos_fresas.py                # las dos cosas
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import montar_fresas as M          # noqa: E402  (ffmpeg, normalizar)
import musica_fresas as MU         # noqa: E402
import rotular                     # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = f"{RAIZ}/fresas/build"
SAL = f"{RAIZ}/salidas/fresas"
CARP = f"{SAL}/carrusel"
PLATES = f"{RAIZ}/fresas/plates"
FPS = 24
SS = 4                              # supermuestreo del dibujo vectorial

# paleta de marca (idéntica a MARCA.md / carteles.py)
VERDE = (23, 63, 48)
CREMA = (255, 250, 243)
ROJO = (189, 45, 66)
MIEL = (244, 215, 134)
TINTA = (34, 32, 30)

FUENTE = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
FUENTE_ALT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"   # tiene el ₡


# ─────────────────────────────────────────────────────────── tipografía
def fnt(px: int, alt: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FUENTE_ALT if alt else FUENTE, px)


def txt(dib, xy, s, px, color, alt=False, anchor="la", track=0.0):
    """Texto con interletraje manual (PIL no lo trae y sin él todo parece de sistema)."""
    f = fnt(px, alt)
    if not track:
        dib.text(xy, s, font=f, fill=color, anchor=anchor)
        return dib.textbbox(xy, s, font=f, anchor=anchor)
    ancho = sum(dib.textlength(c, font=f) + track * px for c in s) - track * px
    x, y = xy
    if anchor[0] == "m" or anchor[0] == "c":
        x -= ancho / 2
    elif anchor[0] == "r":
        x -= ancho
    x0 = x
    for c in s:
        dib.text((x, y), c, font=f, fill=color, anchor="l" + anchor[1])
        x += dib.textlength(c, font=f) + track * px
    return (x0, y, x, y + f.size)


def _wrap(dib, s, f, maxw):
    """Envuelve por palabras sin partir los « · » de las listas de cantones."""
    if dib.textlength(s, font=f) <= maxw:
        return [s]
    partes, linea, salida = s.split(" "), "", []
    for p in partes:
        cand = (linea + " " + p).strip()
        if dib.textlength(cand, font=f) <= maxw or not linea:
            linea = cand
        else:
            salida.append(linea)
            linea = p
    if linea:
        salida.append(linea)
    return salida


def _suave(im: Image.Image) -> Image.Image:
    return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)


def _ease(t: float) -> float:
    """Salida suave (cubic out): la curva con la que entra todo en el taller."""
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


# ─────────────────────────────────────────────────────────── el sello
def _bez(p0, p1, p2, p3, n=24):
    """Bezier cúbica muestreada: el contorno de la fresa son cuatro de estas."""
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def _fresa(lado: int) -> Image.Image:
    """Fresa vectorial: cuerpo cónico, semillas en rombo y corona de hojas.

    Se dibuja a `SS`× y se reduce: a 240 px de medallón, un borde sin supermuestreo se ve
    escalonado en el móvil.
    """
    L = lado * SS
    im = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    cx = L / 2
    ancho, alto = L * 0.70, L * 0.72
    top = L * 0.20                      # hombro del cuerpo
    radio_h = ancho * 0.30

    # 1) hombro: media elipse CONVEXA (izquierda → derecha pasando por arriba). El signo
    #    importa: con el seno al revés el hombro salía cóncavo y la fresa parecía un lazo.
    pts = [(cx + (ancho / 2) * math.cos(math.pi - math.pi * i / 28),
            top + radio_h - radio_h * math.sin(math.pi - math.pi * i / 28))
           for i in range(29)]
    izq, der = (cx - ancho / 2, top + radio_h), (cx + ancho / 2, top + radio_h)
    # 2) bajada por la derecha hasta la punta y vuelta por la izquierda
    punta = (cx, top + alto)
    punta = (cx, top + alto)
    der_pts = _bez(der, (cx + ancho * 0.46, top + alto * 0.55),
                   (cx + ancho * 0.16, top + alto * 0.86), punta)
    izq_pts = _bez(punta, (cx - ancho * 0.16, top + alto * 0.86),
                   (cx - ancho * 0.46, top + alto * 0.55), izq)
    cuerpo_pts = pts + der_pts[1:] + izq_pts[1:]
    d = ImageDraw.Draw(im)
    d.polygon(cuerpo_pts, fill=ROJO)

    cuerpo = Image.new("L", (L, L), 0)
    ImageDraw.Draw(cuerpo).polygon(cuerpo_pts, fill=255)
    # el borde interior se come las semillas: la máscara se erosiona un poco
    adentro = cuerpo.filter(ImageFilter.MinFilter(int(L * 0.012) * 2 + 1))

    # 3) semillas: se colocan MIDIENDO el ancho del cuerpo en cada fila (numpy), no a ojo.
    #    Así quedan repartidas por todo el fruto; a ojo se apelotonaban en el centro y el
    #    lado izquierdo se veía vacío.
    mascara = np.asarray(adentro) > 0
    sem = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sem)
    paso_y = L * 0.062
    y = top + alto * 0.13
    fi = 0
    while y < top + alto * 0.84:
        fila = mascara[int(y)] if 0 <= int(y) < L else None
        if fila is not None and fila.any():
            xs = np.flatnonzero(fila)
            x0, x1 = xs[0], xs[-1]
            hueco = L * 0.075
            n = max(1, int((x1 - x0 - hueco) / hueco) + 1)
            for c in range(n):
                x = x0 + hueco * 0.6 + c * (x1 - x0 - hueco * 1.2) / max(1, n - 1 if n > 1 else 1)
                rx, ry = L * 0.0095, L * 0.015
                ds.ellipse((x - rx, y - ry, x + rx, y + ry), fill=MIEL + (255,))
        y += paso_y
        fi += 1
    sem.putalpha(Image.composite(sem.getchannel("A"), Image.new("L", (L, L), 0), adentro))
    im = Image.alpha_composite(im, sem)

    # 4) corona: cinco hojas picudas y rabito
    d = ImageDraw.Draw(im)
    base = (cx, top + radio_h * 0.70)
    for k in range(5):
        a = math.radians(-90 + (k - 2) * 33)
        largo = L * (0.155 if abs(k - 2) < 2 else 0.125)
        ancho_h = L * 0.040
        fin = (base[0] + math.cos(a) * largo * 1.15, base[1] + math.sin(a) * largo * 1.15)
        perp = (-math.sin(a), math.cos(a))
        d.polygon([base,
                   (base[0] + math.cos(a) * largo * 0.55 + perp[0] * ancho_h,
                    base[1] + math.sin(a) * largo * 0.55 + perp[1] * ancho_h),
                   fin,
                   (base[0] + math.cos(a) * largo * 0.55 - perp[0] * ancho_h,
                    base[1] + math.sin(a) * largo * 0.55 - perp[1] * ancho_h)],
                  fill=(52, 128, 78))
    d.line([base, (base[0] + L * 0.02, base[1] - L * 0.10)], fill=(52, 128, 78),
           width=int(L * 0.020))

    # 5) luz: un brillo tenue arriba a la izquierda para que no parezca una calcomanía
    luz = Image.new("L", (L, L), 0)
    # el brillo se queda pequeño y arriba a la izquierda: cuando era grande lavaba las
    # semillas de medio cuerpo y la fresa parecía tener un lado vacío
    ImageDraw.Draw(luz).ellipse((cx - ancho * 0.40, top + alto * 0.03,
                                 cx - ancho * 0.12, top + alto * 0.24), fill=46)
    luz = luz.filter(ImageFilter.GaussianBlur(L * 0.060))
    blanco = Image.new("RGBA", (L, L), (255, 255, 255, 0))
    blanco.putalpha(Image.composite(luz, Image.new("L", (L, L), 0), cuerpo))
    return _suave(Image.alpha_composite(im, blanco))


def _arco(dib, texto, cx, cy, r, px, color, centro=-90, track=0.12, alt=False,
          invertido=False):
    """Texto siguiendo un círculo, letra a letra.

    `invertido` es el tramo de ABAJO: ahí las letras giran al revés (se leían boca abajo
    en la primera prueba) y el recorrido va de izquierda a derecha en sentido contrario.
    """
    f = fnt(px, alt)
    anchos = [dib.textlength(c, font=f) + track * px for c in texto]
    total = sum(anchos) - track * px
    paso = math.degrees(total / 2 / r)
    ang = centro + paso if invertido else centro - paso
    for c, w in zip(texto, anchos):
        avance = -math.degrees(w / 2 / r) if invertido else math.degrees(w / 2 / r)
        a = math.radians(ang + avance)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        glifo = Image.new("RGBA", (px * 2, px * 2), (0, 0, 0, 0))
        ImageDraw.Draw(glifo).text((px, px), c, font=f, fill=color, anchor="mm")
        giro = -(math.degrees(a) + 90) + (180 if invertido else 0)
        glifo = glifo.rotate(giro, resample=Image.BICUBIC, center=(px, px))
        dib._image.paste(glifo, (int(x) - px, int(y) - px), glifo)
        ang += -math.degrees(w / r) if invertido else math.degrees(w / r)


def _fit(lineas, px_max, maxw, px_min=18, alt=False, track=0.0):
    """Cuerpo más grande que entra: se prueban de `px_max` hacia abajo, de dos en dos.

    El interletraje se cuenta: sin él, el 16:9 daba el titular por bueno y luego lo dibujaba
    con +6 % de tracking, que es lo que cortaba la «A» final contra el borde.
    """
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    for px in range(px_max, px_min - 1, -2):
        fuente = fnt(px, alt)
        if all(d.textlength(l, font=fuente) + track * px * max(1, len(l) - 1) <= maxw
               for l in lineas):
            return px
    return px_min


def _diseno(W: int, H: int, fmt: str) -> dict:
    """Coloca el sello y el tipo DENTRO de la zona segura del formato.

    Dos armados, no uno estirado: cuadrado y vertical apilan (medallón arriba, tipo abajo);
    horizontal pone el medallón a la izquierda y el tipo a la derecha, que es como se compone
    un cierre en 16:9 sin dejar dos franjas muertas.

    En vertical el nombre no cabe en una línea con cuerpo legible, así que se parte en dos:
    bajar el cuerpo hasta que entrara habría dejado el titular al 3,4 % del alto.
    """
    z = rotular.ZONA[fmt]
    y0, y1 = z["top"], min(z["bottom"], z["iconos_y"])
    Hv, Wv = y1 - y0, z["right"] - z["left"]
    horiz = W > H * 1.15
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))

    if horiz:
        R = int(min(Hv * 0.40, Wv * 0.20))
        cx, cy = z["left"] + R, (y0 + y1) // 2
        tx = cx + R + int(W * 0.045)
        maxw = z["right"] - tx
        tit = _fit(["FRESAS DE COSTA RICA"], int(Hv * 0.115), maxw, track=0.06)
        baja = max(int(tit * 0.80), int(0.047 * H))
        pie = max(18, int(tit * 0.44))
        alto = tit + int(baja * 2.9) + int(pie * 2.8)
        ty = cy - alto // 2 + int(tit * 0.55)
        baja_y = ty + int(tit * 1.55)
        rule_y = baja_y + int(baja * 1.62)
        pie_y = rule_y + int(pie * 1.45)
        return dict(R=R, cx=cx, cy=cy, tit=tit, baja_px=baja, pie_px=pie, anchor="la",
                    tit_lineas=["FRESAS DE COSTA RICA"], tit_y=ty, baja_y=baja_y,
                    rule=((tx, rule_y), (z["right"], rule_y)), pie=(tx, pie_y),
                    rect_t=[tx, ty - int(tit * 0.85), z["right"], ty + int(tit * 0.30)],
                    rect_b=[tx, baja_y - int(baja * 0.85), z["right"], baja_y + int(baja * 0.35)],
                    rect_p=[tx, pie_y - int(pie * 0.35), z["right"], pie_y + int(pie * 1.35)])

    # vertical / cuadrado: se resuelve el cuerpo del tipo contra el alto disponible, y el
    # medallón se queda con lo que sobra (nunca al revés: el tipo es lo que se lee)
    for dos in (False, True):
        lineas = ["FRESAS DE", "COSTA RICA"] if dos else ["FRESAS DE COSTA RICA"]
        n = len(lineas)
        for tit in range(int(0.062 * min(W, H)) if not dos else int(0.060 * H), 29, -2):
            if not all(d.textlength(l, font=fnt(tit)) + 0.06 * tit * (len(l) - 1) <= Wv
                       for l in lineas):
                continue
            baja = 0 if dos else max(int(tit * 0.80), int(0.047 * H))
            if baja and (d.textlength("DEL CAMPO A SU COCINA", font=fnt(baja))
                         + 0.05 * baja * 21) > Wv:
                baja = 0                      # no cabe al cuerpo mínimo: mejor sin bajada
            # en Stories la banda segura mide 550 px: el pie de contacto se come el sitio
            # del medallón. Ahí el cierre va sin pie (el número va en el post, no en el vídeo).
            pie = 0 if Hv < 0.62 * H else max(20, int(tit * 0.45))
            alt_txt = (tit * 1.22 * n + (baja * 2.2 if baja else 0) + pie * 2.6)
            hueco = 0.06 * Hv
            R = int(min(Wv * 0.31, (Hv - alt_txt - hueco) / 2))
            if R >= 0.155 * Hv and tit >= 0.046 * H:
                break
        else:
            continue
        break
    else:
        raise RuntimeError(f"el sello no entra en {fmt}")
    alto = 2 * R + int(hueco) + alt_txt
    top = y0 + max(0, int((Hv - alto) / 2))
    # OJO: la zona del 9:16 NO está centrada en el cuadro (el raíl de iconos la corre a la
    # izquierda: 120…880). Centrar en W//2 sacaba el titular 40 px fuera por la derecha.
    cx, cy = (z["left"] + z["right"]) // 2, top + R
    tit_y = cy + R + int(hueco)
    baja_y = tit_y + int(tit * 1.22) * n + (int(baja * 0.30) if baja else 0)
    rule_y = (baja_y + int(baja * 1.30)) if baja else (tit_y + int(tit * 1.22) * n + int(0.02 * Hv))
    pie_y = (rule_y + int(pie * 1.25)) if pie else rule_y
    return dict(R=R, cx=cx, cy=cy, tit=tit, baja_px=baja, pie_px=pie, anchor="ma",
                tit_lineas=lineas, tit_y=tit_y, baja_y=baja_y,
                rule=((z["left"] + int(W * 0.05), rule_y), (z["right"] - int(W * 0.05), rule_y)),
                pie=(cx, pie_y),
                rect_t=[cx - Wv // 2, tit_y - int(tit * 0.85), cx + Wv // 2,
                        tit_y + int(tit * 1.22) * (n - 1) + int(tit * 0.30)],
                rect_b=[cx - Wv // 2, baja_y - int(baja * 0.85), cx + Wv // 2,
                        baja_y + int(baja * 0.35)] if baja else None,
                rect_p=[cx - Wv // 2, pie_y - int(pie * 0.35), cx + Wv // 2,
                        pie_y + int(pie * 1.35)] if pie else None)


def _marca(lado: int, color, alpha: int = 255) -> Image.Image:
    """Silueta de la fresa en un solo color: marca de agua, no logotipo."""
    f = _fresa(lado)
    m = f.getchannel("A")
    out = Image.new("RGBA", f.size, color + (0,))
    out.putalpha(m.point(lambda v: int(v * alpha / 255)))
    return out


def _medallon(R: int, arco: bool = True) -> Image.Image:
    """El medallón a 4× y reducido: aro, doble filete, fresa y los dos arcos de texto."""
    med = Image.new("RGBA", (2 * R * SS, 2 * R * SS), (0, 0, 0, 0))
    dm = ImageDraw.Draw(med)
    c = R * SS
    dm.ellipse((c - R * SS + 6, c - R * SS + 6, c + R * SS - 6, c + R * SS - 6), fill=VERDE)
    dm.ellipse((c - R * SS + 16, c - R * SS + 16, c + R * SS - 16, c + R * SS - 16),
               outline=MIEL, width=int(2.2 * SS))
    dm.ellipse((c - R * SS + 62, c - R * SS + 62, c + R * SS - 62, c + R * SS - 62),
               outline=MIEL, width=int(1.2 * SS))
    med = _suave(med)
    fl = int(R * 1.42)
    med.alpha_composite(_fresa(fl), (int(R - fl / 2), int(R - fl / 2) - int(R * 0.02)))
    if not arco:
        return med
    dm = ImageDraw.Draw(med)
    _arco(dm, "FRESAS DE COSTA RICA", R, R, R * 0.845, max(14, int(R * 0.127)), MIEL, -90, 0.10)
    _arco(dm, "POÁS · COSTA RICA", R, R, R * 0.845, max(12, int(R * 0.110)), MIEL, 90, 0.14,
          invertido=True)
    return med


def _fondo(W: int, H: int) -> Image.Image:
    base = Image.new("RGB", (W, H), CREMA)
    rng = np.random.default_rng(7)
    grano = rng.normal(0, 2.4, (H, W, 1)).astype(np.float32)
    base = Image.fromarray(np.clip(np.asarray(base, np.float32) + grano, 0, 255)
                           .astype(np.uint8))
    halo = Image.new("L", (W, H), 0)
    ImageDraw.Draw(halo).ellipse((W * 0.12, -H * 0.55, W * 0.88, H * 0.55), fill=26)
    halo = halo.filter(ImageFilter.GaussianBlur(120))
    return Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), base, halo)


def sello(fmt: str = "1x1", pista: str | None = None) -> str:
    """d17 · cierre de marca en `fmt`. El sello entra como un tampón: asienta y se queda."""
    W, H = rotular.TAM[fmt]
    L = _diseno(W, H, fmt)
    DUR = 8.0
    n = int(DUR * FPS)
    os.makedirs(BUILD, exist_ok=True)
    base = _fondo(W, H)
    med = _medallon(L["R"], arco=L["R"] >= 150)
    R = L["R"]

    mudo = f"{BUILD}/d17_{fmt}_mudo.mp4"
    ff = M.ffmpeg()
    proc = subprocess.Popen([ff, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                             "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                             "-threads", "2", "-pix_fmt", "yuv420p", mudo],
                            stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        im = base.copy()
        # 1) el medallón asienta: escala 0,965 → 1 y aparece en medio segundo
        e = _ease((t - 0.10) / 0.90)
        esc = 0.965 + 0.035 * e
        op = int(255 * _ease((t - 0.05) / 0.55))
        m2 = med.resize((int(2 * R * esc), int(2 * R * esc)), Image.LANCZOS)
        if op < 255:
            m2.putalpha(m2.getchannel("A").point(lambda v, o=op: int(v * o / 255)))
        im.paste(m2, (L["cx"] - m2.width // 2, L["cy"] - m2.height // 2), m2)
        d = ImageDraw.Draw(im)

        # 2) el tipo sube 22 px y entra después del medallón
        e2 = _ease((t - 0.55) / 0.75)
        if e2 > 0:
            col = tuple(int(CREMA[k] + (VERDE[k] - CREMA[k]) * e2) for k in range(3))
            dy = int(22 * (1 - e2))
            an = L["anchor"]
            for k, ln in enumerate(L["tit_lineas"]):
                txt(d, (L["cx"] if an == "ma" else L["pie"][0],
                        L["tit_y"] + dy + k * int(L["tit"] * 1.22)), ln, L["tit"], col,
                    anchor=an, track=0.06)
            if L["baja_px"]:
                txt(d, (L["cx"] if an == "ma" else L["pie"][0], L["baja_y"] + dy),
                    "DEL CAMPO A SU COCINA", L["baja_px"], col, anchor=an, track=0.05)
        # 3) filete y pie de contacto, también dentro de la zona segura
        e3 = _ease((t - 1.15) / 0.6)
        if L["rect_p"] is None:
            e3 = 0
        if e3 > 0:
            (x0, y0), (x1, y1) = L["rule"]
            medio = (x0 + x1) // 2
            hx = int((x1 - x0) / 2 * e3)
            d.line([(medio - hx, y0), (medio + hx, y1)], fill=MIEL, width=3)
            if e3 > 0.6:
                txt(d, L["pie"], "PEDIDOS: WHATSAPP 6065 1612", L["pie_px"], TINTA,
                    anchor=L["anchor"], track=0.08, alt=True)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    proc.wait()

    fin = f"{SAL}/FRESAS_d17_8s_{fmt}.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", mudo, "-i", pista,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", fin], check=True)
    # geometría para el auditor: los mismos campos que `rotular.quemar`
    json.dump(dict(formato=fmt, zona=rotular.ZONA[fmt], cajas=[
        dict(plano="titular", t0=0.55, t1=DUR, estilo="caja", px=L["tit"],
             lineas=L["tit_lineas"], rect=L["rect_t"]),
        ] + ([dict(plano="bajada", t0=0.55, t1=DUR, estilo="caja", px=L["baja_px"],
                   lineas=["DEL CAMPO A SU COCINA"], rect=L["rect_b"])] if L["rect_b"] else []) + [
        ] + ([dict(plano="pie", t0=1.55, t1=DUR, estilo="pie", px=L["pie_px"],
                   lineas=["PEDIDOS: WHATSAPP 6065 1612"], rect=L["rect_p"], pie=True)]
             if L["rect_p"] else []) + [
    ]), open(f"{BUILD}/d17{'' if fmt == '9x16' else '_' + fmt}_rotulos.json", "w"),
        ensure_ascii=False, indent=1)
    if os.path.exists(mudo):
        os.remove(mudo)
    print(f"  ✓ {os.path.basename(fin)}: {M._duracion(fin):.2f} s · "
          f"{os.path.getsize(fin)/1e6:.2f} MB · titular {L['tit']} px")
    return fin


def sello_todos() -> list[str]:
    """El cierre de marca en los cinco formatos: el mismo sello, compuesto para cada uno."""
    DUR = 8.0
    mus = f"{BUILD}/musica.wav"
    if not os.path.exists(mus) or M._duracion(mus) < DUR + 1:
        MU.generar(DUR + 3, mus)
    crudo = f"{BUILD}/d17_crudo.wav"
    subprocess.run([M.ffmpeg(), "-y", "-loglevel", "error", "-i", mus, "-t", f"{DUR:.2f}",
                    "-af", "afade=t=out:st=%.2f:d=%.2f" % (DUR - 0.9, 0.9),
                    "-ar", "48000", "-ac", "2", crudo], check=True)
    pista = f"{BUILD}/d17_final.wav"
    M.normalizar(crudo, pista, DUR)
    hechos = [sello(f, pista) for f in ("1x1", "9x16", "16x9", "4x5", "2x3")]
    if os.path.exists(crudo):
        os.remove(crudo)
    return hechos


# ─────────────────────────────────────────────────────────── placas fijas
def _foto(nombre: str, W: int, H: int) -> Image.Image:
    """Placa 16:9 → 4:5 a sangre, con foco suave al subir de tamaño."""
    im = Image.open(f"{PLATES}/{nombre}.jpg").convert("RGB")
    objetivo = W / H
    aw, ah = im.size
    if aw / ah > objetivo:
        nw = int(ah * objetivo)
        im = im.crop(((aw - nw) // 2, 0, (aw + nw) // 2, ah))
    else:
        nh = int(aw / objetivo)
        im = im.crop((0, (ah - nh) // 2, aw, (ah + nh) // 2))
    im = im.resize((W, H), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=95, threshold=3))


def _banda(im: Image.Image, y0: int) -> None:
    """Banda verde al pie: el 4:5 de feed se lee con el pulgar, no con los ojos."""
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, y0, im.width, im.height), fill=VERDE + (238,))
    d.rectangle((0, y0, im.width, y0 + 8), fill=MIEL + (255,))


def placa_precio(nombre_placa: str, linea1: str, linea2: str, precio: str, salida: str):
    W, H = 1080, 1350
    z = rotular.ZONA["4x5"]
    im = _foto(nombre_placa, W, H)
    # velo arriba para que el sello de marca se lea sobre cualquier foto
    d = ImageDraw.Draw(im, "RGBA")
    for k in range(220):
        d.line([(0, k), (W, k)], fill=(20, 40, 32, int(120 * (1 - k / 220))))
    _banda(im, 900)
    d = ImageDraw.Draw(im)
    txt(d, (z["left"], 96), "FRESAS DE COSTA RICA · POÁS", 32, CREMA, track=0.10)
    txt(d, (z["left"], 960), linea1, 40, MIEL, track=0.12)
    txt(d, (z["left"], 1012), linea2, 84, CREMA, track=0.01)
    txt(d, (z["left"], 1128), precio, 72, MIEL, track=0.01, alt=True)
    txt(d, (W // 2, 1244), "PRECIOS BASE + IVA · WHATSAPP 6065 1612", 27, CREMA,
        anchor="ma", track=0.06, alt=True)
    im.save(salida, quality=92, subsampling=1)
    return salida


def placa_tarifas(salida: str):
    """El mapa de tarifas: Poás sin costo y cuatro anillos hacia afuera hasta Liberia."""
    W, H = 1080, 1350
    z = rotular.ZONA["4x5"]
    im = Image.new("RGB", (W, H), CREMA)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 250), fill=VERDE)
    txt(d, (z["left"], 74), "ENTREGA", 34, MIEL, track=0.18)
    txt(d, (z["left"], 118), "TARIFA PLANA POR ZONA", 66, CREMA, track=0.01, alt=False)
    txt(d, (z["left"], 210), "EL MISMO PRECIO POR CAJA, VAYA DONDE VAYA", 27, MIEL, track=0.06)

    filas = [
        ("POÁS", "₡0", "SIN COSTO DE ENVÍO"),
        ("GRECIA · NARANJO · SAN RAMÓN · ALAJUELA", "₡2.500", "ZONA CERCANA"),
        ("HEREDIA · SAN JOSÉ · CARTAGO", "₡4.500", "VALLE CENTRAL"),
        ("BAGACES", "₡8.500", "GUANACASTE NORTE"),
        ("LIBERIA", "₡9.500", "GUANACASTE"),
    ]
    y = 300
    for k, (zona, precio, nota) in enumerate(filas):
        alto = 150
        if k % 2 == 0:
            d.rectangle((0, y, W, y + alto), fill=(255, 255, 255))
        d.rectangle((0, y, 12, y + alto), fill=MIEL if k else ROJO)
        # anillo de referencia: cuántos «saltos» hay desde Poás. El radio se queda corto
        # a propósito (paso 9): con paso 13 el anillo de Liberia se metía en el nombre.
        cxx, cyy = z["left"] + 34, y + alto // 2
        for a in range(k + 1):
            d.ellipse((cxx - (a + 1) * 9, cyy - (a + 1) * 9,
                       cxx + (a + 1) * 9, cyy + (a + 1) * 9),
                      outline=VERDE if a == k else (197, 186, 168), width=3)
        tx = z["left"] + 100
        lineas = _wrap(d, zona, fnt(25), 470)   # 470: el nombre no puede tocar la columna del precio
        ty = y + 34 - (12 if len(lineas) > 1 else 0)
        for ln in lineas:
            txt(d, (tx, ty), ln, 25, TINTA, track=0.03)
            ty += 32
        txt(d, (tx, ty + 6), nota, 21, (108, 100, 88), track=0.10)
        txt(d, (z["right"], y + 50), precio, 56, VERDE, anchor="ra", alt=True)
        y += alto + 4

    # nota al pie, dentro de la zona segura
    d.rectangle((0, 1130, W, H), fill=VERDE)
    txt(d, (z["left"], 1168), "MÍNIMO 5 KG EN POÁS · 10 KG EN EL RESTO", 28, CREMA, track=0.06)
    txt(d, (z["left"], 1212), "PRECIOS BASE · SE AGREGA EL IVA · FACTURA ELECTRÓNICA",
        26, MIEL, track=0.04)
    txt(d, (z["right"], 1268), "WHATSAPP 6065 1612", 34, CREMA, anchor="ra", track=0.04,
        alt=True)
    im.save(salida, quality=93, subsampling=1)
    return salida


def placa_whatsapp(salida: str):
    W, H = 1080, 1350
    z = rotular.ZONA["4x5"]
    im = Image.new("RGB", (W, H), VERDE)
    d = ImageDraw.Draw(im)
    # textura: líneas de cuaderno de pedidos, muy tenues
    for k in range(0, H, 46):
        d.line([(0, k), (W, k)], fill=(25, 64, 49), width=1)   # textura, no rayas
    d.rectangle((z["left"] - 28, 116, z["right"] + 28, 1150), outline=MIEL, width=3)
    txt(d, (W // 2, 210), "PEDÍ POR", 44, MIEL, anchor="ma", track=0.16)
    txt(d, (W // 2, 268), "WHATSAPP", 96, CREMA, anchor="ma", track=0.02)
    txt(d, (W // 2, 400), "6065 1612", 128, MIEL, anchor="ma", track=0.02, alt=True)
    d.line([(200, 580), (W - 200, 580)], fill=MIEL, width=3)
    for k, s in enumerate(["ATENCIÓN HUMANA, NO UN BOT",
                           "SIN CHECKOUT NI CUENTA",
                           "FACTURA ELECTRÓNICA",
                           "TARIFA PLANA POR ZONA"]):
        txt(d, (W // 2, 640 + k * 66), s, 34, CREMA, anchor="ma", track=0.06)
    d.rectangle((170, 940, W - 170, 1110), fill=CREMA)
    txt(d, (W // 2, 976), "PRECIOS BASE + IVA", 44, VERDE, anchor="ma", track=0.06)
    txt(d, (W // 2, 1036), "POÁS · GRECIA · ALAJUELA · HEREDIA · LIBERIA", 24, TINTA,
        anchor="ma", track=0.04)
    txt(d, (W // 2, 1196), "FRESAS DE COSTA RICA", 30, MIEL, anchor="ma", track=0.20)
    im.save(salida, quality=93, subsampling=1)
    return salida


def carrusel() -> list[str]:
    os.makedirs(CARP, exist_ok=True)
    hechas = [
        placa_precio("03_macro_fresas", "FRESA CONGELADA", "PACK 5 KG", "₡14.500 BASE",
                     f"{CARP}/d18_placa2_macro.jpg"),
        placa_precio("05_pulpa", "PULPA NATURAL", "1 KILO", "₡13.000 BASE",
                     f"{CARP}/d18_placa3_pulpa.jpg"),
        placa_precio("06_mermelada", "MERMELADA CON TROZOS", "2 KILOS", "₡7.800 BASE",
                     f"{CARP}/d18_placa4_mermelada.jpg"),
        placa_tarifas(f"{CARP}/d18_placa5_tarifas.jpg"),
        placa_whatsapp(f"{CARP}/d18_placa6_whatsapp.jpg"),
    ]
    for h in hechas:
        print(f"  ✓ {os.path.basename(h)} · {os.path.getsize(h)/1e3:.0f} KB")
    return hechas


# ─────────────────────────────────────────────────────────── tarjeta de precios (d14)
def _musica(dur: float) -> str:
    """Marimba del taller para `dur` segundos, normalizada a −14 LUFS (dos pasadas)."""
    mus = f"{BUILD}/musica.wav"
    if not os.path.exists(mus) or M._duracion(mus) < dur + 1:
        MU.generar(dur + 3, mus)
    crudo = f"{BUILD}/_mus_crudo.wav"
    subprocess.run([M.ffmpeg(), "-y", "-loglevel", "error", "-i", mus, "-t", f"{dur:.2f}",
                    "-af", "afade=t=out:st=%.2f:d=%.2f" % (dur - 1.0, 1.0),
                    "-ar", "48000", "-ac", "2", crudo], check=True)
    pista = f"{BUILD}/_mus_final.wav"
    M.normalizar(crudo, pista, dur)
    os.remove(crudo)
    return pista


def _zoom_rect(rect, W, H, esc):
    """Rect declarado al auditor tras el zoom: se expande sobre el centro del cuadro."""
    cx, cy = W / 2, H / 2
    x0, y0, x1, y1 = rect
    return [int(cx + (x0 - cx) * esc) - 4, int(cy + (y0 - cy) * esc) - 4,
            int(cx + (x1 - cx) * esc) + 4, int(cy + (y1 - cy) * esc) + 4]


def tarjeta_precios(dur: float = 10.0, pista: str | None = None) -> str:
    """d14 · Stories 10 s «precios de hoy».

    La tarjeta de cierre del taller (`montar.tarjeta`) es una pieza de archivo que sangra
    hasta el borde: su tipo arranca en x=72 y no respeta la zona segura del 9:16. Para
    Stories —donde el pulgar tapa y la interfaz come— se maqueta aquí, con todo el tipo
    dentro de la zona y un push-in lentísimo para que no parezca una foto fija.
    """
    W, H = 1080, 1920
    Z = rotular.ZONA["9x16"]
    x0, x1 = Z["left"] + 20, Z["right"] - 120          # 140 … 760
    filas = [("FRESA CONGELADA · PACK 5 KG", "₡14.500"),
             ("PULPA NATURAL · BOLSA 1 KG", "₡13.000"),
             ("MERMELADA · CUBETA 2 KG", "₡7.800")]

    im = _fondo(W, H)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 250), fill=VERDE)
    boxes = []
    # ornamentos: van FUERA de la zona segura a propósito — no son texto, son marca
    mk = _marca(150, MIEL, 230)
    im.paste(mk, (W // 2 - 75, 42), mk)
    agua = _marca(560, (36, 82, 63), 255)
    im.paste(agua, (W // 2 - 280, 1300), agua)
    d = ImageDraw.Draw(im)
    txt(d, (x0, 322), "PRECIOS HOY", 96, TINTA, track=0.01)
    boxes.append(dict(plano="titular", estilo="caja", px=96, lineas=["PRECIOS HOY"],
                      rect=[x0, 322, x0 + 640, 322 + 118]))
    txt(d, (x0, 452), "BASE + IVA · TARIFA PLANA POR ZONA", 30, (108, 100, 88), track=0.06)
    boxes.append(dict(plano="bajada", estilo="pie", px=30, pie=True,
                      lineas=["BASE + IVA · TARIFA PLANA POR ZONA"],
                      rect=[x0, 446, x1 + 40, 496]))
    d.line([(x0, 512), (x1, 512)], fill=VERDE, width=4)
    y = 540
    for k, (nombre, precio) in enumerate(filas):
        if k:
            d.line([(x0, y - 18), (x1 - 40, y - 18)], fill=(222, 214, 202), width=2)
        txt(d, (x0, y), nombre, 32, (108, 100, 88), track=0.04)
        boxes.append(dict(plano=f"nombre{k + 1}", estilo="pie", px=32, pie=True,
                          lineas=[nombre], rect=[x0, y - 4, x0 + 540, y + 40]))
        txt(d, (x0, y + 44), precio, 88, ROJO, track=0.01, alt=True)
        boxes.append(dict(plano=f"precio{k + 1}", estilo="caja", px=88, lineas=[precio],
                          rect=[x0, y + 40, x0 + 400, y + 152]))
        y += 158
    # el bloque de contacto se apila DE ARRIBA hacia abajo: con el push-in del 3,5 % todo
    # lo que se declare tiene que quedar por encima de y=1248 (pie de la zona del 9:16)
    d.rectangle((0, 1020, W, H), fill=VERDE)
    txt(d, (x0, 1042), "PEDÍ POR WHATSAPP · SIN CHECKOUT", 34, MIEL, track=0.05)
    boxes.append(dict(plano="pie_contacto", estilo="pie", px=34, pie=True,
                      lineas=["PEDÍ POR WHATSAPP · SIN CHECKOUT"],
                      rect=[x0, 1036, x0 + 600, 1086]))
    txt(d, (x0, 1092), "6065 1612", 92, CREMA, track=0.02, alt=True)
    boxes.append(dict(plano="telefono", estilo="caja", px=92, lineas=["6065 1612"],
                      rect=[x0, 1086, x0 + 560, 1086 + 112]))

    ff = M.ffmpeg()
    mudo = f"{BUILD}/d14_mudo.mp4"
    proc = subprocess.Popen([ff, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                             "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                             "-threads", "2", "-pix_fmt", "yuv420p", mudo],
                            stdin=subprocess.PIPE)
    n, ESC = int(dur * FPS), 1.035
    for i in range(n):
        esc = 1 + (ESC - 1) * (i / max(1, n - 1))
        g = im.resize((int(W * esc), int(H * esc)), Image.BICUBIC)
        ox, oy = (g.width - W) // 2, (g.height - H) // 2
        proc.stdin.write(g.crop((ox, oy, ox + W, oy + H)).tobytes())
    proc.stdin.close()
    proc.wait()

    if pista is None:
        pista = _musica(dur)
    fin = f"{SAL}/FRESAS_d14_10s_9x16.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", mudo, "-i", pista,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", fin], check=True)
    for b in boxes:
        b["rect"] = _zoom_rect(b["rect"], W, H, ESC)
        b["t0"], b["t1"] = 0.0, dur
    json.dump(dict(formato="9x16", zona=Z, cajas=boxes),
              open(f"{BUILD}/d14_rotulos.json", "w"), ensure_ascii=False, indent=1)
    os.remove(mudo)
    print(f"  ✓ {os.path.basename(fin)}: {M._duracion(fin):.2f} s · "
          f"{os.path.getsize(fin)/1e6:.2f} MB · push-in 3,5 %")
    return fin


if __name__ == "__main__":
    args = sys.argv[1:]
    todo = not args or "--todo" in args
    if todo or "--sello" in args:
        sello_todos()
    if todo or "--carrusel" in args:
        carrusel()
    if todo or "--precios" in args:
        tarjeta_precios()
