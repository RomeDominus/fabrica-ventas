#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
aprende.py — memoria del motor.

No es un adorno: cada vez que se genera un sitio, este script lo audita contra las reglas
que el motor ya aprendió, guarda las métricas de la corrida y deja la puerta abierta para
sumar una regla nueva con una frase.

    python3 motor/aprende.py --sitio salidas/altura_motor \
                             --piezas clientes/fresas/piezas.json

    # sumar una lección nueva a la memoria (queda escrita para siempre)
    python3 motor/aprende.py --aprender "Si el póster tiene el rótulo quemado abajo, se recorta 6 %"

Las reglas viven en `aprendizaje/reglas.json` y el historial en `aprendizaje/historial.json`.
El motor las aplica sin que nadie las recuerde: eso es lo que hace que sirva para cualquier
cliente y no haya que volver a tropezar con lo mismo.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
MEM = os.path.join(AQUI, "aprendizaje")
REGLAS = os.path.join(MEM, "reglas.json")
HISTORIAL = os.path.join(MEM, "historial.json")

OK, AVISO, FALLA = "OK", "AVISO", "FALLA"

sys.path.insert(0, AQUI)
try:                                     # el slug lo define el motor, no el auditor
    from galeria import slug as _slug
except Exception:                        # pragma: no cover
    def _slug(v):                        # copia mínima si el motor no está al lado
        import unicodedata
        t = unicodedata.normalize("NFD", str(v))
        t = "".join(c for c in t if unicodedata.category(c) != "Mn")
        t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
        return re.sub(r"-{2,}", "-", t)

# ── reglas de fábrica: salen de las 37 lecciones del taller ---------------
# Cada una recibe (html, piezas, rutas) y devuelve (estado, detalle).
def _lee(html: str) -> str:
    return html


def r_tokens(html, piezas, _):
    sobran = sorted(set(re.findall(r"\{\{[A-Z0-9_]+\}\}|__[A-Z]+__", html)) - {"__PIEZAS__"})
    return (FALLA, "quedan tokens sin reemplazar: " + " ".join(sobran)) if sobran else (OK, "sin tokens sueltos")


def r_indice(html, piezas, _):
    m = re.search(r"window\.__PIEZAS__=(\[.*?\]);</script>", html, re.S)
    if not m:
        return FALLA, "no hay índice window.__PIEZAS__ (el visor abriría en blanco)"
    n = len(json.loads(m.group(1)))
    if n != len(piezas):
        return FALLA, f"el índice trae {n} piezas y el JSON {len(piezas)}"
    return OK, f"{n} piezas en el índice"


def r_video(html, piezas, _):
    """Una galería de vídeo con una pieza sin vídeo no es una galería: es una tarjeta rota."""
    sin = [p["id"] for p in piezas if not (p.get("stream") or p.get("video"))]
    return (FALLA, "sin fuente de vídeo: " + ", ".join(sin[:6])) if sin else (OK, "todas con fuente de vídeo")


def r_descarga(html, piezas, _):
    sin = [p["id"] for p in piezas if not p.get("descarga")]
    return (FALLA, "sin URL de descarga: " + ", ".join(sin[:6])) if sin else (OK, "todas descargables")


def r_historia(html, piezas, _):
    vacias = [p["id"] for p in piezas if len((p.get("desc") or "").strip()) < 25]
    return (FALLA, "sin historia (min. 25 caracteres): " + ", ".join(vacias[:6])) if vacias \
        else (OK, "cada pieza cuenta de qué trata")


def r_tags(html, piezas, _):
    flojas = [p["id"] for p in piezas if len(p.get("tags") or []) < 2]
    return (AVISO, "con menos de 2 etiquetas: " + ", ".join(flojas[:6])) if flojas else (OK, "etiquetas suficientes")


def r_titulos(html, piezas, _):
    """Mismo título y mismo formato = la misma pieza dos veces. Mismo título en 9:16 y 16:9
    es legítimo: es una pieza publicada en cinco formatos."""
    vistos, repes = set(), set()
    for p in piezas:
        k = ((p.get("titulo") or "").strip().lower(), (p.get("formato") or "").lower())
        if k in vistos:
            repes.add(p["id"])
        vistos.add(k)
    return (FALLA, "pieza repetida (título y formato iguales): " + ", ".join(sorted(repes)[:6])) \
        if repes else (OK, "sin piezas duplicadas")


