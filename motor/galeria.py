#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Galeria web cinematografica — motor del kit (v2).

No sabe de ninguna marca: todo lo que aparece en la pagina entra por dos archivos
(marca.json y piezas.json). El mismo comando sirve para cualquier cliente o producto.

Qué escribe, además del sitio:

    index.html                     la galería completa (autocontenida)
    pieza/<slug>/index.html        una página por pieza, con VideoObject y migas
    categoria/<slug>/index.html    una página por colección, con ItemList
    assets/t/*.jpg                 miniaturas compartidas (360 y 152 px)
    assets/og/*.jpg                1000x525 para og:image y thumbnailUrl
    robots.txt · sitemap.xml       URLs reales, sin almohadillas
    _informe.json                  versión, hash de entradas, modo y avisos

Comando:

    python3 galeria.py --config clientes/<c>/marca.json \
                       --piezas clientes/<c>/piezas.json \
                       --salida salidas/<c> [--estricto] [--imagenes auto|inline|archivos]

Dos decisiones que cuestan una línea y evitan clases enteras de error:
  · todo dato del cliente pasa por `esc()` antes de tocar el HTML;
  · el índice `__PIEZAS__` se serializa con `<` escapado, así un título no puede cerrar
    el `<script>` que lo contiene.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html as HTML
import io
import json
import os
import re
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from datetime import date

from PIL import Image, ImageStat
from PIL import features as PIL_FEATURES

# ── requisito duro desde 2.1.0: sin AVIF no hay sitio, porque las miniaturas dependen de él.
# Falla al importar y no a mitad de la compilación: es preferible no arrancar a escribir 83 páginas
# con el formato equivocado.
if not PIL_FEATURES.check("avif"):
    raise SystemExit(
        "✗ Pillow no trae AVIF (Image.features.check('avif') == False).\n"
        "  Instalá las dependencias exactas:  pip install -r requirements.txt\n"
        "  Pillow 13.0.0 es la versión con la que se midió y se publicó este motor."
    )

VERSION = "motor 2.1.0 (2026-12-19)"

# ── fecha de compilación: se fija en generar() y la usan sitemap, informe y pie de página.
# Sin esto, dos compilaciones de las mismas entradas dan hashes distintos solo porque pasó
# la medianoche: el lastmod del sitemap, la fecha del informe y el © cambian solos.
HOY = date.today()


def fecha_de_compilacion(cfg: dict):
    """`compilado` de casa.json → SOURCE_DATE_EPOCH → reloj de la máquina.

    El formato es AAAA-MM-DD. Un valor inválido no rompe el build: avisa y usa el reloj,
    porque una fecha mal escrita no es razón para no publicar.
    """
    fijo = str(cfg.get("compilado") or "").strip()
    if fijo:
        try:
            return date.fromisoformat(fijo[:10])
        except ValueError:
            print(f"  · aviso: compilado={fijo!r} no es AAAA-MM-DD; se usa el reloj")
    epoch = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
    if epoch.isdigit():
        return date.fromtimestamp(int(epoch))
    return date.today()

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:            # para que `import imagenes` funcione desde cualquier cwd
    sys.path.insert(0, AQUI)
PLANTILLA = os.path.join(AQUI, "plantilla.html")

# las imágenes viven aparte: es la parte que más cambia (ver motor/imagenes.py)
from imagenes import (derivados_poster, escribir_avif, escribir_bytes,  # noqa: E402
                       escribir_og, poster_util, thumb)

FMT_TXT = {"9x16": "9:16", "16x9": "16:9", "4x5": "4:5", "1x1": "1:1", "2x3": "2:3"}
ANCHOS = {"9x16": 420, "16x9": 420, "4x5": 400, "1x1": 360, "2x3": 300}

# por encima de este peso de miniaturas el índice deja de inlinearlas y usa archivos:
# se conserva «cero peticiones» para catálogos chicos y se mueve el techo para los grandes
LIMITE_INLINE = 1_800_000

# campos obligatorios del contrato: si faltan, el sitio sale con copy neutro y hay que saberlo
TEXTOS_MINIMOS = ("kicker", "h1", "h1em", "hero_p", "pie_txt", "manif_h2", "manif_p1",
                  "gal_kicker", "gal_tit", "gal_nota", "vacio", "aviso", "legal",
                  "btn_desc", "btn_ficha")

# ── valores por defecto: si el config no trae un campo, el sitio no truena ──
DEFECTOS = {
    "marca": {
        "nombre": "MI MARCA",
        "claim": "contenido con oficio",
        "sector": "Mi sector",
        "dominio": "ejemplo.com",
        "descripcion": "Galeria de piezas de video: se ven, se reproducen y se descargan.",
        "keywords": "galeria de video, piezas para redes, descarga libre",
        "locale": "es-CR",
        "locale_og": "es_CR",
        "autor": "Mi marca",
    },
    "colores": {
        "verde": "#173F30", "fondo": "#0B1512", "crema": "#FFFAF3", "acento": "#F4D786",
        "alerta": "#BD2D42", "hueso": "#E9DECF", "gris": "#9AA79F",
        "linea": "rgba(244,215,134,.20)",
    },
    "lugar": {"corto": "Aqui", "largo": "Aqui"},
    "contacto": {"whatsapp_url": "", "whatsapp_texto": "Escribinos", "carpeta": ""},
    "textos": {},
    "hashtags": [],
}


# ═══════════════════════════════════════════════════════ básicos
def leer_json(ruta: str) -> dict:
    if not os.path.exists(ruta):
        sys.exit(f"✗ no existe {ruta}")
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def fundir(base: dict, encima: dict) -> dict:
    """Fusión profunda: el config manda, los defectos rellenan lo que falte."""
    out = dict(base)
    for k, v in encima.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = fundir(out[k], v)
        else:
            out[k] = v
    return out


def esc(v) -> str:
    """Un solo punto de escape para todo lo que viene del cliente.

    Sin esto, un título con comillas rompe el atributo y un `<img onerror>` se ejecuta:
    se comprobó el 18-dic con 6 inyecciones dentro de un HTML que la auditoría daba por
    bueno. Escapar en el borde es más barato que auditar después.
    """
    return HTML.escape(str(v if v is not None else ""), quote=True)


def slug(v: str) -> str:
    """Identificador estable para URLs: sin tildes, sin espacios, sin mayúsculas."""
    s = unicodedata.normalize("NFD", str(v))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return re.sub(r"-{2,}", "-", s)


def hash_archivo(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:12]


# ═══════════════════════════════════════════════════════ contrato
URL_OK = re.compile(r"^https://[^\s\"'<>]+$")
MALO = re.compile(r"(javascript:|data:text/html|<script|\son\w+\s*=)", re.I)


def validar(cfg: dict, piezas: list[dict]) -> tuple:
    """Devuelve (errores, avisos). Con --estricto, un error detiene la compilación.

    Esto es el borde de entrada: aquí se atajan los datos que después no se pueden
    distinguir de un sitio bueno (un texto genérico, una URL que no es una URL).
    """
    errores, avisos = [], []
    m = cfg.get("marca", {})
    for campo in ("nombre", "dominio", "descripcion", "locale"):
        if not str(m.get(campo) or "").strip():
            errores.append(f"marca.json: falta marca.{campo}")
    if m.get("dominio") and not re.match(r"^[a-z0-9.-]+\.[a-z]{2,}$", str(m["dominio"])):
        errores.append(f"marca.json: marca.dominio no parece un dominio · {m['dominio']!r}")
    for campo in TEXTOS_MINIMOS:
        if not str(cfg.get("textos", {}).get(campo) or "").strip():
            avisos.append(f"marca.json: falta textos.{campo} (sale el texto por defecto)")
    if not cfg.get("colores", {}).get("acento"):
        errores.append("marca.json: falta colores.acento")

    conocidos = {x.get("slug") for x in (cfg.get("__proyectos__") or [])}
    vistos = {}
    for p in piezas:
        pid = str(p.get("id") or "").strip()
        nombre = pid or "(sin id)"
        if not pid:
            errores.append("piezas.json: hay una pieza sin id")
        elif not re.match(r"^[A-Za-z0-9_.-]+$", pid):
            errores.append(f"piezas.json: id con caracteres raros · {pid!r}")
        if pid in vistos:
            errores.append(f"piezas.json: id repetido · {pid}")
        vistos[pid] = True

        fmt = str(p.get("formato") or "").replace(":", "x").replace("/", "x")
        if fmt not in FMT_TXT:
            errores.append(f"{nombre}: formato inválido {p.get('formato')!r} (9:16 16:9 4:5 1:1 2:3)")
        if not str(p.get("titulo") or "").strip():
            errores.append(f"{nombre}: falta titulo")
        if len(str(p.get("desc") or "").strip()) < 25:
            errores.append(f"{nombre}: desc de menos de 25 caracteres (la ficha no cuenta nada)")
        if not str(p.get("coleccion") or p.get("cola") or "").strip():
            avisos.append(f"{nombre}: sin coleccion (cae en «Piezas»)")
        try:
            if float(p.get("segundos") or 0) <= 0:
                errores.append(f"{nombre}: segundos debe ser > 0")
        except (TypeError, ValueError):
            errores.append(f"{nombre}: segundos no es un número")
        if len([t for t in (p.get("tags") or []) if str(t).strip()]) < 2:
            avisos.append(f"{nombre}: menos de 2 etiquetas")
        for campo in ("stream", "descarga", "ficha"):
            v = str(p.get(campo) or "")
            if v and not URL_OK.match(v):
                errores.append(f"{nombre}: {campo} no es una URL https · {v[:40]!r}")
        if conocidos and (p.get("proyecto") or "") not in conocidos:
            errores.append(f"{nombre}: proyecto {(p.get('proyecto') or '(vacío)')!r} no está en proyectos.json")
        for campo in ("titulo", "desc", "coleccion"):
            if MALO.search(str(p.get(campo) or "")):
                errores.append(f"{nombre}: {campo} trae marcado o script")
        if p.get("poster") and not os.path.exists(p["poster"]):
            errores.append(f"{nombre}: el póster no existe · {p['poster']}")
    return errores, avisos


# ═══════════════════════════════════════════════════════ publicación de fotos
def media(p: dict, *, ancho: int, alto: int, alt: str = "", clase: str = "",
          prefijo: str = "", lazy: bool = True) -> str:
    """Devuelve la etiqueta de imagen correcta según el modo de compilación.

    · inline  → un solo `<img>` con el AVIF incrustado (sin peticiones, sin respaldo: en base64
                no se pueden mandar dos formatos sin duplicar los bytes).
    · archivos → `<picture>` con AVIF y JPEG de respaldo: el navegador moderno baja 35-41 % menos
                y el viejo sigue viendo la foto.
    La primera imagen del pliegue se marca `fetchpriority="high"` y no se carga en diferido,
    porque diferir el LCP es la forma más fácil de arruinar la portada.
    """
    img = p.get("img") or ""
    cls = f' class="{clase}"' if clase else ""
    alt = esc(alt)                       # un título con comillas rompía el atributo: se escapa aquí,
    if img.startswith("data:"):          # en el único punto donde se arma la etiqueta
        return (f'<img{cls} src="{img}" alt="{alt}" loading="lazy" decoding="async" '
                f'width="{ancho}" height="{alto}">')
    avif = p.get("avif") or ""
    jpg = p.get("jpg") or img
    carga = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    fuente = f'<source type="image/avif" srcset="{prefijo}{avif}">' if avif else ""
    return (f'<picture>{fuente}<img{cls} src="{prefijo}{jpg}" alt="{alt}"{carga} '
            f'width="{ancho}" height="{alto}"></picture>')


# ═══════════════════════════════════════════════════════ imágenes → motor/imagenes.py


# ═══════════════════════════════════════════════════════ piezas
def normalizar(p: dict) -> dict:
    fmt = (p.get("formato") or "9x16").replace(":", "x").replace("/", "x")
    if fmt not in FMT_TXT:
        fmt = "9x16"
    return {
        "id": p.get("id") or "",
        "slug": slug(p.get("id") or p.get("titulo") or "pieza"),
        "titulo": p.get("titulo") or "Sin título",
        "desc": p.get("desc") or "",
        "cola": p.get("coleccion") or p.get("cola") or "Piezas",
        "fmt": fmt,
        "fmt_txt": FMT_TXT[fmt],
        "seg": float(p.get("segundos") or 0),
        "tags": [t for t in (p.get("tags") or []) if t],
        "poster": p.get("poster") or "",
        "video": p.get("video") or "",
        "stream": p.get("stream") or "",
        # versión ligera: opcional y retrocompatible — si falta, el HTML sale igual que antes
        "stream_movil": p.get("stream_movil") or "",
        "descarga": p.get("descarga") or p.get("stream") or "",
        "ficha": p.get("ficha") or "",
        "destacada": bool(p.get("destacada", True)),
        "proyecto": p.get("proyecto") or "",
        "fecha": p.get("fecha") or "",
    }


def tarjeta(p: dict, i: int) -> str:
    buscar = " ".join([p["titulo"], p["desc"], p["cola"], " ".join(p["tags"])]).lower()
    ancho = ANCHOS.get(p["fmt"], 420)
    alto = round(ancho * (1920 / 1080)) if p["fmt"] in ("9x16", "4x5", "2x3") else ancho
    tags = "".join(f'<span class="tag">#{esc(t).replace(" ", "")}</span>' for t in p["tags"][:4])
    return f"""<article class="card" data-fmt="{esc(p['fmt'])}" data-cola="{esc(p['cola'])}" data-buscar="{esc(buscar)}" data-idx="{i}" style="--i:{min(i, 12)}">
  <button class="card__hit" type="button" aria-label="Abrir {esc(p['titulo'])}">
    <span class="card__marco">
      {media(p, ancho=ancho, alto=alto, alt=f"{p['titulo']} — pieza de {p['seg']:.0f} segundos en {p['fmt_txt']}", clase="card__img", lazy=i > 0)}
      <span class="card__b"><span class="b b--fmt">{esc(p['fmt_txt'])}</span><span class="b">{p['seg']:.0f}&#8239;s</span></span>
      <span class="card__play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="currentColor"/></svg></span>
    </span>
    <span class="card__cuerpo">
      <span class="card__cola">{esc(p['cola'])}</span>
      <span class="card__t">{esc(p['titulo'])}</span>
      <span class="card__d">{esc(p['desc'])}</span>
      <span class="card__tags">{tags}</span>
    </span>
  </button>
</article>"""


def tira(p: dict) -> str:
    return f"""<li class="ti"><button class="ti__hit" type="button" data-idx="{p['idx']}">
  {media(p, ancho=152, alto=270)}
  <span class="ti__t">{esc(p['titulo'])}</span><span class="ti__m">{esc(p['fmt_txt'])} · {p['seg']:.0f}&#8239;s</span>
</button></li>"""


def _json_seguro(obj) -> str:
    """JSON que no puede cerrar el <script> que lo contiene."""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/").replace("<", "\\u003c").replace(">", "\\u003e")


def indice(piezas: list[dict]) -> str:
    ligero = [{
        "base": p["id"], "mp4": (p["video"].split("/")[-1] or p["id"]),
        "titulo": p["titulo"], "desc": p["desc"], "col": p["cola"], "fmt": p["fmt_txt"],
        "seg": p["seg"], "tags": p["tags"], "local": p["video"], "src": p["stream"],
        "id": p["id_drive"], "ver": p["ficha"], "dl": p["descarga"],
        "url": "pieza/" + p["slug"] + "/",
    } for p in piezas]
    return _json_seguro(ligero)


def jsonld(piezas: list[dict], m: dict) -> str:
    base = "https://" + m["marca"]["dominio"]
    items = []
    for p in piezas:
        items.append({
            "@type": "VideoObject",
            "name": p["titulo"],
            "description": p["desc"] or p["titulo"],
            "thumbnailUrl": [f"{base}/assets/og/{p['slug']}.jpg"],
            "uploadDate": p.get("fecha") or "2026-12-18",
            "duration": "PT" + str(max(1, round(p["seg"]))) + "S",
            "inLanguage": m["marca"]["locale"],
            "isFamilyFriendly": True,
            "contentUrl": p["stream"] or p["video"],
            "embedUrl": p["ficha"] or (base + "/pieza/" + p["slug"] + "/"),
            "url": base + "/pieza/" + p["slug"] + "/",
            "keywords": ", ".join(p["tags"]),
            "publisher": {"@type": "Organization", "name": m["marca"]["nombre"]},
        })
    grafo = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "name": m["marca"]["nombre"], "url": base,
             "inLanguage": m["marca"]["locale"], "description": m["marca"]["descripcion"]},
            {"@type": "Organization", "name": m["marca"]["nombre"], "url": base,
             "description": m["marca"]["sector"]},
            {"@type": "ItemList", "name": "Piezas de video", "numberOfItems": len(items),
             "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                  "url": base + "/pieza/" + p["slug"] + "/",
                                  "item": it} for i, (p, it) in enumerate(zip(piezas, items))]},
        ],
    }
    return _json_seguro(grafo)


# ═══════════════════════════════════════════════════════ páginas hijas
CSS_HIJA = """
:root{--fondo:%FONDO%;--crema:%CREMA%;--acento:%ACENTO%;--gris:%GRIS%;--linea:%LINEA%}
*{box-sizing:border-box}body{margin:0;background:var(--fondo);color:var(--crema);
font:16px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--acento)}.env{max-width:1000px;margin:0 auto;padding:28px 22px 64px}
nav.migas{font-size:13px;color:var(--gris);margin-bottom:26px}
nav.migas a{color:var(--gris);text-decoration:none}nav.migas a:hover{color:var(--acento)}
h1{font-size:clamp(26px,4vw,44px);line-height:1.1;margin:.2em 0 .5em}
.medios{display:grid;grid-template-columns:320px 1fr;gap:32px;align-items:start}
@media(max-width:760px){.medios{grid-template-columns:1fr}}
.marco{border:1px solid var(--linea);border-radius:16px;overflow:hidden;background:#0a1210}
.marco img,.marco video{display:block;width:100%;height:auto}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 18px;padding:0;list-style:none}
.b{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--gris);
border:1px solid var(--linea);border-radius:999px;padding:5px 11px}
.b--f{color:#0b1512;background:var(--acento);border-color:var(--acento);font-weight:600}
p.d{font-size:17px;color:#e7ded2;max-width:62ch}
.acc{display:flex;gap:12px;flex-wrap:wrap;margin-top:22px}
.btn{display:inline-block;padding:12px 20px;border-radius:999px;text-decoration:none;
font-weight:600;font-size:15px;border:1px solid var(--acento);color:#0b1512;background:var(--acento)}
.btn--g{background:transparent;color:var(--acento)}
.tags{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px;padding:0;list-style:none}
.tags li{font-size:13px;color:var(--gris);border:1px solid var(--linea);border-radius:999px;padding:4px 10px}
.sig{display:flex;justify-content:space-between;gap:16px;margin-top:44px;padding-top:20px;
border-top:1px solid var(--linea);font-size:14px}
footer{margin-top:52px;font-size:13px;color:var(--gris)}
.rejilla{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px;
padding:0;margin:26px 0 0;list-style:none}
.rejilla a{display:block;text-decoration:none;color:var(--crema);font-size:13px}
.rejilla img{width:100%;aspect-ratio:9/16;object-fit:cover;border-radius:10px;
border:1px solid var(--linea);display:block;background:#0a1210}
.rejilla span{display:block;margin-top:6px;color:var(--gris);font-size:11.5px}
.kicker{font-size:11.5px;letter-spacing:.22em;text-transform:uppercase;color:var(--acento);margin:0}
h2.sub{font-size:14px;letter-spacing:.14em;text-transform:uppercase;color:var(--gris);margin:34px 0 0}
.cuenta{font-size:13.5px;color:var(--gris);margin-top:16px}
.aviso{display:block;padding:14px;font-size:13px;color:var(--gris);text-align:center}
.aviso__btn{margin-left:8px;padding:8px 14px;border-radius:999px;cursor:pointer;
border:1px solid var(--acento);background:transparent;color:var(--acento);font:inherit;font-size:13px}
.marco iframe{display:block;width:100%;aspect-ratio:9/16;border:0}
"""


def _css(cfg: dict) -> str:
    c = cfg["colores"]
    return (CSS_HIJA.replace("%FONDO%", c["fondo"]).replace("%CREMA%", c["crema"])
            .replace("%ACENTO%", c["acento"]).replace("%GRIS%", c["gris"])
            .replace("%LINEA%", c["linea"]))


ESTILO = "assets/estilo.css"      # una sola hoja para las 82 páginas hijas


def _cabeza(cfg: dict, titulo: str, desc: str, url: str, og: str, ld: dict,
            css_externo: bool = False) -> str:
    """La portada lleva el CSS inline (autocontenida); las hijas lo enlazan.

    Son 2.622 bytes idénticos repetidos 82 veces: 215 KB de duplicación que además impiden
    que el navegador reutilice la hoja entre páginas.
    """
    m = cfg["marca"]
    estilo = (f'<link rel="stylesheet" href="../../{ESTILO}">' if css_externo
              else "<style>" + _css(cfg) + "</style>")
    return f"""<!doctype html><html lang="{esc(m['locale'])}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="generator" content="{esc(VERSION)} · {cfg['__hash__']}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="video.other">
<meta property="og:site_name" content="{esc(m['nombre'])}">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(og)}">
<meta property="og:image:width" content="900"><meta property="og:image:height" content="473">
<meta property="og:locale" content="{esc(m['locale_og'])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(titulo)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og)}">
<meta name="theme-color" content="{esc(cfg['colores']['fondo'])}">
<script type="application/ld+json">{_json_seguro(ld)}</script>
{estilo}</head><body><div class="env">"""


# ── El respaldo de la ficha, copiado del modal que ya funcionaba en la portada.
# Por qué existe: Drive sirve el MP4 con `Cross-Origin-Resource-Policy: same-site` y
# `Content-Disposition: attachment`, y Chromium bloquea el <video> (ERR_BLOCKED_BY_ORB) sin
# disparar `error` en el elemento. Medido: readyState 0 a los 18 s y ninguna señal. Así que el
# respaldo se dispara por evento Y por techo de 9 s, y deja el póster con el botón al iframe.
RESCATE_JS = """(function(){
var v=document.querySelector('video[data-video]'),D=window.__RESCATE__||{};if(!v)return;
function e(t){return String(t==null?'':t).replace(/&/g,'&amp;').replace(/</g,'&lt;')
 .replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
var caido=false;
function cayo(){if(caido)return;caido=true;var marco=v.parentNode;if(!marco)return;
 marco.innerHTML='<img src="'+e(D.poster)+'" alt="'+e(D.titulo)+'">'
  +'<span class="aviso" data-respaldo>Este póster es el fotograma real. '
  +(D.id?'<button type="button" class="aviso__btn" id="vreplay">Reproducir aquí</button>':'')
  +'</span>';
 var b=document.getElementById('vreplay');
 if(b){b.addEventListener('click',function(){
  var id=String(D.id||'').replace(/[^A-Za-z0-9_-]/g,'');
  marco.innerHTML='<iframe src="https://drive.google.com/file/d/'+id+'/preview" allow="autoplay; fullscreen" allowfullscreen title="'+e(D.titulo)+'"></iframe>';});}}
v.addEventListener('error',cayo);
// techo de 6 s: si a esa altura no hay ni un fotograma decodificado, la pieza no arranca
// (Drive bloqueado, archivo movido, red mala). Se cancela en cuanto hay imagen que mostrar,
// así una conexión lenta de verdad no pierde el reproductor.
var techo=setTimeout(function(){if(v.isConnected&&!v.readyState)cayo();},6000);
function listo(){clearTimeout(techo);}
v.addEventListener('loadeddata',listo);v.addEventListener('playing',listo);
})();"""


def pagina_pieza(cfg: dict, p: dict, prev: dict, nex: dict, proy: dict) -> str:
    """La pieza. Dos contactos: el del proyecto (que vende) y el de la casa (que produce)."""
    m, base = cfg["marca"], "https://" + cfg["marca"]["dominio"]
    url = f"{base}/pieza/{p['slug']}/"
    og = f"{base}/assets/og/{p['slug']}.jpg"
    pk, pc = proy.get("contacto") or {}, cfg["contacto"]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "VideoObject", "name": p["titulo"], "description": p["desc"],
         "thumbnailUrl": [og], "uploadDate": p.get("fecha") or "2026-12-18",
         "duration": "PT" + str(max(1, round(p["seg"]))) + "S",
         "inLanguage": m["locale"], "isFamilyFriendly": True,
         "contentUrl": p["stream"] or p["video"], "embedUrl": url, "url": url,
         "keywords": ", ".join(p["tags"]), "width": 1080, "height": 1920,
         "creator": {"@type": "Organization", "name": m["nombre"], "url": base},
         "publisher": {"@type": "Organization", "name": m["nombre"], "url": base}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": m["nombre"], "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": proy["nombre"],
             "item": f"{base}/proyecto/{proy['slug']}/"},
            {"@type": "ListItem", "position": 3, "name": p["titulo"], "item": url}]},
    ]}
    tags = "".join(f"<li>#{esc(t)}</li>" for t in p["tags"])
    if p["stream"]:
        # el orden de los <source> ES la política de calidad: el navegador se queda con la
        # primera que pueda, así que la ligera va antes y solo aplica a pantalla angosta
        fuentes = (f'<source src="{esc(p["stream_movil"])}" type="video/mp4" '
                   f'media="(max-width: 720px)">' if p["stream_movil"] else "")
        fuentes += f'<source src="{esc(p["stream"])}" type="video/mp4">'
        video = (f'<video controls playsinline preload="none" data-video '
                 f'poster="../../assets/t/{esc(p["slug"])}.jpg" width="360" height="640">'
                 f'{fuentes}</video>')
        datos_rescate = {"poster": f"../../assets/t/{p['slug']}.jpg", "titulo": p["titulo"],
                         "id": p["id_drive"]}
        rescate = ("<script>window.__RESCATE__=" + _json_seguro(datos_rescate) + ";</script>\n"
                   "<script>" + RESCATE_JS + "</script>\n")
    else:
        video = media(p, ancho=360, alto=640, alt=p["titulo"], prefijo="../../", lazy=False)
        rescate = ""
    botones = ""
    if pk.get("whatsapp_url"):
        botones += (f'<a class="btn" href="{esc(pk["whatsapp_url"])}" target="_blank" rel="noopener">'
                    f'{esc(pk.get("whatsapp_texto") or "Escribir al proyecto")}</a>')
    if pc.get("whatsapp_url"):
        botones += (f'<a class="btn btn--g" href="{esc(pc["whatsapp_url"])}" target="_blank" rel="noopener">'
                    f'{esc("Produce: " + m["nombre"])}</a>')
    botones += ('<a class="btn btn--g" href="../../">Ver el catálogo completo</a>')
    return _cabeza(cfg, f"{p['titulo']} · {proy['nombre']} · {m['nombre']}", p["desc"], url, og, ld,
                   css_externo=True) + f"""
<nav class="migas"><a href="../../">{esc(m['nombre'])}</a> › <a href="../../proyecto/{esc(proy['slug'])}/">{esc(proy['nombre'])}</a> › {esc(p['titulo'])}</nav>
<h1>{esc(p['titulo'])}</h1>
<ul class="meta"><li class="b b--f">{esc(p['fmt_txt'])}</li><li class="b">{p['seg']:.0f}&#8239;s</li><li class="b">{esc(proy['nombre'])}</li><li class="b">descarga libre</li></ul>
<div class="medios">
  <div class="marco">{video}</div>
  <div>
    <p class="d">{esc(p['desc'])}</p>
    <p class="cuenta">Proyecto <a href="../../proyecto/{esc(proy['slug'])}/">{esc(proy['nombre'])}</a>{esc(" · " + proy["lugar"] if proy.get("lugar") else "")} · produce {esc(m['nombre'])}</p>
    <div class="acc">
      <a class="btn" href="{esc(p['descarga'])}" target="_blank" rel="noopener" download>Descargar el máster</a>
      {botones.replace('<a class="btn"', '<a class="btn btn--g"', 1) if False else ""}
    </div>
    <div class="acc">{botones}</div>
    <ul class="tags">{tags}</ul>
  </div>
</div>
<div class="sig">
  <a href="../../pieza/{esc(prev['slug'])}/">‹ {esc(prev['titulo'])}</a>
  <a href="../../pieza/{esc(nex['slug'])}/">{esc(nex['titulo'])} ›</a>
</div>
<footer>© {HOY.year} {esc(m['nombre'])} · {esc(m['sector'])} · {esc(cfg['textos'].get('legal') or '')}</footer>
{rescate}</div></body></html>"""


def pagina_proyecto(cfg: dict, proy: dict, piezas: list[dict]) -> str:
    """El proyecto = el «artista» del sello. Su página lleva su marca y su contacto."""
    m, base = cfg["marca"], "https://" + cfg["marca"]["dominio"]
    sl = proy["slug"]
    url = f"{base}/proyecto/{sl}/"
    portada = proy.get("portada") or (f"assets/og/{piezas[0]['slug']}.jpg" if piezas else "")
    og = portada if str(portada).startswith("http") else f"{base}/{portada}"
    cols = {}
    for p in piezas:
        cols[p["cola"]] = cols.get(p["cola"], 0) + 1
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": f"{proy['nombre']} · {m['nombre']}", "url": url,
         "description": proy.get("resumen") or "", "inLanguage": m["locale"],
         "isPartOf": {"@type": "WebSite", "name": m["nombre"], "url": base + "/"},
         "about": {"@type": "Organization", "name": proy["nombre"]}},
        {"@type": "ItemList", "numberOfItems": len(piezas), "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": p["titulo"],
             "url": f"{base}/pieza/{p['slug']}/"} for i, p in enumerate(piezas)]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": m["nombre"], "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": proy["nombre"], "item": url}]},
    ]}
    items = "".join(f"""<li><a href="../../pieza/{esc(p['slug'])}/">
<picture><source type="image/avif" srcset="../../assets/t/{esc(p['slug'])}_mini.avif"><img src="../../assets/t/{esc(p['slug'])}_mini.jpg" alt="{esc(p['titulo'])}" loading="lazy" width="152" height="270"></picture>
{esc(p['titulo'])}<span>{esc(p['fmt_txt'])} · {p['seg']:.0f}&#8239;s</span></a></li>""" for p in piezas)
    chips = "".join(f'<li class="b">{esc(c)} · {n}</li>' for c, n in cols.items())
    pk = proy.get("contacto") or {}
    boton = (f'<a class="btn" href="{esc(pk["whatsapp_url"])}" target="_blank" rel="noopener">'
             f'{esc(pk.get("whatsapp_texto") or "Escribir al proyecto")}</a>' if pk.get("whatsapp_url") else "")
    anio = f" · {proy['anio']}" if proy.get("anio") else ""
    return _cabeza(cfg, f"{proy['nombre']} · {m['nombre']}",
                   proy.get("resumen") or proy["nombre"], url, og, ld,
                   css_externo=True) + f"""
<nav class="migas"><a href="../../">{esc(m['nombre'])}</a> › {esc(proy['nombre'])}</nav>
<p class="kicker">{esc("PROYECTO" + anio)}</p>
<h1>{esc(proy['nombre'])}</h1>
<p class="d">{esc(proy.get('resumen') or '')}</p>
<ul class="meta"><li class="b b--f">{len(piezas)} piezas</li>{f'<li class="b">{esc(proy["lugar"])}</li>' if proy.get('lugar') else ''}<li class="b">produce {esc(m['nombre'])}</li></ul>
{f'<div class="acc">{boton}</div>' if boton else ''}
<h2 class="sub">Colecciones</h2>
<ul class="meta">{chips}</ul>
<ul class="rejilla">{items}</ul>
<footer>© {HOY.year} {esc(m['nombre'])} · <a href="../../">el catálogo completo</a></footer>
</div></body></html>"""


# ═══════════════════════════════════════════════════════ tokens
def rejilla_proyectos(proyectos: list[dict], piezas: list[dict]) -> str:
    """La portada del sello son sus proyectos, no las piezas sueltas."""
    salida = []
    for p in proyectos:
        suyas = [x for x in piezas if x["proyecto"] == p["slug"]]
        if not suyas:
            continue
        portada = p.get("portada") or ""
        img = f'assets/t/{suyas[0]["slug"]}.jpg'
        portada_web = (portada.split("proyectos/", 1)[-1] if portada else "")
        if portada_web and os.path.exists(os.path.join(p.get("__raiz__", ""), portada_web)):
            # la portada del proyecto es su mejor fotograma: se copia a assets
            img = f'assets/t/proyecto-{p["slug"]}.jpg'
        cols = {}
        for x in suyas:
            cols[x["cola"]] = cols.get(x["cola"], 0) + 1
        chips = "".join(f'<span class="tag">{esc(c)} {n}</span>' for c, n in list(cols.items())[:4])
        salida.append(f"""<a class="proy" href="proyecto/{esc(p['slug'])}/">
  <span class="proy__marco">{media({"img": "", "jpg": img, "avif": img[:-4] + ".avif"}, ancho=360, alto=270, alt=p['nombre'])}</span>
  <span class="proy__cuerpo">
    <span class="proy__meta">{esc(str(p.get('anio') or ''))}{' · ' if p.get('anio') else ''}{esc(p.get('lugar') or '')}</span>
    <span class="proy__t">{esc(p['nombre'])}</span>
    <span class="proy__d">{esc((p.get('resumen') or '')[:150])}</span>
    <span class="proy__pie">{len(suyas)} piezas</span>
    <span class="proy__tags">{chips}</span>
  </span>
</a>""")
    return "\n".join(salida)


def clase_rejilla(proyectos: list[dict], piezas: list[dict]) -> str:
    """Con un solo proyecto, la tarjeta ocupa el ancho: una tarjeta suelta en una rejilla de tres
    huecos se lee como un error de maquetación."""
    n = sum(1 for p in proyectos if any(x["proyecto"] == p["slug"] for x in piezas))
    return "rejilla-proy rejilla-proy--una" if n == 1 else "rejilla-proy"


def tokens(m: dict, piezas: list[dict], usados: list) -> dict:
    t = m["textos"]
    c, k = m["colores"], m["contacto"]
    dest = [p for p in piezas if p["destacada"]]
    resto = [p for p in piezas if not p["destacada"]]
    uso = t.get("pie_uso") or [
        "Se pueden publicar y editar: son de dominio público.",
        "Descarga directa desde el visor o desde la carpeta.",
        "Máster por formato, sin recortes ni reescalados.",
    ]
    hashtags = m["hashtags"] or ["#video", "#contenido"]

    def txt(clave: str, por_defecto: str) -> str:
        """Texto del cliente; si no vino, se usa el defecto y queda anotado en el informe."""
        v = t.get(clave)
        if v is None or not str(v).strip():
            if clave in TEXTOS_MINIMOS:       # solo los esenciales: si falta uno, el sitio no es del cliente
                usados.append(f"textos.{clave}")
            return por_defecto
        return v

    return {
        "__DOMINIO__": esc(m["marca"]["dominio"]),
        "__DESC__": esc(m["marca"]["descripcion"]),
        "__VERSION__": esc(VERSION),
        "__HASH__": esc(m.get("__hash__", "")),
        "{{MARCA}}": esc(m["marca"]["nombre"]),
        "{{CLAIM}}": esc(m["marca"]["claim"]),
        "{{SECTOR}}": esc(m["marca"]["sector"]),
        "{{KEYWORDS}}": esc(m["marca"]["keywords"]),
        "{{AUTOR}}": esc(m["marca"]["autor"]),
        "{{LOCALE}}": esc(m["marca"]["locale"]),
        "{{LOCALE_OG}}": esc(m["marca"]["locale_og"]),
        "{{C_VERDE}}": c["verde"], "{{C_FONDO}}": c["fondo"], "{{C_CREMA}}": c["crema"],
        "{{C_ACENTO}}": c["acento"], "{{C_ALERTA}}": c["alerta"], "{{C_HUESO}}": c["hueso"],
        "{{C_GRIS}}": c["gris"], "{{C_LINEA}}": c["linea"],
        "{{LOGO}}": m.get("logo_svg") or (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="3" '
            'fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 9l5 3-5 3z" fill="currentColor"/></svg>'),
        "{{FAVICON}}": m.get("favicon") or (
            "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
            "%3Crect width='32' height='32' rx='8' fill='%230B1512'/%3E%3Cpath d='M13 9l10 7-10 7z' fill='%23F4D786'/%3E%3C/svg%3E"),
        "{{OGIMG}}": "https://" + m["marca"]["dominio"] + "/assets/og/" + (dest[0]["slug"] if dest else "portada") + ".jpg",
        "{{LUGAR_CORTO}}": esc(m["lugar"]["corto"]),
        "{{KICKER}}": esc(txt("kicker", f"{m['marca']['sector']} · {m['lugar']['largo']}")),
        "{{H1}}": esc(txt("h1", m["marca"]["claim"])),
        "{{H1EM}}": esc(txt("h1em", "Galería de piezas")),
        "__HEROP__": esc(txt("hero_p", m["marca"]["descripcion"])),
        "{{CTA2}}": esc(txt("cta2", "Ver todas las piezas")),
        "{{PIE_TXT}}": esc(txt("pie_txt", "másters por formato")),
        "{{MANIF_H2}}": txt("manif_h2", "Lo que hacemos.<br><em>Y cómo se ve.</em>"),
        "{{MANIF_P1}}": esc(txt("manif_p1", "")),
        "{{MANIF_P2}}": esc(txt("manif_p2", "")),
        "{{CIFRA1_TXT}}": esc(txt("cifra1", "piezas en la galería")),
        "{{CIFRA2_TXT}}": esc(txt("cifra2", "formatos por pieza")),
        "{{CIFRA3_TXT}}": esc(txt("cifra3", "piezas descargables")),
        "{{FICHA_ALT}}": esc(txt("ficha_alt", "Fotograma de una de las piezas")),
        "{{FICHA_PIE}}": esc(txt("ficha_pie", m["lugar"]["largo"])),
        "{{GAL_KICKER}}": esc(txt("gal_kicker", "La galería")),
        "{{GAL_TIT}}": esc(txt("gal_tit", "Selección")),
        "{{GAL_NOTA}}": esc(txt("gal_nota", "piezas · todas se pueden ver y descargar")),
        "{{VACIO}}": esc(txt("vacio", "Ninguna pieza coincide con la búsqueda.")),
        "{{AVISO}}": esc(txt("aviso", "Los pósters son fotogramas reales de cada pieza.")),
        "{{FMT_TIT}}": esc(txt("fmt_tit", "Un rodaje, cinco formatos")),
        "{{FMT_INTRO}}": esc(txt("fmt_intro", "Cada proporción se compone aparte y se audita con su propia zona segura.")),
        "{{ARCH_TIT}}": esc(txt("arch_tit", "Archivo completo")),
        "{{ARCH_INTRO}}": esc(txt("arch_intro", "piezas más del taller, todas descargables.")),
        "{{PIE_DESC}}": esc(txt("pie_desc", m["marca"]["descripcion"])),
        "{{WA_URL}}": esc(k.get("whatsapp_url") or "#contacto"),
        "{{WA_TXT}}": esc(k.get("whatsapp_texto") or "Escribinos"),
        "{{PIE_USO}}": "\n        ".join(f"<li>{esc(x)}</li>" for x in uso),
        "{{PIE_TAGS_TIT}}": esc(txt("pie_tags_tit", "Etiquetas")),
        "{{HASHTAGS_PIE}}": esc(" ".join(hashtags)),
        "{{LEGAL}}": esc(txt("legal", "")),
        "{{BTN_DESC}}": esc(txt("btn_desc", "Descargar el máster")),
        "{{BTN_FICHA}}": esc(txt("btn_ficha", "Ver la ficha")),
        "{{BTN_PIEZA}}": esc(txt("btn_pieza", "Ver esta pieza")),
        "__CARPETA__": esc(k.get("carpeta") or "#galeria"),
        "__JSONLD__": jsonld(piezas, m),
        "__N__": str(len(dest)),
        "__TOTAL__": str(len(piezas)),
        "__REST__": str(len(resto)),
        "__HASHTAGS__": "".join(f"<span>{esc(h)}</span>" for h in hashtags) * 2,
        "{{PROY_TIT}}": esc(txt("proy_tit", "Los proyectos")),
        "{{PROY_INTRO}}": esc(txt("proy_intro", "Cada proyecto es un cliente de la casa.")),
        "__PROYECTOS__": rejilla_proyectos(m.get("__proyectos__") or [], piezas),
        "__CLASE_REJILLA__": clase_rejilla(m.get("__proyectos__") or [], piezas),
        "__CATEGORIAS__": "".join(
            f'<a class="chip chip--cat" href="categoria/{slug(c2)}/">{esc(c2)} <span>{n}</span></a>'
            for c2, n in categorias_de(piezas)),
    }


def categorias_de(piezas: list[dict]) -> list[tuple]:
    """Colecciones en orden de aparición, con su número de piezas."""
    orden, cuenta = [], {}
    for p in piezas:
        if p["cola"] not in cuenta:
            orden.append(p["cola"])
            cuenta[p["cola"]] = 0
        cuenta[p["cola"]] += 1
    return [(c, cuenta[c]) for c in orden]


# ═══════════════════════════════════════════════════════ ensamblado
def generar(cfg: dict, piezas_crudas: list[dict], salida: str,
            modo_imagenes: str = "auto", proyectos: list[dict] | None = None) -> dict:
    global HOY
    HOY = fecha_de_compilacion(cfg)      # sitemap, informe y © salen de aquí, no del reloj
    os.makedirs(salida, exist_ok=True)
    # la salida es un producto: lo que sobra de una corrida anterior no se queda
    for viejo in ("thumbs", "categoria"):   # restos de la v1/v2: la salida es un producto
        if os.path.isdir(os.path.join(salida, viejo)):
            import shutil as _sh
            _sh.rmtree(os.path.join(salida, viejo))
    informe = {"version": VERSION, "fecha": HOY.isoformat(),
               "hash_entradas": cfg.get("__hash__", ""),
               "hash_piezas": cfg.get("__hash_piezas__", []), "piezas": 0,
               "descartadas": [], "textos_por_defecto": [], "paginas": {},
               "modo_imagenes": modo_imagenes}

    piezas = []
    for crudo in piezas_crudas:
        p = normalizar(crudo)
        if not poster_util(p["poster"]):
            print(f"  · fuera: {p['id']} (póster ausente o plano)")
            informe["descartadas"].append({"id": p["id"], "motivo": "póster ausente o plano"})
            continue
        m = re.search(r"(?:id=)?([A-Za-z0-9_-]{25,})", p["stream"] or "")
        p["id_drive"] = m.group(1) if m else ""
        piezas.append(p)

    if not piezas:
        sys.exit("✗ no quedó ninguna pieza con póster válido")
    for i, p in enumerate(piezas):
        p["idx"] = i
    dest = [p for p in piezas if p["destacada"]]
    resto = [p for p in piezas if not p["destacada"]]
    if not dest:
        sys.exit("✗ no quedó ninguna pieza destacada con póster válido")

    # ── imágenes: un decode por póster y dos procesos ──
    # Medido antes de esto: 25,6 s de compilación, 96,9 % en Pillow, con 81 de 244 encodes
    # AVIF repetidos. El lote baja a ~12 s y entrega los MISMOS bytes (486/486 hashes).
    # Los workers devuelven bytes; escribir es trabajo del padre, en el orden de `piezas`,
    # así el resultado no depende de quién terminó primero. Con menos de 4 pósters el pool
    # cuesta más de lo que ahorra.
    total_inline = 0
    t_dir = os.path.join(salida, "assets/t")
    og_dir = os.path.join(salida, "assets/og")
    posters = sorted({p["poster"] for p in piezas})
    if len(posters) >= 4:
        with ProcessPoolExecutor(max_workers=2) as ex:
            lote = dict(zip(posters, ex.map(derivados_poster, posters, chunksize=3)))
    else:
        lote = {r: derivados_poster(r) for r in posters}
    for p in piezas:
        d = lote[p["poster"]]
        # se escribe SIEMPRE en los dos formatos: la portada puede ir inline y las fichas no,
        # y el respaldo JPEG es lo que hace que el `<picture>` sea seguro
        escribir_bytes(os.path.join(t_dir, p["slug"] + ".jpg"), d[("jpg", 360, 50)])
        escribir_bytes(os.path.join(t_dir, p["slug"] + ".avif"), d[("avif", 360, 50)])
        escribir_bytes(os.path.join(t_dir, p["slug"] + "_mini.jpg"), d[("jpg", 152, 44)])
        escribir_bytes(os.path.join(t_dir, p["slug"] + "_mini.avif"), d[("avif", 152, 44)])
        escribir_bytes(os.path.join(og_dir, p["slug"] + ".jpg"), d[("og", 900, 68)])
        p["jpg"] = f"assets/t/{p['slug']}.jpg"
        p["avif"] = f"assets/t/{p['slug']}.avif"
        # en inline se incrusta AVIF (un tercio menos de bytes, mismo píxel): son los mismos
        # bytes que acaban de escribirse, ya no se vuelve a codificar nada
        avif_inline = d[("avif", 360, 50)] if p["destacada"] else d[("avif", 152, 44)]
        p["img"] = "data:image/avif;base64," + base64.b64encode(avif_inline).decode()
        total_inline += len(p["img"])

    modo = modo_imagenes
    if modo == "auto":
        modo = "inline" if total_inline <= LIMITE_INLINE else "archivos"
    informe["modo_imagenes"] = modo
    informe["kb_inline"] = round(total_inline / 1e3)
    if modo == "archivos":                        # el catálogo grande no inlinea
        for p in piezas:
            p["img"] = f"assets/t/{p['slug']}.jpg"

    informe["piezas"] = len(piezas)
    t = tokens(cfg, piezas, informe["textos_por_defecto"])
    t["__CARDS__"] = "\n".join(tarjeta(p, p["idx"]) for p in dest)
    t["__TIRAS__"] = "\n".join(tira(p) for p in resto)
    t["__FICHA__"] = cfg.get("ficha_img") and thumb(cfg["ficha_img"], 460, 62) or dest[0]["img"]
    for k, v in (("f916", "9x16"), ("f169", "16x9"), ("f45", "4x5"), ("f11", "1x1"), ("f23", "2x3")):
        muestra = next((p for p in piezas if p["fmt"] == v), None)
        t["{" + k + "}"] = f'<img src="{muestra["img"]}" alt="{esc(muestra["titulo"])}">' if muestra else ""

    # una hoja para las 82 páginas hijas (la portada sigue con su <style> inline)
    escribir_bytes(os.path.join(salida, ESTILO), _css(cfg).encode("utf-8"))

    html = open(PLANTILLA, encoding="utf-8").read()
    for k, v in t.items():
        html = html.replace(k, v)
    # El índice se inyecta AL FINAL, en su propio <script>: tokenizado pisaba el
    # `window.__PIEZAS__` que lee el visor y lo dejaba en blanco.
    html = html.replace("</body>", "<script>window.__PIEZAS__=" + indice(piezas) + ";</script>\n</body>")
    sobran = sorted(set(re.findall(r"__[A-Z][A-Z0-9]+__", html)) - {"__PIEZAS__"})
    if sobran:
        print("  ⚠ tokens sin reemplazar:", " ".join(sobran))

    with open(os.path.join(salida, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    # ── páginas por pieza y por colección: el SEO real ──
    # ── proyectos: el nivel que faltaba (la casa → sus proyectos → sus piezas) ──
    props = [x for x in (proyectos or []) if any(p["proyecto"] == x["slug"] for p in piezas)]
    for pr in props:
        suyas = [p for p in piezas if p["proyecto"] == pr["slug"]]
        # portada del proyecto a assets (la usa la rejilla y el og:image de su página)
        if pr.get("portada"):
            ruta = pr["portada"]
            if not os.path.isabs(ruta):
                ruta = os.path.join(pr.get("__raiz__", ""), ruta)
            escribir_og(ruta, os.path.join(salida, "assets/t", "proyecto-" + pr["slug"] + ".jpg"))
            escribir_avif(os.path.join(salida, "assets/t", "proyecto-" + pr["slug"] + ".jpg"),
                          os.path.join(salida, "assets/t", "proyecto-" + pr["slug"] + ".avif"), 360, 50)
        d = os.path.join(salida, "proyecto", pr["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(pagina_proyecto(cfg, pr, suyas))

    for i, p in enumerate(piezas):
        prev, nex = piezas[i - 1], piezas[(i + 1) % len(piezas)]
        proy = next((x for x in props if x["slug"] == p["proyecto"]), {"slug": "", "nombre": ""})
        d = os.path.join(salida, "pieza", p["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(pagina_pieza(cfg, p, prev, nex, proy))
    cats = {c: n for c, n in categorias_de(piezas)}
    informe["paginas"] = {"portada": 1, "piezas": len(piezas), "proyectos": len(props)}
    informe["proyectos"] = [{"slug": x["slug"], "nombre": x["nombre"],
                             "piezas": sum(1 for p in piezas if p["proyecto"] == x["slug"])} for x in props]
    informe["colecciones"] = [{"nombre": c, "piezas": n} for c, n in cats.items()]

    # ── robots y sitemap con URLs de verdad (el fragmento # no se indexa) ──
    dom = cfg["marca"]["dominio"]
    with open(os.path.join(salida, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: https://{dom}/sitemap.xml\n")
    hoy = HOY.isoformat()
    urls = [f"  <url><loc>https://{dom}/</loc><lastmod>{hoy}</lastmod><priority>1.0</priority></url>"]
    urls += [f'  <url><loc>https://{dom}/proyecto/{x["slug"]}/</loc><lastmod>{hoy}</lastmod><priority>0.9</priority></url>'
             for x in props]
    urls += [f'  <url><loc>https://{dom}/pieza/{p["slug"]}/</loc><lastmod>{hoy}</lastmod><priority>0.6</priority>'
             f'<video:video><video:thumbnail_loc>https://{dom}/assets/og/{p["slug"]}.jpg</video:thumbnail_loc>'
             f'<video:title>{HTML.escape(p["titulo"])}</video:title>'
             f'<video:description>{HTML.escape(p["desc"][:200])}</video:description>'
             f'<video:duration>{max(1, round(p["seg"]))}</video:duration></video:video></url>' for p in piezas]
    with open(os.path.join(salida, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
                '        xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'
                + "\n".join(urls) + "\n</urlset>\n")

    with open(os.path.join(salida, "_informe.json"), "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=1)

    return {"html": os.path.join(salida, "index.html"),
            "kb": round(os.path.getsize(os.path.join(salida, "index.html")) / 1e6, 2),
            "destacadas": len(dest), "archivo": len(resto), "total": len(piezas),
            "paginas": 1 + len(piezas) + len(props), "modo": modo}


def cargar_piezas(rutas: list) -> list:
    """Junta las piezas de todos los proyectos. Cada pieza hereda el proyecto de su carpeta
    si no lo trae escrito, así que un proyecto nuevo es una carpeta más y nada más."""
    todas = []
    for r in rutas:
        crudo = leer_json(r)
        lista = crudo.get("piezas", []) if isinstance(crudo, dict) else crudo
        raiz = os.path.dirname(os.path.abspath(r))
        heredado = os.path.basename(raiz)          # proyectos/<slug>/piezas.json
        for c in lista:
            if not c.get("proyecto"):
                c["proyecto"] = heredado
            if c.get("poster") and not os.path.isabs(c["poster"]):
                c["poster"] = os.path.join(raiz, c["poster"])
            todas.append(c)
    return todas


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera la galería de un cliente desde su marca.json y su piezas.json")
    ap.add_argument("--config", required=True, help="marca.json del cliente")
    ap.add_argument("--piezas", required=True, nargs="+", help="uno o más piezas.json (uno por proyecto)")
    ap.add_argument("--proyectos", help="proyectos.json de la casa")
    ap.add_argument("--salida", required=True, help="carpeta donde se escribe el sitio")
    ap.add_argument("--estricto", action="store_true",
                    help="un dato inválido detiene la compilación (código 2)")
    ap.add_argument("--imagenes", choices=("auto", "inline", "archivos"), default="auto",
                    help="auto: inlinea si el catálogo es chico, archivos si no")
    a = ap.parse_args()

    cfg = fundir(DEFECTOS, leer_json(a.config))
    crudas = cargar_piezas(a.piezas)
    proyectos = []
    if a.proyectos:
        crudo = leer_json(a.proyectos)
        proyectos = crudo.get("proyectos", crudo) if isinstance(crudo, dict) else crudo
        raiz_p = os.path.dirname(os.path.abspath(a.proyectos))
        for pr in proyectos:
            pr["__raiz__"] = raiz_p
            pr["__raiz__"] = raiz_p
        cfg["__proyectos__"] = proyectos
    if cfg.get("ficha_img") and not os.path.isabs(cfg["ficha_img"]):
        cfg["ficha_img"] = os.path.join(os.path.dirname(os.path.abspath(a.config)), cfg["ficha_img"])

    # sello de entradas «marca-piezas»: dos compilaciones de los mismos datos dan lo mismo,
    # y el auditor puede decir si el sitio corresponde al piezas.json que le pasaron
    sueltos = [hash_archivo(x) for x in a.piezas]          # uno por archivo de piezas
    cfg["__hash_piezas__"] = [h[:6] for h in sueltos]
    h_piezas = hashlib.sha256("".join(sorted(sueltos)).encode()).hexdigest()
    cfg["__hash__"] = hash_archivo(a.config)[:6] + "-" + h_piezas[:6]

    errores, avisos = validar(cfg, crudas)
    for av in avisos:
        print(f"  · aviso: {av}")
    if errores:
        print(f"\n  ✗ {len(errores)} errores de datos:")
        for e in errores:
            print("    -", e)
        if a.estricto:
            sys.exit(2)
        print("  (se compila igual; usá --estricto para que esto detenga la salida)\n")

    r = generar(cfg, crudas, a.salida, a.imagenes, proyectos)
    print(f"  ✓ {r['html']} · {r['kb']} MB · {r['destacadas']} destacadas + {r['archivo']} de archivo")
    print(f"  ✓ {r['paginas']} páginas · {len(proyectos)} proyectos · assets · robots · sitemap · modo {r['modo']}")


if __name__ == "__main__":
    main()
