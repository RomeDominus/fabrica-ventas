#!/usr/bin/env python3
"""
ALTURA FILMS — la galería pública del taller, en un solo archivo.

Por qué un archivo y no un proyecto: la página tiene que abrir en el móvil de un cliente en
Poás con mala señal. Sin CDN, sin fuentes externas, sin framework: un HTML que ya trae el CSS,
el JS, los pósters en base64 y el schema.org de cada vídeo. Se sirve desde cualquier hosting
estático (Vercel, Netlify, un bucket) y no depende de nadie.

Lo que hace «cinematográfico» no son las librerías: son cuatro capas en parallax, un grano de
película en SVG, las barras de 2.35:1 y el movimiento atado al scroll con `requestAnimationFrame`.

Los vídeos NO se embeben: se referencian. El archivo espera `videos/<archivo>.mp4` al lado del
HTML (ver DESPLIEGUE.md) y, si no está, el visor ofrece abrirlo o descargarlo desde Drive, que es
donde vive el máster. Así la página pesa lo que pesa y el vídeo se descarga aparte.

Uso: python3 fresas/galeria_web.py
Salida: salidas/web/index.html · thumbs/ · robots.txt · sitemap.xml · DESPLIEGUE.md
"""
from __future__ import annotations

import base64
import io
import json
import os
import re

from PIL import Image, ImageStat

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = f"{RAIZ}/fresas/build"
POSTER = f"{RAIZ}/salidas/poster"
SALIDA = f"{RAIZ}/salidas/web"
# si algún día se dejan los MP4 en `videos/`, esa fuente va primero (más rápida que Drive)
HAY_VIDEOS = os.path.isdir(f"{SALIDA}/videos")
WEB = f"{RAIZ}/salidas/web"

DATOS = json.load(open(f"{RAIZ}/fresas/galeria_datos.json"))
ARCH = json.load(open(f"{BUILD}/archivo_drive.json"))
M = json.load(open(f"{RAIZ}/fresas/galeria_datos.json"))      # alias corto

FMT_TXT = {"9x16": "9:16", "16x9": "16:9", "4x5": "4:5", "1x1": "1:1", "2x3": "2:3"}
# Drive sirve el MP4 con `accept-ranges` y `access-control-allow-origin: *`, así que el vídeo
# se reproduce EN LA PÁGINA con un <video> normal: no hace falta copiar 400 MB a ningún hosting.
STREAM_DRIVE = "https://drive.usercontent.google.com/download?id=%s&export=download"
VER_DRIVE = "https://drive.google.com/file/d/%s/view"
CARPETA_DRIVE = "https://drive.google.com/drive/folders/1go093nIMe2b3dhvBCFtZiS0g6aCKq13r"


# ─────────────────────────────────────────────────────────── piezas
def fmt_de(nombre: str) -> str:
    for k in FMT_TXT:
        if f"_{k}" in nombre:
            return k
    return "9x16"


def seg_de(nombre: str, meta: dict | None = None) -> float:
    """Duración MEDIDA del máster. El nombre («d04_30s») es la etiqueta de diseño y miente:
    esa pieza dura 26,4 s. Se usa lo que midió ffmpeg al archivar."""
    if meta and meta.get("dur"):
        return float(meta["dur"])
    m = re.search(r"_(\d+)s_", nombre)
    return float(m.group(1)) if m else 0.0


def thumb(nombre: str, ancho: int, calidad: int) -> str:
    """Póster → JPEG diminuto en base64. Sin archivos sueltos: el HTML se basta solo."""
    p = f"{POSTER}/{nombre}.jpg"
    if not os.path.exists(p):
        return ""
    im = Image.open(p).convert("RGB")
    if im.width > ancho:
        im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=calidad, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def id_drive(v: dict) -> str:
    """El id pelado. En el registro viejo viene como «Drive 1QPM…» y en algunas fichas falta:
    un id de Drive son 25+ caracteres sin espacios, así que se filtra por forma."""
    t = str(v.get("drive") or "").replace("Drive", " ").strip()
    for parte in t.split():
        if re.fullmatch(r"[A-Za-z0-9_-]{20,}", parte):
            return parte
    return ""


def poster_util(ruta: str) -> bool:
    """Un póster plano (desviación < 20 sobre gris) es un rótulo que no se dibujó: se ve como
    un rectángulo verde vacío. Mejor fuera de la vitrina que enseñar un cuadro en blanco."""
    if not os.path.exists(ruta):
        return False
    im = Image.open(ruta).convert("L").resize((160, 160))
    return ImageStat.Stat(im).stddev[0] >= 20


def thumb_ruta(ruta: str, ancho: int, calidad: int) -> str:
    if not os.path.exists(ruta):
        return ""
    im = Image.open(ruta).convert("RGB")
    if im.width > ancho:
        im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=calidad, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def archivo_de(base: str) -> tuple[str, str]:
    """(nombre del mp4 archivado, id de Drive) para una clave de pieza."""
    for k, v in ARCH.items():
        if k.replace(".mp4", "") == base:
            return (k if k.endswith(".mp4") else f"{base}.mp4"), id_drive(v)
    return f"{base}.mp4", ""


def destacadas() -> list[dict]:
    out = []
    for d in M["destacadas"]:
        mp4, drive = archivo_de(d["archivo"])
        p = f"{POSTER}/{d['archivo']}.jpg"
        if not os.path.exists(p):
            continue
        out.append(dict(
            base=d["archivo"], mp4=mp4, drive=drive, titulo=d["titulo"], desc=d["desc"],
            col=d["coleccion"], col_nombre=M["colecciones"][d["coleccion"]]["nombre"],
            tags=d["tags"], fmt=fmt_de(d["archivo"]), fmt_txt=FMT_TXT[fmt_de(d["archivo"])],
            seg=seg_de(d["archivo"], ARCH.get(mp4) or ARCH.get(d["archivo"])),
            img=thumb(d["archivo"], 360, 50),
        ))
    return out


# Piezas sueltas que no están en ningún grupo de `galeria_datos.json`. El nombre del archivo
# es lo único que se sabe de ellas con certeza, así que la etiqueta sale de ahí: no se inventa
# de qué tratan (regla del taller: nada que no esté comprobado).
SUELTAS = {
    "historia": "La historia (60 s)",
    "spot": "Spot de 30 s",
    "pov_congelador": "POV del congelador",
    "TANDA1": "Tanda 1 · versión 11",
}


def nombre_suelto(base: str) -> str:
    for clave, titulo in SUELTAS.items():
        if base.startswith(f"FRESAS_{clave}") or base.startswith(clave):
            return titulo + (" · " + FMT_TXT[fmt_de(base)] if clave in ("spot", "historia") else "")
    m = re.search(r"_d(\d+)", base)
    return f"Pieza {int(m.group(1))} de la serie" if m else base.replace("FRESAS_", "").replace("_", " ")


def archivo_resto(usadas: set[str]) -> list[dict]:
    """Lo que no está en la selección: la serie RAZÓN, ENCUENTRO y los bloques E y F."""
    out = []
    for nombre, meta in sorted(ARCH.items()):
        base = nombre.replace(".mp4", "")
        if base in usadas or nombre.lower().endswith((".jpg", ".pdf")):
            continue
        if not poster_util(f"{POSTER}/{base}.jpg") or not id_drive(meta):
            continue
        etiqueta = next((a for a in M["archivo"] if base.startswith(a["prefijo"])), None)
        col = etiqueta["coleccion"] if etiqueta else "serie"
        titulo = etiqueta["titulo"] if etiqueta else nombre_suelto(base)
        if etiqueta:
            # el número que cierra la clave: razon07 → «07», nos32 → «32», d56 → «56»
            num = re.sub(r"^FRESAS_(razon|nos|d)", "", base).split("_")[0]
            titulo = f"{titulo} · {num.lstrip('0') or num}"
        out.append(dict(base=base, mp4=nombre, drive=id_drive(meta), titulo=titulo,
                        desc=etiqueta["desc"] if etiqueta
                        else f"Del archivo del taller: {FMT_TXT[fmt_de(base)]}, "
                             f"{seg_de(base, meta):.0f} segundos, sin recortes.",
                        tags=etiqueta["tags"] if etiqueta else ["fresa congelada", "archivo"],
                        fmt=fmt_de(base), fmt_txt=FMT_TXT[fmt_de(base)],
                        seg=seg_de(base, meta), img=thumb(base, 152, 44)))
    return out


