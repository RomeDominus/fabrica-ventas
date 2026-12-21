#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests de las puertas: cada regla tiene que FALLAR cuando debe.

Una puerta que nunca ha fallado no es una puerta (lección 18). Este archivo construye un
cliente sintético —otra paleta, otros formatos, sin Drive— compila el sitio y después
**rompe una cosa por vez** para comprobar que la puerta correspondiente lo ve.

Corre sin dependencias:

    python3 motor/tests/test_puertas.py          # todas
    pytest motor/tests/test_puertas.py -q        # lo mismo, con pytest

El cliente sintético también es la prueba de que el motor no memorizó fresas: si este
archivo pasa, un cliente de otro rubro se compila sin tocar `motor/`.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
MOTOR = os.path.dirname(AQUI)
sys.path.insert(0, MOTOR)

import aprende  # noqa: E402
import galeria   # noqa: E402

BASE = tempfile.mkdtemp(prefix="motor_test_")
OK, AVISO, FALLA = aprende.OK, aprende.AVISO, aprende.FALLA


# ───────────────────────────────────────────── el cliente sintético (no es fresas)
MARCA = {
    "marca": {"nombre": "Taller \"La Grieta\" & Cía",          # comillas y & a propósito
              "claim": "muebles de madera de arrastre",
              "sector": "Mueblería", "dominio": "lagrieta.cr",
              "descripcion": "Seis piezas de mobiliario hechas con madera recuperada en Guanacaste.",
              "keywords": "muebles, madera recuperada, guanacaste",
              "locale": "es-CR", "locale_og": "es_CR", "autor": "La Grieta"},
    "colores": {"verde": "#1B2A3A", "fondo": "#0A0E13", "crema": "#F2EFE9", "acento": "#C9A227",
                "alerta": "#A33", "hueso": "#DDD6C8", "gris": "#8C9199", "linea": "rgba(201,162,39,.22)"},
    "lugar": {"corto": "Nicoya · Guanacaste", "largo": "Nicoya de Guanacaste"},
    "contacto": {"whatsapp_url": "https://wa.me/50688887777",
                 "whatsapp_texto": "Pedidos · WhatsApp 8888 7777", "carpeta": ""},
    "textos": {k: v for k, v in {
        "kicker": "CATÁLOGO 2026", "h1": "Madera que ya tenía", "h1em": "una segunda vida",
        "hero_p": "Seis piezas armadas con madera de arrastre del Pacífico.",
        "pie_txt": "medidas reales por pieza", "manif_h2": "Se mide.<br><em>Se corta una vez.</em>",
        "manif_p1": "Nada se compra nuevo: la madera llega del río.",
        "gal_kicker": "LA GALERÍA", "gal_tit": "Las seis piezas",
        "gal_nota": "piezas · medidas y precio a la vista",
        "vacio": "No hay piezas con ese filtro.", "aviso": "Fotograma real de cada pieza.",
        "legal": "Precios en colones, más IVA.", "btn_desc": "Descargar la ficha",
        "btn_ficha": "Ver en Drive", "btn_pieza": "Ver esta pieza"}.items()},
    "hashtags": ["#madera", "#guanacaste"],
}


def piezas_sinteticas(n: int = 6) -> list:
    p = os.path.join(BASE, "posters")
    os.makedirs(p, exist_ok=True)
    from PIL import Image, ImageDraw
    items = []
    for i in range(n):
        img = Image.new("RGB", (1080, 1920), (18 + i * 8, 26, 34))
        d = ImageDraw.Draw(img)
        d.rectangle([80, 600, 1000, 1400], fill=(200 - i * 9, 162, 39))
        d.ellipse([220, 820, 860, 1300], fill=(240, 232, 214))
        f = os.path.join(p, f"p{i}.jpg")
        img.save(f, quality=88)
        items.append({
            "id": f"GRIETA_m0{i + 1}_12s_{['9x16', '16x9', '4x5'][i % 3]}",
            "titulo": ["La mesa del río", "El banco corto", "La repisa alta",
                       "El taburete", "La cama baja", "El escritorio"][i % 6] + f" · {i + 1}",
            "desc": "Una pieza de madera de arrastre, medida y armada a mano en Nicoya de Guanacaste.",
            "coleccion": ["Mesas", "Asientos", "Repisas"][i % 3],
            "formato": ["9:16", "16:9", "4:5"][i % 3],
            "segundos": 12.0 + i,
            "tags": ["madera", "nicoya", f"pieza{i + 1}"],
            "poster": os.path.join(p, f"p{i}.jpg"),
            "stream": f"https://drive.usercontent.google.com/download?id=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA&export=download",
            "descarga": "https://drive.google.com/file/d/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/view",
            "ficha": "https://drive.google.com/file/d/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/view",
            "destacada": i < 4,
        })
    return items


