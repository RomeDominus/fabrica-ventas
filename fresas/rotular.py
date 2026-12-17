#!/usr/bin/env python3
"""
ROTULAR — quema los rótulos con PIL, fotograma a fotograma, por tubería.

`drawtext` de ffmpeg fallaba en la pieza vertical: siete cajas de texto en 1080×1920 se comen
la RAM de la máquina (1,9 GB) y el proceso muere con SIGKILL. Además dibuja con su propio
motor: no se puede medir el ancho real del texto ni hacer una caja redondeada.

Aquí se lee el vídeo como píxeles crudos, se dibuja con PIL (misma tipografía y mismas
medidas que la tarjeta final) y se escribe al codificador por tubería. Una sola pasada, un
fotograma en memoria.
"""
from __future__ import annotations

import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CREMA = (255, 250, 243)
ROJO = (189, 45, 66)
MARCA = "FRESAS DE COSTA RICA"
FPS = 24

# ZONAS SEGURAS MEDIDAS (2026), no estimadas:
# · Reels/Stories: 14 % arriba, 35 % abajo, 6 % por lado (Meta Ads Guide) → 269 / 672 / 65 px.
# · TikTok: 240 arriba, 660 abajo y, debajo de y=840, una columna de iconos a la derecha
#   (x 780-960) donde están me gusta / comentar / guardar.
# · YouTube Shorts: 288 arriba, 672 abajo, 48 izq, 192 der (plantilla universal de Google).
# Se usa la unión conservadora: si sirve para las tres, sirve para todas.
TAM = {"9x16": (1080, 1920), "16x9": (1280, 720), "1x1": (1080, 1080),
       "4x5": (1080, 1350), "2x3": (1080, 1620)}
ZONA = {
    "9x16": dict(top=290, bottom=1920 - 672, left=120, right=1080 - 200, iconos_y=840),
    "16x9": dict(top=28, bottom=720 - 56, left=48, right=1280 - 48, iconos_y=10**9),
    # feed: sin barra de botones; margen de 8 % y el rótulo apoyado al tercio inferior
    "1x1": dict(top=64, bottom=1080 - 96, left=80, right=1080 - 80, iconos_y=10**9),
    "4x5": dict(top=72, bottom=1350 - 112, left=80, right=1080 - 80, iconos_y=10**9),
    # Pinterest: la ficha ocupa el tercio inferior y el texto se apoya arriba del todo
    "2x3": dict(top=64, bottom=1620 - 150, left=78, right=1080 - 78, iconos_y=10**9),
}


def _ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def partir(texto: str, ancho: int) -> list[str]:
    """Parte por segmentos «·», no por caracteres. Un «\n» es un corte a mano."""
    if "\n" in texto:
        return [x.strip() for x in texto.split("\n") if x.strip()]
    segs = [x.strip() for x in texto.split("·")]
    lineas, act = [], ""
    for seg in segs:
        cand = f"{act} · {seg}" if act else seg
        if act and len(cand) > ancho:
            lineas.append(act)
            act = seg
        else:
            act = cand
    if act:
        lineas.append(act)
    return lineas


def _envolver(dib, texto, f, maxw):
    """Envuelve por palabras lo que no cabe ni al tamaño mínimo (un segmento largo)."""
    palabras = texto.split()
    lineas, act = [], ""
    for w in palabras:
        cand = f"{act} {w}".strip()
        if act and dib.textbbox((0, 0), cand, font=f)[2] > maxw:
            lineas.append(act)
            act = w
        else:
            act = cand
    if act:
        lineas.append(act)
    return lineas


def _equilibrar(dib, lineas, f, maxw):
    """Reparte el mismo texto en las mismas líneas pero con anchos parecidos.

    Sin esto los subtítulos dejaban una palabra huérfana en la última línea («hay neblina.»,
    «todos.»): el ojo lee un subtítulo como un bloque, y un bloque con una línea coja parece
    un error. Se busca el ancho más angosto que conserve el número de líneas.
    """
    if len(lineas) < 2:
        return lineas
    palabras = " ".join(lineas).split()
    lo, hi, mejor = maxw * 0.35, float(maxw), lineas
    for _ in range(22):
        medio = (lo + hi) / 2
        cand = _envolver(dib, " ".join(palabras), f, medio)
        if len(cand) <= len(lineas) and all(
                dib.textbbox((0, 0), c, font=f)[2] <= maxw for c in cand):
            mejor, hi = cand, medio
        else:
            lo = medio
    return mejor