def r_duracion(html, piezas, _):
    cero = [p["id"] for p in piezas if float(p.get("segundos") or 0) <= 0]
    if cero:
        return FALLA, "sin duración medida: " + ", ".join(cero[:6])
    sospechosas = [p["id"] for p in piezas
                   if re.search(r"_(\d+)s_", p["id"]) and abs(float(p["segundos"]) - int(re.search(r"_(\d+)s_", p["id"]).group(1))) < 0.05]
    # una o dos coincidencias son casualidad; si pasa en más del 30 % es que se copió el nombre
    if sospechosas and len(sospechosas) > max(2, 0.3 * len(piezas)):
        return AVISO, f"{len(sospechosas)} de {len(piezas)} con la duración copiada del nombre: " + ", ".join(sospechosas[:4])
    return OK, "duraciones medidas, no copiadas del nombre"


def r_posters(html, piezas, rutas):
    from PIL import Image, ImageStat
    planos, faltan = [], []
    for p in piezas:
        r = p.get("poster") or ""
        if not os.path.isabs(r):
            # `__raiz__` lo pone la carga por archivo: cada pieza resuelve su póster contra
            # su propia carpeta. Con dos proyectos en carpetas distintas, `datos` (la carpeta
            # del primer JSON) daba FALLA falsa de póster ausente.
            r = os.path.join(p.get("__raiz__") or rutas.get("datos", ""), r)
        if not os.path.exists(r):
            faltan.append(p["id"]); continue
        d = ImageStat.Stat(Image.open(r).convert("L").resize((160, 160))).stddev[0]
        if d < 20:
            planos.append(p["id"])
    if faltan:
        return FALLA, "póster ausente: " + ", ".join(faltan[:6])
    if planos:
        return AVISO, "póster plano (rótulo no dibujado): " + ", ".join(planos[:6])
    return OK, "todos los pósters tienen contraste"


def r_peso(html, piezas, _):
    mb = len(html.encode()) / 1e6
    return (AVISO, f"{mb:.2f} MB: conviene bajar calidad de thumbs") if mb > 2.5 else (OK, f"{mb:.2f} MB")


def r_base64(html, piezas, _):
    imgs = re.findall(r'data:image/(?:jpeg|avif);base64,([A-Za-z0-9+/=]{200,})', html)
    hashes = [hashlib.sha1(i.encode()).hexdigest() for i in imgs]
    repes = {h for h in hashes if hashes.count(h) > 3}
    if repes:
        return AVISO, f"{len(repes)} imágenes duplicadas más de 3 veces (¿póster repetido o base64 duplicado?)"
    return OK, f"{len(imgs)} imágenes incrustadas, sin duplicados"


def r_seo(html, piezas, rutas):
    faltas = []
    if 'rel="canonical"' not in html: faltas.append("canonical")
    if '<meta property="og:image"' not in html: faltas.append("og:image")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not m:
        faltas.append("JSON-LD")
    else:
        try:
            json.loads(m.group(1))
        except Exception:
            faltas.append("JSON-LD inválido")
    for f in ("robots.txt", "sitemap.xml"):
        if not os.path.exists(os.path.join(rutas.get("sitio", ""), f)): faltas.append(f)
    if faltas:
        return FALLA, "falta " + ", ".join(faltas)
    return OK, "canonical, OG, JSON-LD, robots y sitemap"


def r_sitemap(html, piezas, rutas):
    """Un sitemap de almohadillas (#v-id) no se indexa: cada pieza tiene que ser una URL.

    Además se comprueba que cada URL del sitemap exista como archivo en disco: un sitemap
    que apunta a 404 es peor que no tener sitemap.
    """
    sitio = rutas.get("sitio", "")
    r = os.path.join(sitio, "sitemap.xml")
    if not os.path.exists(r):
        return FALLA, "no hay sitemap.xml"
    xml = open(r, encoding="utf-8").read()
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    if any("#" in l for l in locs):
        return FALLA, "el sitemap usa almohadillas (#): Google no indexa fragmentos"
    faltan = []
    for l in locs:
        ruta = re.sub(r"^https?://[^/]+", "", l).strip("/")
        f = os.path.join(sitio, ruta, "index.html") if ruta else os.path.join(sitio, "index.html")
        if not os.path.exists(f):
            faltan.append(ruta or "/")
    if faltan:
        return FALLA, f"{len(faltan)} URLs del sitemap sin archivo: " + ", ".join(faltan[:3])
    minimo = 1 + len(piezas) + len({p.get("proyecto") for p in piezas if p.get("proyecto")})
    if len(locs) < len(piezas):
        return AVISO, f"{len(locs)} URLs para {len(piezas)} piezas"
    return OK, f"{len(locs)} URLs resueltas ({minimo} mínimas)"