PROYECTOS = [
    {"slug": "mesas", "nombre": "Mesas del río", "lugar": "Nicoya", "anio": 2026,
     "resumen": "Mesas armadas con madera que bajó el río, medidas y cortadas una sola vez.",
     "contacto": {"whatsapp_url": "https://wa.me/50688887777", "whatsapp_texto": "Pedidos · 8888 7777"}},
    {"slug": "oficina", "nombre": "Oficina de altura", "lugar": "Liberia", "anio": 2026,
     "resumen": "Escritorios y repisas para un segundo piso con ventanal al Pacífico.",
     "contacto": {"whatsapp_url": "https://wa.me/50688887777", "whatsapp_texto": "Pedidos · 8888 7777"}},
]
PIEZAS = piezas_sinteticas()
for i, x in enumerate(PIEZAS):
    x["proyecto"] = "mesas" if i % 2 == 0 else "oficina"

CFG = galeria.fundir(galeria.DEFECTOS, MARCA)
CFG["__hash__"] = "aaaaaa-bbbbbb"
CFG["__proyectos__"] = PROYECTOS
SITIO = os.path.join(BASE, "sitio")
galeria.generar(CFG, [dict(x) for x in PIEZAS], SITIO, "inline", PROYECTOS)

HTML = open(os.path.join(SITIO, "index.html"), encoding="utf-8").read()
JSON_PIEZAS = os.path.join(BASE, "piezas.json")
json.dump({"piezas": PIEZAS}, open(JSON_PIEZAS, "w"), ensure_ascii=False, indent=1)
CTX = {"sitio": SITIO, "datos": BASE, "json": JSON_PIEZAS}


def estado(fn, html=None, piezas=None, ctx=None):
    try:
        e, _ = fn(html if html is not None else HTML, piezas if piezas is not None else PIEZAS, ctx or CTX)
        return e
    except Exception as exc:                  # una regla que explota tampoco aprueba
        return f"EXCEPCIÓN {exc}"


def copia_sitio(nombre: str) -> str:
    d = os.path.join(BASE, nombre)
    if os.path.isdir(d):
        shutil.rmtree(d)
    shutil.copytree(SITIO, d)
    return d


fallos = []


def puerta(clave: str, mutacion: str, esperado=FALLA, html=None, piezas=None, ctx=None):
    """Una fila por regla: o la regla ve la rotura, o el test se cae."""
    fn = dict((c[0], c[2]) for c in aprende.CHECKS)[clave]
    try:
        e = estado(fn, html, piezas, ctx)
    except Exception as exc:                    # una regla que explota tampoco aprueba
        e = f"EXCEPCIÓN {exc}"
    if e != esperado:
        fallos.append(f"{clave}: con «{mutacion}» se esperaba {esperado} y dio {e}")
        print(f"  ✗ {clave:<12} esperaba {esperado}, dio {e}  ({mutacion})")
    else:
        print(f"  ✓ {clave:<12} {esperado}  ({mutacion})")


print("\n  · sitio de prueba:", SITIO)
print(f"  · {len(PIEZAS)} piezas · {len(os.listdir(os.path.join(SITIO, 'pieza')))} páginas de pieza\n")

# ── el sitio sano pasa entero ──
print("  SANO")
malas = [(c[0], estado(c[2])) for c in aprende.CHECKS if estado(c[2]) == FALLA]
if malas:
    fallos.append(f"el sitio sano no pasa: {malas}")
    print("  ✗ el sitio sano tiene fallas:", malas)
else:
    print(f"  ✓ las {len(aprende.CHECKS)} puertas en verde sobre el sitio sano")

# ── una rotura por puerta ──
print("\n  ROTURAS")

puerta("tokens", "token sin reemplazar", html=HTML.replace("</body>", "{{MARCA}}</body>"))
puerta("indice", "sin window.__PIEZAS__",
       html=__import__("re").sub(r"<script>window\.__PIEZAS__=.*?</script>", "", HTML, flags=__import__("re").S))
puerta("video", "pieza sin stream", piezas=[dict(p, stream="") if i == 0 else p for i, p in enumerate(PIEZAS)])
puerta("descarga", "pieza sin descarga",
       piezas=[dict(p, descarga="", stream="") if i == 0 else p for i, p in enumerate(PIEZAS)])