def _maquetar(dib, texto, W, H, formato, estilo="caja", pie=None):
    """Maqueta la caja de rótulo DENTRO de la zona segura del formato.

    La primera versión ponía el rótulo al 70 % del alto (y≈1344 en 1080×1920). Medía bien,
    pero ahí abajo va la interfaz de la app: Meta deja 672 px libres en el pie y TikTok
    pone los botones desde y=840. Un rótulo en y=1344 se lo come el pie del post. Ahora la
    caja se apoya justo encima de la columna de iconos, y se centra en la franja libre
    (centro 500 px, no 540: la zona no está centrada en el cuadro).
    """
    # «vertical» = los formatos de historia y de tablero: mandan el suelo de legibilidad
    # alto y la colocación sobre la columna de iconos. 2:3 es tan alto como 9:16 y se trata
    # igual; 4:5 y 1:1 son de feed y tienen su propia regla de margen.
    vertical = formato in ("9x16", "2x3")
    z = ZONA[formato]
    ancho_fmt = TAM[formato][0]
    y_inf = min(z["bottom"], z["iconos_y"]) - (14 if vertical else 0)
    cx = (z["left"] + z["right"]) // 2

    # PIE DE CONTACTO (opcional): «PEDIDOS: WHATSAPP 6065 1612» va debajo del rótulo, dentro
    # de la MISMA zona segura. Un vídeo que no dice cómo se pide deja el trabajo a medias:
    # el CTA vivía solo en el pie del post, que muchos no abren. Se mide PRIMERO, porque su
    # altura es la que decide cuánto sitio le queda al rótulo grande.
    m_pie, alto_p, hueco = None, 0, 0
    if pie:
        px_p = max(30, int(H * 0.021))
        fp = ImageFont.truetype(FUENTE, px_p)
        lineas_p = [x.strip() for x in pie.split("\n") if x.strip()]
        maxw_p = z["right"] - z["left"]
        ancho_p = max(dib.textbbox((0, 0), l, font=fp)[2] for l in lineas_p)
        while px_p > 24 and ancho_p > maxw_p:      # se encoge solo si no entra
            px_p -= 2
            fp = ImageFont.truetype(FUENTE, px_p)
            ancho_p = max(dib.textbbox((0, 0), l, font=fp)[2] for l in lineas_p)
        alto_p = (dib.textbbox((0, 0), "Ág", font=fp)[3] * len(lineas_p)
                  + int(px_p * 0.30) * (len(lineas_p) - 1))
        hueco = int(px_p * 0.85)
        m_pie = dict(f=fp, px=px_p, lineas=lineas_p, ancho=ancho_p, alto=alto_p, cx=cx,
                     y0=y_inf - alto_p, y1=y_inf,
                     rect=(cx - ancho_p // 2, y_inf - alto_p,
                           cx + ancho_p // 2, y_inf))
    disponible = (y_inf - z["top"]) - (hueco + alto_p if pie else 0)

    if estilo == "sub":
        # subtítulo de historia: sin caja, más grande que un rótulo de dato y con sombra
        base = 56 if vertical else (52 if ancho_fmt >= 1000 else 44)
        # SUELO DE LEGIBILIDAD: 4,5 % del alto del cuadro (norma de ffmpeg-skill/`check.py`).
        # A 56 px en 1080x1920 el subtítulo quedaba en 2,9 % y se leía mal en el móvil.
        # OJO: el 4,5 % se mide sobre la TINTA (alto de «Ág»), que es ~0,95 del cuerpo de
        # fuente. Poniendo el cuerpo a 0,045·H la tinta salía a 4,3 % y el auditor lo
        # marcaba (pasó en el rótulo «pulpa» del 47). El cuerpo va a 0,052·H.
        base = max(base, int(H * 0.052))
        limite = 3
    else:
        base = 62 if vertical else (52 if ancho_fmt >= 1000 else 38)
        limite = 3 if vertical else 2        # más de tres líneas ya no es un rótulo, es un párrafo
    mejor = None
    for px in range(base, 29, -4):
        f = ImageFont.truetype(FUENTE, px)
        pad = int(px * 0.42)
        maxw = (z["right"] - z["left"]) - 2 * pad
        lineas = partir(texto, 20 if vertical else 30)
        # si un segmento solo no cabe, se envuelve por palabras antes de encoger más
        nuevas = []
        for ln in lineas:
            if dib.textbbox((0, 0), ln, font=f)[2] <= maxw:
                nuevas.append(ln)
            else:
                nuevas.extend(_envolver(dib, ln, f, maxw))
        lineas = nuevas
        anchos = [dib.textbbox((0, 0), ln, font=f)[2] for ln in lineas]
        if estilo == "sub":
            lineas = _equilibrar(dib, lineas, f, maxw)
            anchos = [dib.textbbox((0, 0), ln, font=f)[2] for ln in lineas]
        # y AHORA también tiene que caber en ALTO: con el pie de contacto, un rótulo de dos
        # líneas se salía por arriba (rect y0=270 < zona 290) y el auditor lo cazó.
        alto_cand = (dib.textbbox((0, 0), "Ág", font=f)[3] * len(lineas)
                     + int(px * 0.28) * (len(lineas) - 1)) + 2 * pad
        if max(anchos) <= maxw and alto_cand <= disponible:
            if mejor is None:
                mejor = (f, px, pad, lineas, anchos)
            if len(lineas) <= limite:
                mejor = (f, px, pad, lineas, anchos)
                break
    if mejor is None:      # ni el cuerpo mínimo entra: se usa el mínimo y se deja medir
        f = ImageFont.truetype(FUENTE, 30)
        pad = int(30 * 0.42)
        lineas = partir(texto, 20 if vertical else 30)
        mejor = (f, 30, pad, lineas,
                 [dib.textbbox((0, 0), ln, font=f)[2] for ln in lineas])
    f, px, pad, lineas, anchos = mejor
    hh = dib.textbbox((0, 0), "Ág", font=f)[3]
    alto = hh * len(lineas) + int(px * 0.28) * (len(lineas) - 1)
    ancho = max(anchos)
    alto_caja = alto + 2 * pad
    ancho_caja = ancho + 2 * pad
    alto_total = alto_caja + (hueco + alto_p if pie else 0)
    cy = int(y_inf - alto_total + alto_caja / 2)
    return dict(f=f, lineas=lineas, ancho=ancho, alto=alto, ancho_caja=ancho_caja,
                alto_caja=alto_caja, cx=cx, cy=cy, pad=pad, px=px, pie=m_pie,
                rect=(cx - ancho_caja // 2, cy - alto_caja // 2,
                      cx + ancho_caja // 2, cy + alto_caja // 2))


def _dibujar_caja(im, m):
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    x0 = m["cx"] - m["ancho_caja"] // 2
    y0 = m["cy"] - m["alto_caja"] // 2
    d.rounded_rectangle([x0, y0, x0 + m["ancho_caja"], y0 + m["alto_caja"]],
                        radius=int(m["px"] * 0.22), fill=ROJO + (219,))
    y = y0 + m["pad"]
    for ln in m["lineas"]:
        w = d.textbbox((0, 0), ln, font=m["f"])[2]
        d.text((m["cx"] - w // 2, y), ln, font=m["f"], fill=CREMA)
        y += int(m["px"] * 1.28)
    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


def _dibujar_sub(im, m):
    """Subtítulo: texto crema con sombra, sin caja.

    En una historia la caja roja de precio rompe la escena: aquí el texto acompaña a la
    imagen. Se dibuja tres veces desplazado en negro al 55 % y encima el crema.
    """
    from PIL import ImageFilter
    x0, y0, x1, y1 = m["rect"]
    pad = 26
    # VELO MEDIDO, no fijo: se mira la luminancia media de la franja y se calcula el negro
    # necesario para que el crema quede por encima de 3:1. Con 132 fijo, el macro de fresa
    # escarchada daba 1,96:1 y el gancho no se leía.
    gris = im.convert("L").crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))
    hist = gris.histogram()
    tot = max(1, sum(hist))
    media = sum(i * c for i, c in enumerate(hist)) / tot
    # objetivo: dejar la franja por debajo de ~78 de luminancia media
    alpha = 132
    if media > 78:
        alpha = int(min(215, 132 + (media - 78) * 1.35))
    velo = Image.new("L", im.size, 0)
    ImageDraw.Draw(velo).rounded_rectangle(
        [x0 - pad, y0 - pad, x1 + pad, y1 + pad], radius=18, fill=alpha)
    velo = velo.filter(ImageFilter.GaussianBlur(16))
    negro = Image.new("RGB", im.size, (0, 0, 0))
    im = Image.composite(negro, im, velo)

    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    y = m["cy"] - m["alto_caja"] // 2 + m["pad"]
    for ln in m["lineas"]:
        w = d.textbbox((0, 0), ln, font=m["f"])[2]
        x = m["cx"] - w // 2
        for dx, dy in ((-2, 2), (2, 2), (0, 3)):
            d.text((x + dx, y + dy), ln, font=m["f"], fill=(0, 0, 0, 150))
        d.text((x, y), ln, font=m["f"], fill=CREMA + (245,))
        y += int(m["px"] * 1.28)
    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


def _dibujar_pie(im, m):
    """El pie de contacto: mismo tratamiento que el subtítulo (velo medido + crema)."""
    from PIL import ImageFilter
    p = m["pie"]
    x0, y0, x1, y1 = p["rect"]
    pad = 20
    gris = im.convert("L").crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))
    hist = gris.histogram()
    tot = max(1, sum(hist))
    media = sum(i * c for i, c in enumerate(hist)) / tot
    alpha = 120 if media <= 78 else int(min(210, 120 + (media - 78) * 1.3))
    velo = Image.new("L", im.size, 0)
    ImageDraw.Draw(velo).rounded_rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad],
                                           radius=14, fill=alpha)
    im = Image.composite(Image.new("RGB", im.size, (0, 0, 0)), im,
                         velo.filter(ImageFilter.GaussianBlur(12)))
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    y = p["y0"]
    for ln in p["lineas"]:
        w = d.textbbox((0, 0), ln, font=p["f"])[2]
        x = p["cx"] - w // 2
        for dx, dy in ((-2, 2), (2, 2), (0, 3)):
            d.text((x + dx, y + dy), ln, font=p["f"], fill=(0, 0, 0, 150))
        d.text((x, y), ln, font=p["f"], fill=CREMA + (248,))
        y += int(p["px"] * 1.30)
    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