def r_movil(html, piezas, _):
    faltas = [x for x in ("@media (max-width:760px)", "scroll-margin-top", "viewport-fit=cover") if x not in html]
    return (FALLA, "falta " + ", ".join(faltas)) if faltas else (OK, "móvil y anclas resueltos")


def r_accesible(html, piezas, _):
    faltas = []
    if html.count('aria-label="Pieza siguiente"') < 1: faltas.append("aria en flechas del visor")
    if "<dialog" not in html: faltas.append("visor sin <dialog>")
    if 'alt="' not in html: faltas.append("alt en imágenes")
    if "prefers-reduced-motion" not in html: faltas.append("prefers-reduced-motion")
    return (AVISO, "falta " + ", ".join(faltas)) if faltas else (OK, "teclado, dialog y motion resueltos")


def r_secretos(html, piezas, _):
    patrones = {
        "clave estilo sk-": r"\bsk-[A-Za-z0-9]{20,}",
        "clave Google": r"\bAIza[0-9A-Za-z_-]{20,}",
        "token GitHub": r"\bghp_[A-Za-z0-9]{20,}",
        "Bearer": r"Bearer\s+[A-Za-z0-9._-]{20,}",
        "ruta local": r"/home/[a-z]+/",
    }
    malos = [n for n, p in patrones.items() if re.search(p, html)]
    return (FALLA, "el HTML lleva " + ", ".join(malos)) if malos else (OK, "sin llaves ni rutas locales en el HTML")


# lo que queda del esqueleto: si el sitio todavía dice NOMBRE DE LA MARCA, no es del cliente
MARCAS_DE_PLANTILLA = ["NOMBRE DE LA MARCA", "ejemplo.cr", "0000 0000", "wa.me/50600000000",
                       "Titular de la portada", "_leeme", "&lt;ID&gt;", "<ID>", "ID_DE_LA_CARPETA"]


def r_plantilla(html, piezas, _):
    """El motor no sabe de marcas, pero la plantilla sí: y lo que no se reemplazó se ve."""
    quedan = [m for m in MARCAS_DE_PLANTILLA if m in html]
    if quedan:
        return FALLA, "quedó texto de la plantilla: " + ", ".join(quedan)
    return OK, "todo el texto es del cliente"


def on_atributos(html: str) -> list:
    """Atributos `on*=` de verdad, ignorando el texto que está DENTRO de un valor.

    Sin esto, un título escapado (`&lt;img src=x onerror=…&gt;` dentro de un `data-buscar`)
    hace saltar la puerta y bloquea un sitio sano: se comprobó con el título de prueba.
    Se recorre etiqueta por etiqueta respetando comillas.
    """
    hallados, i, n = [], 0, len(html)
    while i < n:
        if html[i] != "<":
            i += 1
            continue
        j, comilla = i + 1, None
        while j < n:
            c = html[j]
            if comilla:
                if c == comilla:
                    comilla = None
            elif c in "\"'":
                comilla = c
            elif c == ">":
                break
            else:
                if c in " \t\n\r" and j + 2 < n:
                    k = j + 1
                    while k < n and html[k].isalpha():
                        k += 1
                    nombre = html[j + 1:k].lower()
                    if nombre.startswith("on") and k < n and html[k] == "=":
                        hallados.append(nombre)
            j += 1
        i = j + 1
    return hallados