puerta("historia", "desc de 5 caracteres",
       piezas=[dict(p, desc="corta") if i == 0 else p for i, p in enumerate(PIEZAS)])
puerta("tags", "una sola etiqueta", esperado=AVISO,
       piezas=[dict(p, tags=["madera"]) if i == 0 else p for i, p in enumerate(PIEZAS)])
puerta("titulos", "misma pieza repetida",
       piezas=PIEZAS + [dict(PIEZAS[0], id="OTRA_copia")])
puerta("posters", "póster inexistente",
       piezas=[dict(p, poster="/tmp/no_existe_esta_foto.jpg") if i == 0 else p for i, p in enumerate(PIEZAS)])
puerta("peso", "3 MB de relleno", esperado=AVISO,
       html=HTML + "<!--" + "x" * 3_000_000 + "-->")
# la miniatura puede venir en JPEG o en AVIF: el test no debe casarse con el formato
_desde = [i for i in (HTML.find("data:image/jpeg;base64,"), HTML.find("data:image/avif;base64,")) if i >= 0]
IMG_DUP = HTML[min(_desde):min(_desde) + 900] if _desde else ""
assert IMG_DUP, "no hay ninguna imagen incrustada que duplicar"
puerta("base64", "misma imagen 5 veces", esperado=AVISO,
       html=HTML.replace("</body>", "".join(f'<img src="{IMG_DUP}">' for _ in range(5)) + "</body>"))
puerta("seo", "sin canonical", html=HTML.replace('rel="canonical"', 'rel="x"'))
puerta("sitemap", "URL con almohadilla",
       ctx={"sitio": BASE, "datos": BASE, "json": os.path.join(BASE, "piezas.json")},
       html=HTML)
_ = open(os.path.join(BASE, "sitemap.xml"), "w").write(
    '<urlset><url><loc>https://lagrieta.cr/#v-X</loc></url></urlset>')
s_guardado = open(os.path.join(SITIO, "sitemap.xml"), encoding="utf-8").read()
shutil.copy(os.path.join(BASE, "sitemap.xml"), os.path.join(SITIO, "sitemap.xml"))
puerta("sitemap", "sitemap con #v-")
open(os.path.join(SITIO, "sitemap.xml"), "w", encoding="utf-8").write(s_guardado)
puerta("movil", "sin viewport-fit", html=HTML.replace("viewport-fit=cover", ""))
puerta("accesible", "sin prefers-reduced-motion",
       html=HTML.replace("prefers-reduced-motion", "x"), esperado=AVISO)
puerta("secretos", "una clave sk-", html=HTML.replace("</body>", "sk-abcdefghijklmnopqrstuvwx</body>"))
puerta("plantilla", "texto de plantilla", html=HTML.replace("</body>", "NOMBRE DE LA MARCA</body>"))
puerta("inyeccion", "onerror inyectado", html=HTML.replace("</body>", '<img src=x onerror=alert(1)></body>'))
puerta("inyeccion", "cuarto <script>", html=HTML.replace("</body>", "<script>x()</script></body>"))
puerta("textos", "informe con textos por defecto", ctx=dict(
    CTX, sitio=(lambda d: (json.dump({"textos_por_defecto": ["textos.h1"]},
                                     open(os.path.join(d, "_informe.json"), "w")), d)[1])(copia_sitio("t_textos"))))
_sin_pagina = copia_sitio("t_paginas")
shutil.rmtree(os.path.join(_sin_pagina, "pieza", os.listdir(os.path.join(_sin_pagina, "pieza"))[0]))
puerta("paginas", "una página de pieza borrada", ctx=dict(CTX, sitio=_sin_pagina))
_sin_proy = copia_sitio("t_proy")
shutil.rmtree(os.path.join(_sin_proy, "proyecto", os.listdir(os.path.join(_sin_proy, "proyecto"))[0]))
puerta("proyectos", "un proyecto borrado", ctx=dict(CTX, sitio=_sin_proy))
puerta("proyectos", "pieza sin proyecto",
       piezas=[dict(p, proyecto="") if i == 0 else p for i, p in enumerate(PIEZAS)])
puerta("schema", "JSON-LD roto", html=HTML.replace('"@graph"', '"@graph",,'))
puerta("version", "sin meta generator", html=HTML.replace('<meta name="generator"', '<meta name="x"'))

# ── puertas 25 a 27: vídeo que degrada, variante móvil publicada y memoria sincronizada ──
import re as _re