def _dibujar_marca(im, formato):
    """Marca de agua con placa propia.

    Sobre cielo o sobre una mesa clara, el texto crema no se lee: el borde negro no basta.
    Se le pone una placa oscura translúcida, que es lo que hace cualquier rótulo de TV.
    """
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    px = 30 if formato in ("9x16", "1x1", "4x5") else 26
    f = ImageFont.truetype(FUENTE, px)
    z = ZONA[formato]
    x, y = z["left"], z["top"]
    bb = d.textbbox((x, y), MARCA, font=f)
    p = int(px * 0.38)
    d.rounded_rectangle([bb[0] - p, bb[1] - p, bb[2] + p, bb[3] + p],
                        radius=int(px * 0.3), fill=(10, 14, 12, 120))
    d.text((x, y), MARCA, font=f, fill=CREMA + (240,))
    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


def quemar(entrada: str, salida: str, info: list[dict], formato: str,
           marca_fin: float | None = None,
           audio: str | None = None, geo_out: str | None = None) -> str:
    ff = _ffmpeg()
    W, H = TAM[formato]
    # GUARDA: si el clip de entrada no mide lo que pide el formato, PIL lee bytes de otro
    # tamaño y el vídeo sale como ruido a 33 Mb/s (pasó con el 2:3 cuando el recorte se
    # quedó en 16:9 y nadie avisó). Se comprueba antes de abrir la tubería.
    import re as _re
    _e = subprocess.run([ff, "-hide_banner", "-i", entrada],
                        capture_output=True, text=True).stderr
    _m = _re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", _e)
    if _m and (int(_m.group(1)), int(_m.group(2))) != (W, H):
        raise RuntimeError(f"la entrada mide {_m.group(1)}x{_m.group(2)} y el formato "
                           f"{formato} pide {W}x{H}: se cortó con el recorte equivocado")
    lee = subprocess.Popen([ff, "-v", "error", "-i", entrada, "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    # ojo: para la ENTRADA de píxeles crudos el desmultiplexor pide `-pixel_format`
    # (con `-pix_fmt` se ignora, se lee todo como yuv420p y el codificador muere)
    orden = [ff, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
             "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "-"]
    if audio:
        # sin `-shortest`: con entrada por tubería, ffmpeg deja de leer cuando el audio
        # termina y el que escribe se queda bloqueado para siempre (se vio a los 600 s).
        # El audio ya viene recortado a la duración exacta del montaje.
        orden += ["-i", audio, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac",
                  "-b:a", "192k"]
    orden += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
              "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", salida]
    escribe = subprocess.Popen(orden, stdin=subprocess.PIPE)

    maquetas = {}
    with Image.new("RGB", (W, H)) as lienzo:
        d = ImageDraw.Draw(lienzo)
        for i, ln in enumerate(info):
            # un bloque SIN rótulo es legítimo (plano de apertura a negro, respiro mudo):
            # se maqueta a None y no se dibuja nada; antes reventaba en max() con lista vacía
            maquetas[i] = (None if not (ln.get("rotulo") or "").strip()
                           else _maquetar(d, ln["rotulo"], W, H, formato,
                                          ln.get("estilo", "caja"), ln.get("pie")))

    if geo_out:
        # geometría de cada caja: el QA comprueba con esto que nadie quedó bajo la interfaz
        import json as _json
        z = ZONA[formato]
        _json.dump(dict(formato=formato, zona=z,
                        cajas=[dict(plano=ln["plano"], t0=ln["t0"], t1=ln["t1"],
                                    estilo=ln.get("estilo", "caja"),
                                    px=maquetas[i]["px"], lineas=maquetas[i]["lineas"],
                                    rect=maquetas[i]["rect"])
                               for i, ln in enumerate(info) if maquetas[i]]
                        + [dict(plano=ln["plano"], t0=ln["t0"], t1=ln["t1"], estilo="pie",
                                px=maquetas[i]["pie"]["px"],
                                lineas=maquetas[i]["pie"]["lineas"],
                                rect=maquetas[i]["pie"]["rect"], pie=True)
                           for i, ln in enumerate(info) if maquetas[i] and maquetas[i].get("pie")]),
                   open(geo_out, "w"), ensure_ascii=False, indent=1)
    n = 0
    tam = W * H * 3
    while True:
        buf = lee.stdout.read(tam)
        if len(buf) < tam:
            break
        t = n / FPS
        im = Image.frombytes("RGB", (W, H), buf)
        for i, ln in enumerate(info):
            ini, fin = ln["t0"] + 0.30, max(ln["t0"] + 0.35, ln["t1"] - 0.15)
            if maquetas[i] is None:
                continue
            if ini <= t < fin:
                im = (_dibujar_sub if ln.get("estilo") == "sub" else _dibujar_caja)(
                    im, maquetas[i])
                if maquetas[i].get("pie"):
                    im = _dibujar_pie(im, maquetas[i])
                break
        if marca_fin is None or t < marca_fin:
            im = _dibujar_marca(im, formato)
        escribe.stdin.write(im.tobytes())
        n += 1
    escribe.stdin.close()
    lee.wait()
    escribe.wait()
    if escribe.returncode != 0:
        raise RuntimeError(f"codificador falló ({escribe.returncode})")
    return salida


if __name__ == "__main__":
    print(quemar(sys.argv[1], sys.argv[2],
                 [dict(t0=0.5, t1=2.5, rotulo="PRUEBA · ₡14.500 BASE")], "9x16"))