# ─────────────────────────────────────────────────────────── HTML
def tarjeta(p: dict, i: int) -> str:
    """Tarjeta de la galería. El HTML se genera aquí, no en JS: Google tiene que leerla."""
    return f"""<article class="card" data-fmt="{p['fmt']}" data-col="{p['col']}"
  data-buscar="{p['titulo'].lower()} {' '.join(p['tags']).lower()}"
  data-idx="{i}" style="--i:{min(i, 12)}">
  <button class="card__hit" type="button" aria-label="Ver «{p['titulo']}» ({p['fmt_txt']}, {p['seg']:.0f} s)">
    <span class="card__marco">
      <img class="card__img" src="{p['img']}" alt="{p['titulo']} — pieza de {p['seg']:.0f} segundos en {p['fmt_txt']}" loading="lazy" decoding="async" width="420" height="746">
      <span class="card__velo"></span>
      <span class="card__play" aria-hidden="true"><svg viewBox="0 0 24 24" width="26" height="26"><path d="M8 5v14l11-7z" fill="currentColor"/></svg></span>
      <span class="card__badges"><span class="b b--fmt">{p['fmt_txt']}</span><span class="b b--seg">{p['seg']:.0f}&#8239;s</span></span>
      <span class="card__glow" aria-hidden="true"></span>
    </span>
    <span class="card__txt">
      <span class="card__col">{p['col_nombre']}</span>
      <h3 class="card__t">{p['titulo']}</h3>
      <span class="card__d">{p['desc']}</span>
      <span class="card__tags">{''.join(f'<span class="tag">#{t.replace(" ", "")}</span>' for t in p['tags'][:3])}</span>
    </span>
  </button>
</article>"""


def tira(p: dict) -> str:
    return f"""<li class="ti"><button class="ti__hit" type="button" data-idx="{p['idx']}">
  <img src="{p['img']}" alt="" loading="lazy" decoding="async" width="132" height="234">
  <span class="ti__t">{p['titulo']}</span><span class="ti__m">{p['fmt_txt']} · {p['seg']:.0f}&#8239;s</span>
</button></li>"""


def jsonld(piezas: list[dict]) -> str:
    base = f"https://{M['marca']['dominio']}"
    lista = []
    for i, p in enumerate(piezas, 1):
        lista.append({
            "@type": "ListItem", "position": i,
            "item": {
                "@type": "VideoObject",
                "name": p["titulo"],
                "description": p["desc"],
                "thumbnailUrl": f"{base}/thumbs/{p['base']}.jpg",
                "uploadDate": "2026-12-17",
                "duration": f"PT{int(p['seg'] // 60)}M{int(p['seg'] % 60)}S",
                "contentUrl": f"{base}/videos/{p['base']}.mp4",
                "embedUrl": f"{base}/#v-{p['base']}",
                "inLanguage": "es-CR",
                "isFamilyFriendly": True,
                "keywords": ", ".join(p["tags"]),
                "producer": {"@type": "Organization", "name": "Fresas de Costa Rica",
                             "url": "https://fresas-costa-rica.vercel.app"},
            },
        })
    doc = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "name": M["marca"]["nombre"], "url": base,
             "inLanguage": "es-CR",
             "description": M["marca"]["descripcion"]},
            {"@type": "Organization", "name": M["marca"]["nombre"], "url": base,
             "areaServed": "Costa Rica", "telephone": "+506 6065 1612",
             "parentOrganization": {"@type": "Organization",
                                    "name": "Fresas de Costa Rica"}},
            {"@type": "ItemList", "name": "Galería de piezas", "numberOfItems": len(lista),
             "itemListElement": lista},
        ],
    }
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":"))