# 26 · declarar la variante en el JSON y no publicarla en la ficha (el agujero que tenía la 24)
puerta("calidades", "variante móvil declarada que el sitio no publica",
       piezas=[dict(PIEZAS[0], stream_movil="https://ejemplo.test/GRIETA_movil_540p.mp4")]
       + [p for p in PIEZAS[1:]])

# 25 · la ficha sin el rescate del vídeo: Chromium bloquea Drive y no hay a dónde caer
_sin_rescate = copia_sitio("t_rescate")
_f0 = os.path.join(_sin_rescate, "pieza",
                   sorted(os.listdir(os.path.join(_sin_rescate, "pieza")))[0], "index.html")
_t = open(_f0, encoding="utf-8").read()
_t2 = _re.sub(r"<script>window\.__RESCATE__.*?</script>", "", _t, flags=_re.S)
_t2 = _re.sub(r"<script>\(function\(\)\{\s*var v=document\.querySelector\('video\[data-video\]'\).*?</script>",
              "", _t2, flags=_re.S)
assert len(_t2) < len(_t) - 500, "no se pudo quitar el rescate de la ficha de prueba"
open(_f0, "w", encoding="utf-8").write(_t2)
puerta("reproduce", "ficha sin el rescate del vídeo", ctx=dict(CTX, sitio=_sin_rescate))

# 27 · reglas.json al que le falta una puerta
_reglas_malas = os.path.join(BASE, "reglas_malas.json")
json.dump({"checks": {k: v for k, v in json.load(open(aprende.REGLAS, encoding="utf-8"))["checks"].items()
                      if k != "memoria"}}, open(_reglas_malas, "w"), ensure_ascii=False)
puerta("memoria", "reglas.json sin la puerta memoria", ctx=dict(CTX, reglas=_reglas_malas))

# ── el borde de entrada: el esquema rechaza lo que la salida no puede adivinar ──
print("\n  ESQUEMA (--estricto)")
casos = [
    ("formato inventado", [dict(PIEZAS[0], formato="21:9")]),
    ("desc de 3 letras", [dict(PIEZAS[0], desc="abc")]),
    ("segundos en cero", [dict(PIEZAS[0], segundos=0)]),
    ("stream que no es https", [dict(PIEZAS[0], stream="javascript:alert(1)")]),
    ("proyecto inexistente", [dict(PIEZAS[0], proyecto="fantasma")]),
    ("id repetido", [PIEZAS[0], dict(PIEZAS[0])]),
    ("póster que no existe", [dict(PIEZAS[0], poster="/tmp/na.jpg")]),
]
for nombre, lista in casos:
    errs, _ = galeria.validar(CFG, lista)
    if errs:
        print(f"  ✓ {nombre:<26} rechazado · {errs[0][:64]}")
    else:
        fallos.append(f"el esquema no rechaza: {nombre}")
        print(f"  ✗ {nombre:<26} PASÓ el esquema")

errs, _ = galeria.validar(CFG, PIEZAS)
if errs:
    fallos.append(f"el cliente sano no pasa el esquema: {errs[:2]}")
    print("  ✗ el cliente sano no pasa el esquema:", errs[:2])
else:
    print("  ✓ el cliente sano pasa el esquema")

# ── el escape: un dato con marcado no puede volverse HTML ──
print("\n  ESCAPE")
sucio = [dict(PIEZAS[0], titulo='Fresa "premium" <img src=x onerror=alert(1)>', id="MALO_1")]
salida = os.path.join(BASE, "sitio_malo")
galeria.generar(CFG, sucio, salida, "inline")
malo = open(os.path.join(salida, "index.html"), encoding="utf-8").read()
# lo que no puede quedar es una ETIQUETA ejecutable: el texto escapado sí puede contener
# la cadena «onerror=alert(1)» — es texto, no marcado
if aprende.on_atributos(malo) or "<img src=x" in malo:
    fallos.append("el título con onerror no se escapó")
    print("  ✗ el título se coló como HTML")
else:
    e, detalle = aprende.r_inyeccion(malo, sucio, {"sitio": salida, "datos": BASE,
                                                   "json": os.path.join(BASE, "piezas.json")})
    print(f"  ✓ el título sale como texto escapado y la puerta dice {e}")
    if e != OK:
        fallos.append(f"la puerta de inyección se queja de un sitio escapado: {detalle}")

# ── informe ──
print()
if fallos:
    print(f"  ✗ {len(fallos)} fallos:")
    for f in fallos:
        print("    -", f)
    sys.exit(1)
print(f"  ✓ todo en orden · {len(aprende.CHECKS)} puertas probadas · sitio en {SITIO}")