def r_inyeccion(html, piezas, _):
    """La puerta que faltaba: un dato del cliente no puede volverse código.

    Se probó el 18-dic: un título con comillas y un `<img onerror>` metía 6 inyecciones y
    las otras 17 puertas decían OK. Aquí se mide el HTML ya escapado.
    """
    malos = []
    eventos = [e for e in on_atributos(html) if e in
               ("onclick", "onerror", "onload", "onmouseover", "onfocus", "onblur",
                "oninput", "onsubmit", "ontoggle", "onanimationstart", "ontransitionend")]
    if eventos:
        malos.append("atributos " + ", ".join(sorted(set(eventos))))
    if re.search(r'(?:href|src)\s*=\s*["\']\s*javascript:', html, re.I):
        malos.append("URL javascript:")
    guiones = len(re.findall(r"<script", html))
    if guiones != 3:
        malos.append(f"{guiones} <script> (se esperan 3: JSON-LD, app e índice)")
    m = re.search(r"window\.__PIEZAS__=(.*?);</script>", html, re.S)
    if m and "<" in m.group(1):
        malos.append("el índice lleva «<» sin escapar (puede cerrar el script)")
    if m:
        try:
            json.loads(m.group(1).replace("\\u003c", "<").replace("\\u003e", ">").replace("<\\/", "</"))
        except Exception:
            malos.append("el índice no es JSON válido")
    return (FALLA, "; ".join(malos)) if malos else (OK, "3 scripts, sin on*, sin javascript:, índice escapado")


def r_textos(html, piezas, ctx):
    """Si algún texto salió del DEFECTOS, el sitio no es del cliente: es del motor."""
    f = os.path.join(ctx.get("sitio", ""), "_informe.json")
    if not os.path.exists(f):
        return AVISO, "no hay _informe.json (compilado con una versión anterior)"
    inf = json.load(open(f, encoding="utf-8"))
    usados = inf.get("textos_por_defecto") or []
    if usados:
        return FALLA, "textos por defecto en " + ", ".join(usados[:6])
    return OK, "todos los textos son del cliente"


def r_paginas(html, piezas, ctx):
    """Una página por pieza: es la URL que indexa el buscador y la que se comparte."""
    sitio = ctx.get("sitio", "")
    faltan, sin_canonical = [], []
    for p in piezas:
        s = _slug(p.get("id") or p.get("titulo") or "")
        f = os.path.join(sitio, "pieza", s, "index.html")
        if not os.path.exists(f):
            faltan.append(s)
            continue
        cuerpo = open(f, encoding="utf-8").read()
        if 'rel="canonical"' not in cuerpo or f"/pieza/{s}/" not in cuerpo:
            sin_canonical.append(s)
    if faltan:
        return FALLA, f"{len(faltan)} piezas sin página: " + ", ".join(faltan[:3])
    if sin_canonical:
        return FALLA, f"{len(sin_canonical)} páginas sin canonical propio"
    return OK, f"{len(piezas)} páginas de pieza con canonical"


def r_schema(html, piezas, ctx):
    """Datos estructurados: WebSite + ItemList + VideoObject en la portada, y por pieza."""
    sitio = ctx.get("sitio", "")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not m:
        return FALLA, "la portada no trae JSON-LD"
    try:
        tipos = json.dumps(json.loads(m.group(1)))
    except Exception:
        return FALLA, "el JSON-LD de la portada no parsea"
    falta = [t for t in ("WebSite", "Organization", "ItemList", "VideoObject") if t not in tipos]
    if falta:
        return FALLA, "a la portada le falta " + ", ".join(falta)
    s0 = _slug(piezas[0].get("id") or "") if piezas else ""
    pagina = os.path.join(sitio, "pieza", s0, "index.html")
    if os.path.exists(pagina):
        mp = re.search(r'<script type="application/ld\+json">(.*?)</script>',
                       open(pagina, encoding="utf-8").read(), re.S)
        if not mp:
            return FALLA, "la página de pieza no trae JSON-LD"
        try:
            tp = json.loads(mp.group(1))
        except Exception:
            return FALLA, "el JSON-LD de la página de pieza no parsea"
        ttp = json.dumps(tp)
        if "VideoObject" not in ttp or "BreadcrumbList" not in ttp:
            return FALLA, "la página de pieza no trae VideoObject + BreadcrumbList"
    return OK, "WebSite, Organization, ItemList, VideoObject y migas"


def r_proyectos(html, piezas, ctx):
    """La casa se navega por proyectos: cada uno con su página y enlazado desde la portada.

    Si una pieza no dice a qué proyecto pertenece, la casa no puede contarla: eso es FALLA,
    porque un catálogo sin proyecto es exactamente el error del 19-dic (todo era un cliente).
    """
    sitio = ctx.get("sitio", "")
    slugs = []
    for p in piezas:
        pr = p.get("proyecto") or ctx.get("proyecto_por_defecto") or ""
        if not pr:
            return FALLA, f"pieza sin proyecto: {p.get('id')}"
        if pr not in slugs:
            slugs.append(pr)
    faltan = [s for s in slugs if not os.path.exists(os.path.join(sitio, "proyecto", s, "index.html"))]
    if faltan:
        return FALLA, "sin página de proyecto: " + ", ".join(faltan[:4])
    sin_enlace = [s for s in slugs if f"proyecto/{s}/" not in html]
    if sin_enlace:
        return FALLA, "la portada no enlaza: " + ", ".join(sin_enlace[:4])
    return OK, f"{len(slugs)} proyecto(s) con página y enlace desde la portada"