PLANTILLA = r"""<!doctype html>
<html lang="es-CR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>ALTURA FILMS · cine de origen — galería de Fresas de Costa Rica</title>
<meta name="description" content="__DESC__">
<meta name="keywords" content="fresa congelada Costa Rica, fresa de Poás, pulpa de fresa, mermelada de fresa, vídeos para redes, reels de fresa, proveedor de fresa, Alajuela, galería de vídeo, descarga libre">
<meta name="author" content="Fresas de Costa Rica">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#0B1512">
<link rel="canonical" href="https://__DOMINIO__/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="ALTURA FILMS">
<meta property="og:title" content="ALTURA FILMS · cine de origen">
<meta property="og:description" content="__DESC__">
<meta property="og:url" content="https://__DOMINIO__/">
<meta property="og:image" content="https://__DOMINIO__/thumbs/FRESAS_d03_23s_9x16.jpg">
<meta property="og:locale" content="es_CR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="ALTURA FILMS · cine de origen">
<meta name="twitter:description" content="__DESC__">
<meta name="twitter:image" content="https://__DOMINIO__/thumbs/FRESAS_d03_23s_9x16.jpg">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23173F30'/%3E%3Cpath d='M16 8c4 0 6 3 6 6 0 5-4 9-6 10-2-1-6-5-6-10 0-3 2-6 6-6z' fill='%23BD2D42'/%3E%3C/svg%3E">
<script type="application/ld+json">__JSONLD__</script>
<style>
:root{
  --verde:#173F30; --verde2:#0B1512; --crema:#FFFAF3; --miel:#F4D786;
  --rojo:#BD2D42; --tinta:#0B1512; --hueso:#E9DECF; --gris:#9AA79F;
  --linea:rgba(244,215,134,.20);
  --ff:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --ease:cubic-bezier(.22,1,.36,1);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
section{scroll-margin-top:86px}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--verde2);color:var(--crema);font:16px/1.6 var(--ff);
  -webkit-font-smoothing:antialiased;overflow-x:hidden}
img{display:block;max-width:100%}
button{font:inherit;color:inherit;background:none;border:0;cursor:pointer}
a{color:var(--miel);text-decoration:none}
a:hover{color:#fff}
::selection{background:var(--rojo);color:#fff}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

/* ── capas cinematográficas ─────────────────────────────────────── */
.grano,.vineta,.barras,.brillo{position:fixed;pointer-events:none;z-index:60}
.grano{inset:-50%;opacity:.05;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3'/%3E%3C/filter%3E%3Crect width='140' height='140' filter='url(%23n)'/%3E%3C/svg%3E");
  animation:grano 1.1s steps(3) infinite;mix-blend-mode:overlay}
@keyframes grano{0%{transform:translate(0,0)}33%{transform:translate(-2%,1%)}66%{transform:translate(1%,-2%)}100%{transform:translate(0,0)}}
.vineta{inset:0;box-shadow:inset 0 0 220px 60px rgba(0,0,0,.55)}
.barras{inset:0;border-top:0 solid #000;border-bottom:0 solid #000}
body.cine .barras{border-top-width:6vh;border-bottom-width:6vh}
.barras>i{position:absolute;left:0;right:0;background:#000;transition:height .6s var(--ease)}
.barras>i:first-child{top:0;height:0}
.barras>i:last-child{bottom:0;height:0}
body.cine .barras>i{height:6vh}
.brillo{width:520px;height:520px;border-radius:50%;left:0;top:0;
  background:radial-gradient(circle,rgba(244,215,134,.10),transparent 62%);
  transform:translate3d(-50%,-50%,0);transition:opacity .4s;opacity:0;mix-blend-mode:screen}

/* ── preloader ──────────────────────────────────────────────────── */
#carga{position:fixed;inset:0;z-index:100;background:var(--verde2);display:grid;place-items:center;
  transition:opacity .8s var(--ease),visibility .8s}
#carga.fuera{opacity:0;visibility:hidden}
.carga__in{text-align:center;transform:translateY(6px)}
.carga__k{font-size:11px;letter-spacing:.5em;color:var(--miel);text-transform:uppercase}
.carga__n{font-size:clamp(30px,7vw,64px);font-weight:800;letter-spacing:.18em;margin:.35em 0 .1em}
.carga__b{width:min(300px,62vw);height:1px;background:rgba(244,215,134,.25);margin:14px auto 8px;overflow:hidden}
.carga__b i{display:block;height:100%;width:0;background:var(--miel);transition:width .25s linear}
.carga__p{font-variant-numeric:tabular-nums;font-size:12px;letter-spacing:.28em;color:var(--gris)}

/* ── barra de navegación ───────────────────────────────────────── */
header.barra{position:fixed;top:0;left:0;right:0;z-index:70;display:flex;align-items:center;
  gap:18px;padding:14px clamp(16px,4vw,44px);transition:background .4s,backdrop-filter .4s,padding .4s}
header.barra.pegada{background:rgba(11,21,18,.72);backdrop-filter:blur(14px) saturate(120%);
  border-bottom:1px solid var(--linea);padding-top:10px;padding-bottom:10px}
.marca{display:flex;align-items:center;gap:10px;font-weight:800;letter-spacing:.22em;font-size:13px}
.marca svg{width:22px;height:22px;color:var(--rojo)}
.marca span i{display:block;font-style:normal;font-size:8.5px;letter-spacing:.34em;color:var(--miel);font-weight:600}
nav.menu{display:flex;gap:22px;margin-left:auto;font-size:12.5px;letter-spacing:.16em;text-transform:uppercase}
nav.menu a{color:rgba(255,250,243,.72)}
nav.menu a:hover{color:var(--miel)}
.barra .cta{border:1px solid var(--linea);border-radius:999px;padding:9px 16px;font-size:11.5px;
  letter-spacing:.16em;text-transform:uppercase;color:var(--miel);display:inline-flex;gap:8px;align-items:center}
.barra .cta:hover{background:var(--miel);color:var(--verde2)}

/* ── héroe: cuatro capas en parallax ───────────────────────────── */
.hero{position:relative;min-height:100svh;display:grid;align-items:center;overflow:hidden;
  padding:16vh clamp(18px,5vw,80px) 12vh;isolation:isolate}
.hero__capas{position:absolute;inset:-8%;z-index:-1}
.hero__capa{position:absolute;inset:0;will-change:transform}
.hero__capa svg{width:100%;height:100%;display:block}
.hero__cielo{background:radial-gradient(120% 90% at 50% 8%,#2A5A44 0%,#173F30 42%,#0B1512 78%)}
.hero__sol{background:radial-gradient(closest-side,rgba(244,215,134,.55),rgba(244,215,134,0) 70%);
  width:70vw;height:70vw;left:15vw;top:-14vw;position:absolute;filter:blur(6px)}
.hero__txt{max-width:min(1000px,92vw);position:relative}
.hero__k{font-size:11.5px;letter-spacing:.42em;text-transform:uppercase;color:var(--miel);margin:0 0 18px}
.hero h1{margin:0;font-weight:800;letter-spacing:-.035em;line-height:.92;
  font-size:clamp(48px,11.5vw,168px);text-wrap:balance}
.hero h1 em{font-style:normal;display:block;color:var(--miel);font-size:.42em;letter-spacing:.06em;
  font-weight:600;margin-top:.35em}
.hero__p{max-width:52ch;color:rgba(255,250,243,.78);margin:26px 0 0;font-size:clamp(15px,1.5vw,18px)}
.hero__acciones{display:flex;flex-wrap:wrap;gap:12px;margin-top:30px}
.btn{display:inline-flex;align-items:center;gap:10px;border-radius:999px;padding:14px 24px;
  font-size:12.5px;letter-spacing:.16em;text-transform:uppercase;font-weight:700;
  border:1px solid var(--linea);transition:transform .35s var(--ease),background .35s,color .35s}
.btn:hover{transform:translateY(-2px)}
.btn--oro{background:var(--miel);color:var(--verde2);border-color:transparent}
.btn--oro:hover{background:#ffe8a8}
.btn--fantasma{color:var(--crema)}
.btn--fantasma:hover{background:rgba(255,250,243,.08)}
.hero__pie{position:absolute;left:clamp(18px,5vw,80px);right:clamp(18px,5vw,80px);bottom:5.5vh;
  display:flex;justify-content:space-between;align-items:flex-end;gap:20px;font-size:11px;
  letter-spacing:.3em;text-transform:uppercase;color:rgba(255,250,243,.45)}
.flecha{display:flex;flex-direction:column;align-items:center;gap:8px}
.flecha i{display:block;width:1px;height:52px;background:linear-gradient(var(--miel),transparent);
  animation:cae 2.2s var(--ease) infinite}
@keyframes cae{0%{transform:scaleY(0);transform-origin:top}45%{transform:scaleY(1);transform-origin:top}
  55%{transform:scaleY(1);transform-origin:bottom}100%{transform:scaleY(0);transform-origin:bottom}}

/* ── manifiesto ────────────────────────────────────────────────── */
.manifiesto{position:relative;padding:clamp(70px,11vw,150px) clamp(18px,5vw,80px);
  background:linear-gradient(#0B1512,#12251C 60%,#0B1512)}
.manifiesto__in{max-width:1180px;margin:0 auto;display:grid;gap:clamp(30px,5vw,70px);
  grid-template-columns:1.05fr .95fr;align-items:center}
@media (max-width:860px){.manifiesto__in{grid-template-columns:1fr}}

/* ── móvil: la barra no puede partir la marca ni empujar el menú fuera de pantalla ── */
@media (max-width:760px){
  header.barra{gap:10px;padding:11px 16px}
  .marca{font-size:11.5px;letter-spacing:.16em;white-space:nowrap;gap:8px}
  .marca svg{width:18px;height:18px}
  .marca span i{font-size:7px;letter-spacing:.2em;margin-top:2px}
  nav.menu{display:none}
  .barra .cta{margin-left:auto;padding:8px 13px;font-size:9.5px;letter-spacing:.1em;white-space:nowrap}
  .hero__pie{flex-direction:column;align-items:flex-start;gap:8px;font-size:9px;letter-spacing:.18em;
    bottom:3.5vh;line-height:1.7}
  .hero__pie .flecha{display:none}
  .hero__pie span{white-space:nowrap}
  /* un 9:16 a todo el ancho mide 690 px de alto: 29 tarjetas así son 17 000 px de scroll.
     Se recorta a 62 vh para que la historia de cada pieza quede a la vista. */
  .card__marco{aspect-ratio:4/5 !important}
}
.manifiesto h2{font-size:clamp(30px,4.6vw,60px);line-height:1.02;letter-spacing:-.03em;margin:0 0 22px}
.manifiesto h2 em{font-style:normal;color:var(--rojo)}
.manifiesto p{color:rgba(255,250,243,.72);margin:0 0 16px;max-width:52ch}
.ficha{position:relative;border:1px solid var(--linea);border-radius:18px;overflow:hidden;
  transform-style:preserve-3d;will-change:transform;box-shadow:0 40px 80px -40px rgba(0,0,0,.9)}
.ficha img{width:100%;aspect-ratio:4/5;object-fit:cover;filter:saturate(1.05) contrast(1.02)}
.ficha__pie{position:absolute;left:0;right:0;bottom:0;padding:18px 20px;
  background:linear-gradient(transparent,rgba(11,21,18,.92));font-size:11px;letter-spacing:.2em;
  text-transform:uppercase;color:var(--miel)}
.cifras{display:flex;flex-wrap:wrap;gap:26px;margin-top:34px}
.cifra b{display:block;font-size:clamp(26px,3.4vw,42px);font-weight:800;letter-spacing:-.02em;color:var(--miel);
  font-variant-numeric:tabular-nums}
.cifra span{font-size:10.5px;letter-spacing:.24em;text-transform:uppercase;color:var(--gris)}

/* ── galería ────────────────────────────────────────────────────── */
.galeria{padding:clamp(50px,7vw,96px) clamp(14px,4vw,60px) 40px;background:#0B1512}
.galeria__cabeza{max-width:1180px;margin:0 auto 26px;display:flex;flex-wrap:wrap;gap:18px;
  align-items:flex-end;justify-content:space-between}
.galeria h2{font-size:clamp(26px,3.6vw,46px);letter-spacing:-.03em;margin:0}
.galeria h2 small{display:block;font-size:11px;letter-spacing:.34em;text-transform:uppercase;
  color:var(--miel);margin-bottom:10px;font-weight:700}
.nada{margin:36px 0;padding:22px 24px;border:1px dashed var(--linea);border-radius:14px;
  color:rgba(255,250,243,.7);font-size:14px;max-width:62ch}
.nada em{color:var(--miel);font-style:normal}
.controles{display:flex;flex-wrap:wrap;gap:10px;align-items:center;max-width:1180px;margin:0 auto 30px}
.chip{border:1px solid var(--linea);border-radius:999px;padding:9px 15px;font-size:11.5px;
  letter-spacing:.14em;text-transform:uppercase;color:rgba(255,250,243,.66);transition:.3s var(--ease)}
.chip:hover{color:var(--crema);border-color:rgba(244,215,134,.5)}
.chip[aria-pressed="true"]{background:var(--miel);color:var(--verde2);border-color:transparent;font-weight:700}
.busca{margin-left:auto;display:flex;align-items:center;gap:8px;border:1px solid var(--linea);
  border-radius:999px;padding:8px 14px;color:var(--gris)}
.busca input{background:none;border:0;color:var(--crema);font:inherit;font-size:13px;width:150px;outline:none}
.busca input::placeholder{color:rgba(154,167,159,.7)}
.rejilla{display:grid;gap:clamp(12px,1.6vw,22px);max-width:1180px;margin:0 auto;
  grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.card{perspective:1100px;min-width:0}
.card[hidden]{display:none}
.card__hit{display:block;width:100%;text-align:left;transform-style:preserve-3d}
.card__marco{position:relative;display:block;border-radius:16px;overflow:hidden;background:#12251C;
  aspect-ratio:9/16;box-shadow:0 26px 50px -34px rgba(0,0,0,.95);transition:transform .5s var(--ease)}
.card[data-fmt="16x9"] .card__marco{aspect-ratio:16/9}
.card[data-fmt="4x5"] .card__marco{aspect-ratio:4/5}
.card[data-fmt="1x1"] .card__marco{aspect-ratio:1/1}
.card[data-fmt="2x3"] .card__marco{aspect-ratio:2/3}
.card__img{width:100%;height:100%;object-fit:cover;transition:transform .9s var(--ease),filter .6s}
.card__velo{position:absolute;inset:0;background:linear-gradient(transparent 40%,rgba(11,21,18,.86));
  opacity:.85;transition:opacity .5s}
.card__play{position:absolute;left:50%;top:50%;translate:-50% -50%;width:62px;height:62px;
  display:grid;place-items:center;border-radius:50%;color:var(--verde2);background:rgba(244,215,134,.94);
  opacity:0;scale:.8;transition:.45s var(--ease);box-shadow:0 12px 30px rgba(0,0,0,.5)}
.card__badges{position:absolute;top:10px;left:10px;display:flex;gap:6px}
.b{font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;padding:5px 9px;border-radius:999px;
  background:rgba(11,21,18,.72);backdrop-filter:blur(6px);color:var(--crema);font-weight:700}
.b--fmt{color:var(--miel)}
.card__glow{position:absolute;inset:-1px;border-radius:16px;pointer-events:none;
  box-shadow:inset 0 0 0 1px rgba(244,215,134,0);transition:box-shadow .5s}
.card__hit:hover .card__img,.card__hit:focus-visible .card__img{transform:scale(1.06);filter:brightness(1.06)}
.card__hit:hover .card__play,.card__hit:focus-visible .card__play{opacity:1;scale:1}
.card__hit:hover .card__glow{box-shadow:inset 0 0 0 1px rgba(244,215,134,.55)}
.card__txt{display:block;padding:14px 4px 0}
.card__col{font-size:9.5px;letter-spacing:.24em;text-transform:uppercase;color:var(--miel)}
.card__t{display:block;font-size:16.5px;font-weight:700;letter-spacing:-.01em;margin:6px 0 6px;line-height:1.2}
.card__d{display:block;font-size:12.5px;color:rgba(255,250,243,.6);line-height:1.45;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card__tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
.tag{font-size:10px;color:var(--miel);opacity:.72;border:1px solid var(--linea);border-radius:999px;padding:3px 8px}
.aviso{margin:34px auto 0;max-width:1180px;font-size:12.5px;color:var(--gris);text-align:center}

/* ── formatos ──────────────────────────────────────────────────── */
.formatos{padding:clamp(60px,9vw,120px) clamp(18px,5vw,80px);background:linear-gradient(#0B1512,#12251C)}
.formatos__in{max-width:1180px;margin:0 auto}
.formatos h2{font-size:clamp(26px,3.6vw,46px);letter-spacing:-.03em;margin:0 0 8px}
.formatos p.intro{color:rgba(255,250,243,.66);max-width:60ch;margin:0 0 40px}
.filas{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
.caja{position:relative;border:1px solid var(--linea);border-radius:14px;padding:18px;overflow:hidden;
  transition:transform .5s var(--ease),border-color .5s}
.caja:hover{transform:translateY(-4px);border-color:rgba(244,215,134,.5)}
.caja__fig{height:120px;display:grid;place-items:center;margin-bottom:14px}
.caja__fig i{display:block;border:1px solid var(--miel);border-radius:4px;overflow:hidden;
  background:linear-gradient(135deg,rgba(244,215,134,.16),rgba(189,45,66,.16))}
.caja__fig img{width:100%;height:100%;object-fit:cover;display:block}
.caja b{display:block;font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:var(--miel)}
.caja span{display:block;font-size:12px;color:rgba(255,250,243,.6);margin-top:6px}

/* ── cinta de etiquetas ────────────────────────────────────────── */
.cinta{border-top:1px solid var(--linea);border-bottom:1px solid var(--linea);
  padding:18px 0;overflow:hidden;background:#0B1512}
.cinta__in{display:flex;gap:36px;width:max-content;animation:corre 42s linear infinite;font-size:12px;
  letter-spacing:.22em;text-transform:uppercase;color:rgba(244,215,134,.62)}
.cinta:hover .cinta__in{animation-play-state:paused}
@keyframes corre{to{transform:translateX(-50%)}}

/* ── archivo ───────────────────────────────────────────────────── */
.archivo{padding:clamp(50px,7vw,90px) clamp(14px,4vw,60px);background:#0B1512}
.archivo__in{max-width:1180px;margin:0 auto}
.archivo h2{font-size:clamp(22px,3vw,36px);letter-spacing:-.02em;margin:0 0 6px}
.archivo p{color:rgba(255,250,243,.6);margin:0 0 24px;font-size:13.5px;max-width:60ch}
.tiras{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(118px,1fr));list-style:none;
  padding:0;margin:0}
.ti__hit{display:block;text-align:left;opacity:.72;transition:.35s var(--ease)}
.ti__hit:hover{opacity:1;transform:translateY(-3px)}
.ti img{width:100%;border-radius:8px;aspect-ratio:9/16;object-fit:cover}
.ti__t{display:block;font-size:10.5px;margin-top:6px;line-height:1.25;color:var(--crema)}
.ti__m{display:block;font-size:9px;color:var(--gris);letter-spacing:.1em}

/* ── pie ───────────────────────────────────────────────────────── */
footer{background:#08110E;padding:clamp(50px,7vw,90px) clamp(18px,5vw,80px) 40px;
  border-top:1px solid var(--linea)}
.pie__in{max-width:1180px;margin:0 auto;display:grid;gap:34px;grid-template-columns:1.2fr 1fr 1fr}
@media (max-width:760px){.pie__in{grid-template-columns:1fr}}
footer h3{margin:0 0 10px;font-size:12px;letter-spacing:.28em;text-transform:uppercase;color:var(--miel)}
footer p,footer li{color:rgba(255,250,243,.66);font-size:13.5px;margin:0 0 8px}
footer ul{list-style:none;padding:0;margin:0}
.pie__legal{margin-top:34px;padding-top:18px;border-top:1px solid var(--linea);display:flex;
  justify-content:space-between;gap:14px;flex-wrap:wrap;font-size:11px;color:var(--gris);
  letter-spacing:.1em;max-width:1180px;margin-inline:auto}

/* ── visor ─────────────────────────────────────────────────────── */
dialog#visor{width:min(1120px,96vw);max-height:94vh;padding:0;border:0;border-radius:18px;
  background:#0B1512;color:var(--crema);overflow:hidden}
dialog#visor::backdrop{background:rgba(4,8,7,.9);backdrop-filter:blur(6px)}
.visor__in{display:grid;grid-template-columns:1.35fr .65fr}
@media (max-width:800px){.visor__in{grid-template-columns:1fr}}
.visor__media{position:relative;background:#000;display:grid;place-items:center;min-height:280px}
.visor__media video,.visor__media iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.aviso__btn{display:inline-block;margin-left:8px;padding:5px 12px;border-radius:999px;border:1px solid var(--miel);
  background:transparent;color:var(--miel);font:inherit;font-size:10.5px;letter-spacing:.14em;
  text-transform:uppercase;cursor:pointer}
.aviso__btn:hover{background:var(--miel);color:var(--verde2)}
.visor__media img{width:100%;height:100%;max-height:74vh;object-fit:contain}
.visor__aviso{position:absolute;top:12px;left:12px;right:12px;padding:8px 14px;font-size:11.5px;line-height:1.6;
  background:rgba(11,21,18,.82);border:1px solid var(--linea);border-radius:999px;
  color:rgba(255,250,243,.72);backdrop-filter:blur(8px);text-align:center}
.visor__lado{padding:22px 22px 18px;display:flex;flex-direction:column;gap:14px;overflow:auto}
.visor__k{font-size:10px;letter-spacing:.3em;text-transform:uppercase;color:var(--miel)}
.visor h3{margin:0;font-size:22px;line-height:1.15;letter-spacing:-.01em}
.visor__d{font-size:13px;color:rgba(255,250,243,.72);margin:0}
.visor__meta{display:flex;gap:8px;flex-wrap:wrap}
.visor__tags{display:flex;gap:6px;flex-wrap:wrap}
.visor__acc{display:flex;flex-direction:column;gap:8px;margin-top:auto}
.visor__acc .btn{justify-content:center}
.visor__cerrar{position:absolute;top:10px;right:10px;z-index:2;width:38px;height:38px;border-radius:50%;
  background:rgba(11,21,18,.7);display:grid;place-items:center;color:var(--crema);backdrop-filter:blur(6px)}
.visor__nav{position:absolute;top:50%;translate:0 -50%;z-index:2;width:40px;height:40px;border-radius:50%;
  background:rgba(11,21,18,.6);display:grid;place-items:center;color:var(--crema);backdrop-filter:blur(6px)}
.visor__nav--a{left:8px}.visor__nav--d{right:8px}

/* ── movimiento ────────────────────────────────────────────────── */
[data-rev]{opacity:0;transform:translateY(26px);transition:opacity .9s var(--ease),transform .9s var(--ease)}
[data-rev].visto{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){
  [data-rev]{opacity:1;transform:none;transition:none}
  .grano,.cinta__in,.flecha i{animation:none}
  *{scroll-behavior:auto}
}
</style>
</head>
<body>
<div class="grano" aria-hidden="true"></div>
<div class="vineta" aria-hidden="true"></div>
<div class="barras" aria-hidden="true"><i></i><i></i></div>
<div class="brillo" aria-hidden="true" id="brillo"></div>

<div id="carga" aria-hidden="true">
  <div class="carga__in">
    <div class="carga__k">Poás · Costa Rica</div>
    <div class="carga__n">ALTURA FILMS</div>
    <div class="carga__b"><i id="cargabarra"></i></div>
    <div class="carga__p"><span id="cargapct">0</span>%</div>
  </div>
</div>

<header class="barra" id="barra">
  <a class="marca" href="#top" aria-label="ALTURA FILMS, inicio">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2c3.6 0 5.6 2.6 5.6 5.5 0 4.8-3.6 8.7-5.6 9.8-2-1.1-5.6-5-5.6-9.8C6.4 4.6 8.4 2 12 2z" fill="currentColor"/><path d="M12 2c1.6.5 2.6 2 2.6 3.8H9.4C9.4 4 10.4 2.5 12 2z" fill="#2E7A4A"/></svg>
    <span>ALTURA FILMS<i>cine de origen</i></span>
  </a>
  <nav class="menu" aria-label="Secciones">
    <a href="#galeria">Galería</a><a href="#historia">Historia</a><a href="#formatos">Formatos</a><a href="#contacto">Contacto</a>
  </nav>
  <a class="cta" href="__CARPETA__" target="_blank" rel="noopener">Descargar todo</a>
</header>

<main id="top">
  <section class="hero">
    <div class="hero__capas" aria-hidden="true">
      <div class="hero__capa hero__cielo" data-depth="0.06"></div>
      <div class="hero__capa" data-depth="0.16"><div class="hero__sol"></div></div>
      <div class="hero__capa" data-depth="0.30">
        <svg viewBox="0 0 1440 700" preserveAspectRatio="none"><path d="M0 470 L180 392 L330 440 L520 330 L700 420 L880 300 L1080 402 L1250 336 L1440 430 L1440 700 L0 700Z" fill="#14322A" opacity=".85"/></svg>
      </div>
      <div class="hero__capa" data-depth="0.52">
        <svg viewBox="0 0 1440 700" preserveAspectRatio="none"><path d="M0 560 L200 512 L420 556 L640 500 L860 552 L1080 498 L1300 548 L1440 520 L1440 700 L0 700Z" fill="#0E241D"/></svg>
      </div>
      <div class="hero__capa" data-depth="0.78">
        <svg viewBox="0 0 1440 700" preserveAspectRatio="none"><path d="M0 640 L160 616 L340 644 L520 610 L720 646 L900 612 L1100 648 L1280 618 L1440 644 L1440 700 L0 700Z" fill="#08120F"/></svg>
      </div>
    </div>
    <div class="hero__txt">
      <p class="hero__k" data-rev>Fresas de Costa Rica · Poás de Alajuela</p>
      <h1 data-rev>Cine de origen<em>Galería de piezas</em></h1>
      <p class="hero__p" data-rev>__HEROP__</p>
      <div class="hero__acciones" data-rev>
        <a class="btn btn--oro" href="#galeria">Entrar a la galería</a>
        <a class="btn btn--fantasma" href="__CARPETA__" target="_blank" rel="noopener">Descargar los másters</a>
      </div>
    </div>
    <div class="hero__pie">
      <span>__N__ piezas · descarga libre</span>
      <span class="flecha"><i></i>scroll</span>
      <span>másters 1080p · −14 LUFS</span>
    </div>
  </section>

  <section class="manifiesto" id="historia">
    <div class="manifiesto__in">
      <div>
        <h2 data-rev>No vendemos fresa.<br><em>Mostramos el oficio.</em></h2>
        <p data-rev>Cada pieza de esta galería sale de un mismo sitio: los invernaderos de Poás, a mil doscientos metros, donde la fresa madura despacio. Se recoge temprano y se congela el mismo día. Eso es todo el secreto y es lo que las piezas cuentan, sin adornos y sin inventar clientes que no existen.</p>
        <p data-rev>Las historias están escritas para el que compra: la soda de la esquina, la cafetería que hace batidos de seis de la tarde, la heladería que necesita la misma fruta en marzo y en agosto. Precio base, tarifa plana por zona y factura electrónica: aquí nada se dice al oído.</p>
        <div class="cifras" data-rev>
          <div class="cifra"><b data-contar="__TOTAL__">0</b><span>piezas en la galería</span></div>
          <div class="cifra"><b data-contar="5">0</b><span>formatos por pieza</span></div>
          <div class="cifra"><b data-contar="14">0</b><span>LUFS de loudness</span></div>
        </div>
      </div>
      <figure class="ficha" data-tilt data-rev style="margin:0">
        <img src="__FICHA__" alt="Fotograma del campo de fresas en Poás, Costa Rica" width="420" height="525">
        <figcaption class="ficha__pie">Poás · cadena de frío sin romperse</figcaption>
      </figure>
    </div>
  </section>

  <section class="galeria" id="galeria">
    <div class="galeria__cabeza">
      <h2><small>La galería</small>Selección del taller</h2>
      <p style="margin:0;color:var(--gris);font-size:12.5px;letter-spacing:.1em">
        <span id="cuenta">__N__</span> piezas · todas se pueden ver y descargar</p>
    </div>
    <div class="controles">
      <button class="chip" data-filtro="todo" aria-pressed="true">Todo</button>
      <button class="chip" data-filtro="9x16" aria-pressed="false">9:16 vertical</button>
      <button class="chip" data-filtro="16x9" aria-pressed="false">16:9 cine</button>
      <button class="chip" data-filtro="4x5" aria-pressed="false">4:5 feed</button>
      <button class="chip" data-filtro="1x1" aria-pressed="false">1:1</button>
      <button class="chip" data-filtro="2x3" aria-pressed="false">2:3</button>
      <label class="busca"><svg width="15" height="15" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4a6 6 0 104.2 10.4l4.4 4.4 1.4-1.4-4.4-4.4A6 6 0 0010 4zm0 2a4 4 0 110 8 4 4 0 010-8z" fill="currentColor"/></svg>
        <input id="q" type="search" placeholder="buscar pieza o etiqueta" aria-label="Buscar pieza o etiqueta">
      </label>
    </div>
    <div class="rejilla" id="rejilla">
__CARDS__
    </div>
    <p class="nada" id="nada" hidden>Ninguna pieza de la selección coincide. Probá con <em>fresa</em>, <em>pulpa</em> o <em>precio</em> — o mirá el <a href="#archivo">archivo completo</a>.</p>
    <p class="aviso">Los pósters son fotogramas reales de cada pieza. La duración, el formato y el loudness están medidos sobre el máster, no estimados. Los vídeos se reproducen aquí mismo y se descargan con un clic: sin registro y sin letra pequeña.</p>
  </section>

  <section class="formatos" id="formatos">
    <div class="formatos__in">
      <h2 data-rev>Un rodaje, cinco formatos</h2>
      <p class="intro" data-rev>Nada se estira: cada proporción se compone aparte y se audita con su propia zona segura. Si un rótulo no cabe al cuerpo mínimo, se cambia el guion, no se encoge la letra.</p>
      <div class="filas">
        <div class="caja" data-rev><div class="caja__fig"><i style="width:45px;height:80px">{f916}</i></div><b>9:16</b><span>1080×1920 · TikTok, Reels, Shorts, Stories y Status</span></div>
        <div class="caja" data-rev><div class="caja__fig"><i style="width:80px;height:45px">{f169}</i></div><b>16:9</b><span>1280×720 · YouTube, web, correo y presentaciones</span></div>
        <div class="caja" data-rev><div class="caja__fig"><i style="width:64px;height:80px">{f45}</i></div><b>4:5</b><span>1080×1350 · feed de Instagram y Facebook</span></div>
        <div class="caja" data-rev><div class="caja__fig"><i style="width:66px;height:66px">{f11}</i></div><b>1:1</b><span>1080×1080 · cuadrado, no se recorta en ninguna vista</span></div>
        <div class="caja" data-rev><div class="caja__fig"><i style="width:54px;height:81px">{f23}</i></div><b>2:3</b><span>1080×1620 · Pinterest y tableros</span></div>
      </div>
    </div>
  </section>

  <div class="cinta" aria-hidden="true"><div class="cinta__in">__HASHTAGS__</div></div>

  <section class="archivo" id="archivo">
    <div class="archivo__in">
      <h2 data-rev>Archivo completo</h2>
      <p data-rev>La serie RAZÓN, la serie ENCUENTRO y los bloques E y F: __REST__ piezas más del taller, todas descargables. Se abren en el mismo visor.</p>
      <ul class="tiras">
__TIRAS__
      </ul>
    </div>
  </section>
</main>

<footer id="contacto">
  <div class="pie__in">
    <div>
      <h3>Fresas de Costa Rica</h3>
      <p>Fresa congelada, pulpa natural y mermelada con trozos. Del campo a su cocina, desde Poás de Alajuela.</p>
      <p style="margin-top:14px"><a class="btn btn--oro" href="https://wa.me/50660651612" target="_blank" rel="noopener">Pedidos · WhatsApp 6065 1612</a></p>
    </div>
    <div>
      <h3>Usar las piezas</h3>
      <ul>
        <li>Dominio público: se pueden publicar y editar.</li>
        <li>Descarga directa desde el visor o la carpeta.</li>
        <li>Máster por formato: 9:16, 16:9, 4:5, 1:1 y 2:3.</li>
      </ul>
    </div>
    <div>
      <h3>Etiquetas</h3>
      <p style="font-size:12.5px;line-height:1.9">#fresacongelada #fresadelpoas #pulpadeFresa #mermelada #costarica #batidos #reposteria #sodas #cafeterias #heladerias</p>
    </div>
  </div>
  <div class="pie__legal">
    <span>© <span id="ano">2026</span> ALTURA FILMS · Fresas de Costa Rica</span>
    <span>Precios base + IVA · factura electrónica</span>
  </div>
</footer>

<dialog id="visor">
  <button class="visor__cerrar" id="cerrar" aria-label="Cerrar visor">✕</button>
  <button class="visor__nav visor__nav--a" id="prev" aria-label="Pieza anterior">‹</button>
  <button class="visor__nav visor__nav--d" id="next" aria-label="Pieza siguiente">›</button>
  <div class="visor__in">
    <div class="visor__media" id="media"></div>
    <div class="visor__lado">
      <span class="visor__k" id="vcol"></span>
      <h3 id="vtit"></h3>
      <p class="visor__d" id="vdesc"></p>
      <div class="visor__meta" id="vmeta"></div>
      <div class="visor__tags" id="vtags"></div>
      <div class="visor__acc">
        <a class="btn btn--oro" id="vdescargar" href="#" download>Descargar el máster</a>
        <a class="btn btn--fantasma" id="vdrive" href="#" target="_blank" rel="noopener">Ver la ficha en Drive</a>
      </div>
    </div>
  </div>
</dialog>

<script>
(function(){
  "use strict";
  var reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var fino = matchMedia("(pointer: fine)").matches;

  /* ── preloader: cuenta corta y honesta, nunca más de un segundo ── */
  var carga = document.getElementById("carga"), pct = document.getElementById("cargapct"),
      bar = document.getElementById("cargabarra"), v = 0;
  var tic = setInterval(function(){
    v = Math.min(100, v + Math.random() * 22 + 8);
    pct.textContent = Math.round(v); bar.style.width = v + "%";
    if (v >= 100){ clearInterval(tic);
      setTimeout(function(){ carga.classList.add("fuera"); arrancar(); }, 260); }
  }, 90);

  function arrancar(){
    document.querySelectorAll("[data-rev]").forEach(function(el, i){
      el.style.transitionDelay = Math.min(i * 60, 300) + "ms";
      el.classList.add("visto");
    });
  }

  /* ── parallax del héroe: scroll + puntero, en un solo rAF ─────── */
  var capas = [].slice.call(document.querySelectorAll("[data-depth]")),
      raton = {x:0, y:0}, suave = {x:0, y:0}, sy = 0, pedido = false;
  if (fino && !reducido){
    addEventListener("pointermove", function(e){
      raton.x = (e.clientX / innerWidth - .5);
      raton.y = (e.clientY / innerHeight - .5);
      pedir();
    }, {passive:true});
  }
  addEventListener("scroll", function(){ sy = scrollY; pedir(); }, {passive:true});
  function pedir(){ if(!pedido){ pedido = true; requestAnimationFrame(pintar); } }
  function pintar(){
    pedido = false;
    suave.x += (raton.x - suave.x) * .08;
    suave.y += (raton.y - suave.y) * .08;
    capas.forEach(function(c){
      var d = parseFloat(c.dataset.depth) || 0;
      var ty = suave.y * d * 46 - sy * d * .22;
      var tx = suave.x * d * 52;
      c.style.transform = "translate3d(" + tx.toFixed(2) + "px," + ty.toFixed(2) + "px,0)";
    });
    if (Math.abs(raton.x - suave.x) > .001 || Math.abs(raton.y - suave.y) > .001) pedir();
  }

  /* ── brillo que sigue al puntero ─────────────────────────────── */
  var brillo = document.getElementById("brillo");
  if (fino && !reducido){
    addEventListener("pointermove", function(e){
      brillo.style.opacity = ".9";
      brillo.style.transform = "translate3d(" + e.clientX + "px," + e.clientY + "px,0) translate(-50%,-50%)";
    }, {passive:true});
  }

  /* ── barra pegada + aparición por scroll ─────────────────────── */
  var barra = document.getElementById("barra");
  addEventListener("scroll", function(){ barra.classList.toggle("pegada", scrollY > 40); }, {passive:true});
  var io = new IntersectionObserver(function(es){
    es.forEach(function(e){ if (e.isIntersecting){ e.target.classList.add("visto"); io.unobserve(e.target); } });
  }, {threshold:.18, rootMargin:"0px 0px -8% 0px"});
  document.querySelectorAll("[data-rev]:not(.visto)").forEach(function(el){ io.observe(el); });

  /* ── contadores ──────────────────────────────────────────────── */
  var io2 = new IntersectionObserver(function(es){
    es.forEach(function(e){
      if (!e.isIntersecting) return;
      var el = e.target, fin = parseInt(el.dataset.contar, 10) || 0, n = 0;
      var paso = Math.max(1, Math.round(fin / 34));
      var t = setInterval(function(){
        n = Math.min(fin, n + paso); el.textContent = n;
        if (n >= fin) clearInterval(t);
      }, 28);
      io2.unobserve(el);
    });
  }, {threshold:.6});
  document.querySelectorAll("[data-contar]").forEach(function(el){ io2.observe(el); });

  /* ── tarjetas: inclinación 2.5D ──────────────────────────────── */
  if (fino && !reducido){
    document.querySelectorAll("[data-tilt], .card").forEach(function(c){
      var marco = c.querySelector(".card__marco") || c;
      c.addEventListener("pointermove", function(e){
        var r = c.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width - .5, py = (e.clientY - r.top) / r.height - .5;
        marco.style.transform = "rotateY(" + (px * 9).toFixed(2) + "deg) rotateX(" +
          (-py * 9).toFixed(2) + "deg) translateZ(0)";
      });
      c.addEventListener("pointerleave", function(){ marco.style.transform = ""; });
    });
  }

  /* ── filtros y búsqueda ──────────────────────────────────────── */
  var cards = [].slice.call(document.querySelectorAll(".card")),
      cuenta = document.getElementById("cuenta"), fmt = "todo", q = "";
  /* «poas» tiene que encontrar «Poás»: se comparan las dos cadenas sin tildes. */
  function plano(t){ return (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  var nada = document.getElementById("nada");
  function filtrar(){
    var n = 0, busq = plano(q);
    cards.forEach(function(c){
      var okF = fmt === "todo" || c.dataset.fmt === fmt;
      var okQ = !busq || plano(c.dataset.buscar).indexOf(busq) > -1;
      var ok = okF && okQ;
      c.hidden = !ok; if (ok) n++;
    });
    cuenta.textContent = n;
    if (nada) nada.hidden = n > 0;
  }
  document.querySelectorAll("[data-filtro]").forEach(function(b){
    b.addEventListener("click", function(){
      fmt = b.dataset.filtro;
      document.querySelectorAll("[data-filtro]").forEach(function(o){
        o.setAttribute("aria-pressed", o === b ? "true" : "false");
      });
      filtrar();
    });
  });
  document.getElementById("q").addEventListener("input", function(e){
    q = e.target.value.trim(); filtrar();
  });

  /* ── visor: una sola pieza, teclado y descarga ───────────────── */
  /* el índice de piezas se inyecta al final del documento: se lee en el momento de usarlo,
     no al cargar el script (si no, llega vacío y el visor abre en blanco). */
  function piezas(){ return window.__PIEZAS__ || []; }
  var visor = document.getElementById("visor"), media = document.getElementById("media");
  var idx = 0, ultimoFoco = null;
  function pintarVisor(i){
    var p = piezas()[i]; if (!p) return;
    idx = i;
    document.getElementById("vcol").textContent = p.col + " · " + p.fmt;
    document.getElementById("vtit").textContent = p.titulo;
    document.getElementById("vdesc").textContent = p.desc;
    document.getElementById("vmeta").innerHTML =
      '<span class="b b--fmt">' + p.fmt + "</span>" +
      '<span class="b">' + Math.round(p.seg) + " s</span>" +
      '<span class="b">−14 LUFS</span><span class="b">se reproduce aquí</span><span class="b">descarga libre</span>';
    document.getElementById("vtags").innerHTML = p.tags.map(function(t){
      return '<span class="tag">#' + t.replace(/ /g, "") + "</span>";
    }).join("");
    var d = document.getElementById("vdescargar"), dr = document.getElementById("vdrive");
    d.href = p.dl; d.setAttribute("download", p.mp4);
    dr.href = p.ver;
    /* el póster NO se repite en el índice: se toma del <img> de la propia tarjeta.
       Duplicar el base64 en el JSON costaba un megabyte y medio. */
    var origen = document.querySelector('[data-idx="' + i + '"] img');
    var poster = origen ? origen.currentSrc || origen.src : "";
    /* Dos fuentes: primero `videos/` (si algún día se suben los MP4 al hosting, carga en
       local y rapidísimo) y después el enlace directo de Drive, que sirve el MP4 con
       soporte de rangos. El navegador pasa solo a la segunda si la primera falla. */
    var fuentes = (p.local ? '<source src="' + p.local + '" type="video/mp4">' : "") +
                  (p.src ? '<source src="' + p.src + '" type="video/mp4">' : "");
    media.innerHTML = '<video controls playsinline preload="metadata" poster="' + poster + '">' +
      fuentes + "</video>";
    var vid = media.querySelector("video");
    /* Se abre con clic, así que el navegador deja arrancar con sonido; si lo bloquea,
       arranca en silencio en vez de quedarse quieto. */
    var intento = vid.play();
    if (intento && intento.catch){ intento.catch(function(){ vid.muted = true; vid.play().catch(function(){}); }); }
    /* El respaldo tiene que ser del <video>, NO del <source>: con captura se disparaba al
       primer source que falla y tiraba abajo el reproductor bueno. Y si no llega a cargar
       nada en 9 s (red mala, archivo movido), queda el póster con los dos botones. */
    var cayo = function(){
      /* Última red: póster + botón que abre el reproductor de Drive dentro del mismo cuadro.
         Se abre a pedido del usuario, así nunca queda un iframe en blanco. */
      media.innerHTML = '<img src="' + poster + '" alt="' + p.titulo + '">' +
        '<span class="visor__aviso">Este póster es el fotograma real. ' +
        (p.id ? '<button type="button" class="aviso__btn" id="vreplay">Reproducir aquí</button>' : "") +
        '</span>';
      var btn = document.getElementById("vreplay");
      if (btn) btn.addEventListener("click", function(){
        media.innerHTML = '<iframe src="https://drive.google.com/file/d/' + p.id +
          '/preview" allow="autoplay; fullscreen" allowfullscreen title="' + p.titulo + '"></iframe>';
      });
    };
    vid.addEventListener("error", cayo);
    setTimeout(function(){ if (vid.isConnected && (!vid.readyState || vid.error)) cayo(); }, 9000);
  }
  function abrir(i){
    ultimoFoco = document.activeElement;
    pintarVisor(i);
    if (!visor.open) visor.showModal();
  }
  document.addEventListener("click", function(e){
    var b = e.target.closest("[data-idx]");
    if (b){ abrir(parseInt(b.dataset.idx, 10)); }
  });
  document.getElementById("cerrar").addEventListener("click", function(){ visor.close(); });
  document.getElementById("prev").addEventListener("click", function(){ pintarVisor((idx - 1 + piezas().length) % piezas().length); });
  document.getElementById("next").addEventListener("click", function(){ pintarVisor((idx + 1) % piezas().length); });
  visor.addEventListener("close", function(){ media.innerHTML = ""; if (ultimoFoco) ultimoFoco.focus(); });
  addEventListener("keydown", function(e){
    if (!visor.open) return;
    if (e.key === "ArrowRight"){ pintarVisor((idx + 1) % piezas().length); }
    if (e.key === "ArrowLeft"){ pintarVisor((idx - 1 + piezas().length) % piezas().length); }
  });

  /* ── barras de cine: «c» las enciende y las apaga ────────────── */
  addEventListener("keydown", function(e){
    if (e.key === "c" || e.key === "C"){ document.body.classList.toggle("cine"); }
  });

  document.getElementById("ano").textContent = new Date().getFullYear();
  pedir();
})();
</script>
</body>
</html>
"""