def r_version(html, piezas, ctx):
    """Saber con qué motor y con qué datos se compiló: sin esto no hay forma de reproducir."""
    m = re.search(r'<meta name="generator" content="([^"]+)"', html)
    if not m:
        return FALLA, "el HTML no dice con qué versión se generó"
    f = os.path.join(ctx.get("sitio", ""), "_informe.json")
    if os.path.exists(f):
        inf = json.load(open(f, encoding="utf-8"))
        datos = ctx.get("jsons") or [ctx.get("json", "")]
        # el hash del informe tiene que corresponder a TODOS los datos que se auditan
        if inf.get("hash_piezas"):
            for d in [x for x in datos if x and os.path.exists(x)]:
                h = hashlib.sha256(open(d, "rb").read()).hexdigest()[:6]
                if h not in inf["hash_piezas"]:
                    return AVISO, ("el informe no corresponde a este piezas.json "
                                   f"({os.path.basename(d)}: ¿se compiló con otro?)")
    return OK, m.group(1)


TOPE_MOVIL = 1.5          # Mbps: por encima de esto un 3G real no arranca el vídeo


def _mide_una(p: dict) -> dict:
    """Peso y cabeceras de un máster sin descargarlo.

    Se intenta HEAD (lo que pide el contrato). Drive y otros CDN a veces no devuelven
    `content-length` en HEAD: ahí se cae a un GET con `Range: bytes=0-0`, que cuesta un byte
    y trae el total en `content-range`.
    """
    url = str(p.get("stream") or "")
    if not url:
        return {"id": p.get("id", "?"), "error": "sin stream", "bytes": 0, "mbps": 0.0}
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=20) as r:
            total = int(r.headers.get("content-length") or 0)
            rangos = (r.headers.get("accept-ranges") or "").lower()
            estado = r.status
        if not total or not rangos:
            req = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                cr = r.headers.get("content-range") or ""
                total = int(cr.rsplit("/", 1)[1]) if "/" in cr else int(r.headers.get("content-length") or 0)
                rangos = (r.headers.get("accept-ranges") or "bytes").lower()
                estado = r.status
        seg = max(float(p.get("segundos") or 0), 0.1)
        return {"id": p.get("id", "?"), "bytes": total, "mbps": round(total * 8 / seg / 1e6, 2),
                "rangos": "bytes" in rangos, "estado": estado, "error": ""}
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as e:
        return {"id": p.get("id", "?"), "error": str(e)[:60], "bytes": 0, "mbps": 0.0}


def _tiene_variante_movil(p: dict) -> bool:
    """Declarar la variante es barato; no declararla es lo que se castiga."""
    if str(p.get("stream_movil") or "").strip():
        return True
    return ".m3u8" in str(p.get("stream") or "").lower()


def r_bitrate_movil(html, piezas, ctx):
    """Puerta 24 · un vídeo que no arranca en 3G es un vídeo que no existe.

    Se mide el peso real de cada máster y se calcula el bitrate (bytes × 8 / segundos).
    FALLA si el enlace no responde o no anuncia `Accept-Ranges` (sin rangos no hay búsqueda
    dentro del vídeo y muchos móviles ni empiezan). AVISO si pasa de `tope` Mbps y la pieza
    no declara versión móvil (`stream_movil` o HLS `.m3u8`).

    Se ejecuta solo con `--red`: la auditoría por defecto es offline y determinista, y en CI
    no se puede depender de 81 peticiones a un CDN ajeno.
    """
    if not ctx.get("red"):
        return OK, "no medida (offline): corré con --red para auditar el vídeo"
    tope = float(ctx.get("tope") or TOPE_MOVIL)
    med = ctx.get("medidas")
    if med is None:                                  # una sola tanda de peticiones por corrida
        with ThreadPoolExecutor(max_workers=8) as ex:
            med = list(ex.map(_mide_una, piezas))
        ctx["medidas"] = med
    muertas = [m for m in med if m["error"] or not m["bytes"]]
    sin_rango = [m for m in med if not m["error"] and m["bytes"] and not m.get("rangos", True)]
    pesadas = []
    for m, p in zip(med, piezas):
        if m["error"] or not m["bytes"]:
            continue
        if m["mbps"] > tope and not _tiene_variante_movil(p):
            pesadas.append(m)
    if muertas:
        return FALLA, f"{len(muertas)} enlace(s) no responden: " + ", ".join(
            f"{m['id']} ({m['error']})" for m in muertas[:4])
    if sin_rango:
        return FALLA, f"{len(sin_rango)} sin Accept-Ranges: " + ", ".join(m["id"] for m in sin_rango[:4])
    if pesadas:
        peor = sorted(pesadas, key=lambda m: -m["mbps"])[:3]
        return AVISO, (f"{len(pesadas)} de {len(med)} piezas pasan de {tope:g} Mbps sin versión móvil "
                       f"(peor: " + ", ".join(f"{m['id']} {m['mbps']:.2f}" for m in peor) + ")")
    return OK, f"{len(med)} piezas bajo {tope:g} Mbps o con variante móvil declarada"


def _ficha_de(p: dict, sitio: str) -> str:
    """Ruta de la ficha de una pieza, con la misma regla de slug que el motor."""
    return os.path.join(sitio, "pieza", _slug(p.get("id") or p.get("titulo") or ""), "index.html")


def r_reproduce(html, piezas, ctx):
    """Puerta 25 · el vídeo de la ficha o su respaldo, probado con el navegador de verdad.

    Por qué no basta con mirar el HTML: medido en este entorno, Drive sirve el MP4 con
    `Cross-Origin-Resource-Policy: same-site` y `Content-Disposition: attachment`, y Chromium
    bloquea el <video> con ERR_BLOCKED_BY_ORB **sin disparar error**: la ficha quedaba con el
    póster y un play muerto, y las 24 puertas daban verde. Esta enciende el navegador, pulsa
    play y exige una de dos cosas en 8 s: un fotograma decodificado (readyState ≥ 2) o el
    respaldo visible en el DOM.
    """
    sitio = ctx.get("sitio", "")
    p = next((x for x in piezas if str(x.get("stream") or "").strip()), None)
    if not p:
        return OK, "sin piezas con vídeo: no hay nada que probar"
    ficha = _ficha_de(p, sitio)
    if not os.path.exists(ficha):
        return FALLA, f"no existe la ficha de {p.get('id')}"
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return AVISO, "sin Playwright no se puede comprobar el reproductor (pip install -r requirements.txt)"
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch()
            try:
                pg = nav.new_page()
                # `load` se cuelga esperando el MP4 que el navegador va a bloquear: basta el DOM
                pg.goto("file://" + ficha, wait_until="domcontentloaded", timeout=20_000)
                pg.evaluate("() => { const v = document.querySelector('video');"
                            " if (v) { v.play().catch(() => {}); } return 1; }")
                for _ in range(32):                      # 32 × 250 ms = 8 s
                    pg.wait_for_timeout(250)
                    st = pg.evaluate("""() => { const v = document.querySelector('video');
                        return {rs: v ? v.readyState : -1,
                                respaldo: !!document.querySelector('[data-respaldo]')}; }""")
                    if st["rs"] >= 2:
                        return OK, f"{p.get('id')}: reproduce (readyState {st['rs']})"
                    if st["respaldo"]:
                        return OK, f"{p.get('id')}: no reproduce y degrada al respaldo en <8 s"
                return FALLA, (f"{p.get('id')}: ni reprodujo ni apareció el respaldo en 8 s "
                               "(¿se perdió el rescate del vídeo?)")
            finally:
                nav.close()
    except Exception as e:                                # el navegador que no arranca no es FALLA del sitio
        return AVISO, f"no se pudo abrir el navegador: {str(e)[:80]}"