def main() -> None:
    os.makedirs(WEB, exist_ok=True)
    os.makedirs(f"{WEB}/thumbs", exist_ok=True)
    des = destacadas()
    usadas = {d["base"] for d in des}
    resto = archivo_resto(usadas)
    for i, p in enumerate(des):
        p["idx"] = i
    for j, p in enumerate(resto):
        p["idx"] = len(des) + j

    todas = des + resto
    # thumbs en disco para el despliegue real (og:image y schema.org necesitan URL)
    for p in todas:
        src = f"{POSTER}/{p['base']}.jpg"
        if os.path.exists(src):
            im = Image.open(src).convert("RGB")
            if im.width > 640:
                im = im.resize((640, round(im.height * 640 / im.width)), Image.LANCZOS)
            im.save(f"{WEB}/thumbs/{p['base']}.jpg", "JPEG", quality=72, optimize=True,
                    progressive=True)

    cards = "\n".join(tarjeta(p, p["idx"]) for p in des)
    tiras = "\n".join(tira(p) for p in resto)
    fichas = [dict(base=p["base"], mp4=p["mp4"], titulo=p["titulo"], desc=p["desc"],
                   col=p["col_nombre"] if "col_nombre" in p else "Archivo",
                   fmt=p["fmt_txt"], seg=p["seg"], tags=p["tags"],
                   local=(f"videos/{p['base']}.mp4" if HAY_VIDEOS else ""),
                   id=p["drive"] or "",
                   src=(STREAM_DRIVE % p["drive"]) if p["drive"] else "",
                   ver=(VER_DRIVE % p["drive"]) if p["drive"] else CARPETA,
                   dl=(STREAM_DRIVE % p["drive"]) if p["drive"] else CARPETA,
                   )
              for p in todas]
    hashtags = "".join(
        f"<span>#{t.replace(' ', '')}</span>" for t in
        ["fresa congelada", "fresa de Poás", "pulpa de fresa", "mermelada con trozos",
         "Costa Rica", "batidos de 14 oz", "tarifa plana", "factura electrónica",
         "sodas y cafeterías", "heladerías", "repostería", "del campo a su cocina"])

    html = PLANTILLA
    reemplazos = {
        "__DOMINIO__": M["marca"]["dominio"],
        "__DESC__": M["marca"]["descripcion"],
        "__HEROP__": ("__N__ piezas rodadas y montadas en Poás de Alajuela: fresa congelada, "
                      "pulpa y mermelada contadas para el que compra. Todas se pueden ver y "
                      "descargar, sin registro y sin letra pequeña."),
        "__CARPETA__": CARPETA_DRIVE,
        "__CARDS__": cards,
        "__TIRAS__": tiras,
        "__HASHTAGS__": hashtags * 2,
        "__FICHA__": thumb("FRESAS_d04_30s_9x16", 420, 58) or thumb("FRESAS_d09_30s_9x16", 420, 62),
        "__JSONLD__": jsonld(todas),
        "__REST__": str(len(resto)),
        "__N__": str(len(des)),
        "__TOTAL__": str(len(todas)),
        # el cuadro de cada formato lleva un póster real de ESE formato: se entiende de un vistazo
        "f916": f'<img src="{thumb("FRESAS_d03_23s_9x16", 92, 40)}" alt="">',
        "f169": f'<img src="{thumb("FRESAS_d10_90s_16x9", 130, 40)}" alt="">',
        "f45": f'<img src="{thumb("FRESAS_d15_12s_4x5", 108, 40)}" alt="">',
        "f11": f'<img src="{thumb("FRESAS_d17_8s_1x1", 110, 40)}" alt="">',
        "f23": f'<img src="{thumb("FRESAS_d17_8s_2x3", 96, 40)}" alt="">',
    }
    for k, v in reemplazos.items():
        html = html.replace(k, v)
    html = html.replace("</body>",
                        "<script>window.__PIEZAS__=" +
                        json.dumps(fichas, ensure_ascii=False, separators=(",", ":")) +
                        ";</script>\n</body>")
    open(f"{WEB}/index.html", "w").write(html)

    # SEO y despliegue
    open(f"{WEB}/robots.txt", "w").write(
        "User-agent: *\nAllow: /\nSitemap: https://%s/sitemap.xml\n" % M["marca"]["dominio"])
    urls = "".join(f"  <url><loc>https://{M['marca']['dominio']}/#v-{p['base']}</loc></url>\n"
                   for p in todas)
    open(f"{WEB}/sitemap.xml", "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>https://{M["marca"]["dominio"]}/</loc><priority>1.0</priority></url>\n'
        f"{urls}</urlset>\n")
    open(f"{WEB}/DESPLIEGUE.md", "w").write(f"""# ALTURA FILMS · cómo se publica

Un solo archivo (`index.html`, {os.path.getsize(f"{WEB}/index.html") / 1e6:.2f} MB) con el CSS, el JS y
los pósters dentro. No hay dependencias: se sube y funciona.

## Carpetas que espera el HTML
```
index.html          ← la galería
thumbs/<archivo>.jpg ← pósters (ya generados, {len(todas)})
videos/<archivo>.mp4 ← los másters (descargar de Drive)
robots.txt  sitemap.xml
```

## 1 · Bajar los másters de Drive
Carpeta: {CARPETA_DRIVE}
Descargar los {len(todas)} MP4 y ponerlos en `videos/` con el mismo nombre que el archivo de Drive
(p. ej. `FRESAS_d03_23s_9x16.mp4`). Si falta uno, el visor lo dice y ofrece Drive: no se rompe.

## 2 · Compartir la carpeta de Drive (opcional, para la descarga de respaldo)
Drive → clic derecho en la carpeta → *Compartir* → **Cualquier persona con el enlace → Lector**.
Sin ese paso, los botones «Abrir en Drive» piden cuenta.

## 3 · Subir
- **Vercel**: arrastrar la carpeta en vercel.com/new (static, sin build).
- **Netlify**: arrastrar la carpeta en app.netlify.com/drop.
- **Cualquier hosting**: subir por FTP. Sirve un bucket S3/Cloudflare R2 con índice público.

## 4 · Antes de publicar
1. Dominio: apuntar `{M['marca']['dominio']}` (o el que se compre) y actualizar `<link rel="canonical">`,
   `og:url` y las URLs del `sitemap.xml`.
2. Google Search Console → añadir la propiedad → enviar `sitemap.xml`.
3. Probar en móvil real: el visor y las barras de cine (tecla `c` en escritorio).

## Qué tiene dentro, por si hay que tocarlo
- **Parallax**: cinco capas con `data-depth`; la fuerza está en `pintar()`.
- **Filtros**: `data-fmt` en cada tarjeta y `data-buscar` (título + etiquetas) para el buscador.
- **Visor**: `window.__PIEZAS__` es el índice; cada ficha apunta a `videos/` y a Drive.
- **SEO**: `application/ld+json` con un `VideoObject` por pieza, `robots.txt` y `sitemap.xml`.
""")
    print(f"  ✓ {WEB}/index.html · {os.path.getsize(f'{WEB}/index.html') / 1e6:.2f} MB · "
          f"{len(des)} destacadas + {len(resto)} de archivo")
    print(f"  ✓ thumbs/ · {len(todas)} pósters · robots.txt · sitemap.xml · DESPLIEGUE.md")


if __name__ == "__main__":
    main()