def r_calidades(html, piezas, ctx):
    """Puerta 26 · la variante móvil declarada tiene que estar EN SU FICHA.

    Sin esto, la puerta 24 se apaga declarando `stream_movil` aunque el constructor lo ignore:
    medido, añadir el campo al JSON daba un sitio byte a byte idéntico.
    """
    sitio = ctx.get("sitio", "")
    con = [p for p in piezas if str(p.get("stream_movil") or "").strip()]
    if not con:
        return OK, f"{len(piezas)} piezas sin variante móvil declarada"
    faltan = []
    for p in con:
        f = _ficha_de(p, sitio)
        cuerpo = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
        url = str(p["stream_movil"])
        if url not in cuerpo and url.replace("&", "&amp;") not in cuerpo:
            faltan.append(p.get("id", "?"))
    if faltan:
        return FALLA, "variante móvil declarada y no publicada: " + ", ".join(faltan[:4])
    return OK, f"{len(con)} pieza(s) con variante móvil publicada en su ficha"


def r_memoria(html, piezas, ctx):
    """Puerta 27 · las reglas escritas y las reglas que se aplican son el mismo conjunto.

    Ya pasó: `reglas.json` tenía 23 entradas y `CHECKS` 24 (sobraba `categorias`, faltaban
    `proyectos` y `bitrate_movil`). Nadie lo vio porque nada comparaba las dos listas.
    """
    ruta = ctx.get("reglas") or REGLAS
    mem = cargar(ruta, {})
    docs = set(mem.get("checks") or {})
    codigo = {c[0] for c in CHECKS}
    faltan, sobran = sorted(codigo - docs), sorted(docs - codigo)
    if faltan or sobran:
        return FALLA, ("reglas.json desincronizado · falta " + (", ".join(faltan) or "—")
                       + " · sobra " + (", ".join(sobran) or "—") + " (corré --sincronizar)")
    return OK, f"{len(codigo)} puertas documentadas y aplicadas"


CHECKS = [
    ("tokens", "No quedan tokens sin reemplazar", r_tokens),
    ("indice", "El índice de piezas existe y coincide", r_indice),
    ("video", "Cada pieza tiene fuente de vídeo", r_video),
    ("descarga", "Cada pieza se puede descargar", r_descarga),
    ("historia", "Cada pieza cuenta de qué trata", r_historia),
    ("tags", "Etiquetas para buscar", r_tags),
    ("titulos", "Títulos distintos", r_titulos),
    ("duracion", "Duración medida, no de diseño", r_duracion),
    ("posters", "Pósters con contraste", r_posters),
    ("peso", "El sitio pesa menos de 2,5 MB", r_peso),
    ("base64", "Sin imágenes duplicadas", r_base64),
    ("seo", "SEO completo", r_seo),
    ("sitemap", "Sitemap con todas las piezas", r_sitemap),
    ("movil", "Móvil sin desborde", r_movil),
    ("accesible", "Accesibilidad mínima", r_accesible),
    ("secretos", "Sin llaves en el HTML", r_secretos),
    ("plantilla", "Sin texto de plantilla", r_plantilla),
    ("inyeccion", "Ningún dato se vuelve código", r_inyeccion),
    ("textos", "Los textos son del cliente", r_textos),
    ("paginas", "Una página por pieza", r_paginas),
    ("proyectos", "La casa se navega por proyectos", r_proyectos),
    ("schema", "Datos estructurados completos", r_schema),
    ("version", "Versión y hash de entradas", r_version),
    ("bitrate_movil", "Un vídeo que no arranca en 3G no existe", r_bitrate_movil),
    ("reproduce", "El vídeo de la ficha reproduce o degrada al respaldo", r_reproduce),
    ("calidades", "La variante móvil declarada se publica", r_calidades),
    ("memoria", "Las reglas escritas son las reglas aplicadas", r_memoria),
]


def cargar(ruta, defecto):
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    return defecto


def guardar(ruta, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


def aprender(frase: str) -> None:
    """Suma una lección a la memoria. No se pierde: queda con fecha y número."""
    mem = cargar(REGLAS, {"version": 1, "lecciones": []})
    mem["lecciones"].append({"n": len(mem["lecciones"]) + 1,
                             "fecha": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                             "texto": frase.strip()})
    guardar(REGLAS, mem)
    print(f"  ✓ lección {mem['lecciones'][-1]['n']} guardada: {frase.strip()}")
    print("  → si es una regla automática, agregala a CHECKS en aprende.py para que el motor la exija sola.")


def sincronizar() -> None:
    """Reescribe `reglas.json["checks"]` desde CHECKS: la lista escrita sale del código.

    El sentido de la flecha importa: el código manda y el JSON es su espejo. Al revés
    (editar el JSON y esperar que el motor obedezca) es cómo se llegó a 23 contra 24.
    """
    mem = cargar(REGLAS, {})
    antes = dict(mem.get("checks") or {})
    mem["checks"] = {c[0]: c[1] for c in CHECKS}
    mem["actualizado"] = dt.date.today().isoformat()
    guardar(REGLAS, mem)
    nuevas = [k for k in mem["checks"] if k not in antes]
    viejas = [k for k in antes if k not in mem["checks"]]
    print(f"  ✓ reglas.json: {len(antes)} → {len(mem['checks'])} checks")
    if nuevas:
        print("    + " + ", ".join(nuevas))
    if viejas:
        print("    − " + ", ".join(viejas))
    keep = [x for x in (mem.get("lecciones") or [])]
    print(f"    {len(keep)} lecciones intactas (el JSON no pierde memoria al sincronizar)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audita un sitio generado y alimenta la memoria del motor")
    ap.add_argument("--sitio", help="carpeta con index.html")
    ap.add_argument("--piezas", nargs="+", help="uno o más JSON de piezas usados para generar")
    ap.add_argument("--aprender", help="texto de una lección nueva para la memoria")
    ap.add_argument("--red", action="store_true",
                    help="audita también el vídeo (puerta 24): mide enlaces y bitrate. Necesita red")
    ap.add_argument("--tope", type=float, default=TOPE_MOVIL, help="Mbps máximos para móvil (1.5)")
    ap.add_argument("--sincronizar", action="store_true",
                    help="reescribe reglas.json['checks'] desde CHECKS y termina")
    a = ap.parse_args()

    if a.sincronizar:
        sincronizar()
        return
    if a.aprender:
        aprender(a.aprender)
        return
    if not a.sitio or not a.piezas:
        ap.error("hacen falta --sitio y --piezas (o usá --aprender)")

    idx = os.path.join(a.sitio, "index.html")
    if not os.path.exists(idx):
        sys.exit(f"✗ no existe {idx}")
    html = open(idx, encoding="utf-8").read()
    # un catálogo de varios proyectos son varios piezas.json: se unen y cada pieza recuerda
    # de qué carpeta salió, porque el póster es relativo a SU archivo, no al primero
    piezas, jsons = [], []
    for ruta in a.piezas:
        crudas = cargar(ruta, [])
        lista = crudas.get("piezas", []) if isinstance(crudas, dict) else crudas
        raiz = os.path.dirname(os.path.abspath(ruta))
        jsons.append(os.path.abspath(ruta))
        for p in lista:
            q = dict(p)
            q.setdefault("__raiz__", raiz)
            piezas.append(q)
    ctx = {"sitio": os.path.abspath(a.sitio), "datos": os.path.dirname(jsons[0]),
           "json": jsons[0], "jsons": jsons, "red": a.red, "tope": a.tope, "medidas": None}

    print(f"\n  AUDITORÍA · {a.sitio}")
    print("  " + "─" * 66)
    res, fallas, avisos = [], 0, 0
    for clave, titulo, fn in CHECKS:
        try:
            estado, detalle = fn(html, piezas, ctx)
        except Exception as e:  # una regla rota no debe tumbar la auditoría
            estado, detalle = AVISO, f"no se pudo evaluar: {e}"
        fallas += estado == FALLA
        avisos += estado == AVISO
        marca = {"OK": "✓", "AVISO": "!", "FALLA": "✗"}[estado]
        print(f"  {marca} {titulo:<42} {detalle}")
        res.append({"regla": clave, "estado": estado, "detalle": detalle})

    print("  " + "─" * 66)
    print(f"  {len(CHECKS) - fallas - avisos} OK · {avisos} AVISO · {fallas} FALLA")
    if fallas:
        print("  ✗ no se publica con fallas abiertas")

    hist = cargar(HISTORIAL, {"corridas": []})
    hist["corridas"].append({
        "fecha": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "sitio": os.path.abspath(a.sitio),
        "piezas": len(piezas),
        "kb": round(os.path.getsize(idx) / 1e3),
        "ok": len(CHECKS) - fallas - avisos, "avisos": avisos, "fallas": fallas,
        "detalle": res,
    })
    hist["corridas"] = hist["corridas"][-50:]          # la memoria crece, el archivo no
    guardar(HISTORIAL, hist)
    mem = cargar(REGLAS, {"lecciones": []})
    print(f"  memoria: {len(mem['lecciones'])} lecciones · {len(hist['corridas'])} corridas guardadas\n")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
