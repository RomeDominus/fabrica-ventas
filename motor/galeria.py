#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Galeria web cinematografica — motor del kit.

No sabe de ninguna marca: todo lo que aparece en la pagina entra por dos archivos
(marca.json y piezas.json). El mismo comando sirve para cualquier cliente o producto.

Un solo comando convierte un JSON de marca y un JSON de piezas en un sitio
completo: `index.html` autocontenido (posters en base64, cero dependencias),
`robots.txt`, `sitemap.xml` y la carpeta `thumbs/`.

    python3 galeria.py --config config/marca.json \
                           --piezas datos/piezas.json \
                           --salida sitio/

El porque de cada decision esta en CEREBRO_MAESTRO.md; aqui solo se aplica.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys

from PIL import Image, ImageStat

AQUI = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.join(AQUI, "plantilla.html")

FMT_TXT = {"9x16": "9:16", "16x9": "16:9", "4x5": "4:5", "1x1": "1:1", "2x3": "2:3"}
ANCHOS = {"9x16": 420, "16x9": 420, "4x5": 400, "1x1": 360, "2x3": 300}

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


# ───────────────────────────────────────────────────── imágenes
def thumb(ruta: str, ancho: int, calidad: int = 50) -> str:
    """JPEG en base64. Se recorta a lo ancho pedido y se comprime: 82 posters
    dentro del HTML tienen que pesar menos de 1,5 MB en total."""
    if not ruta or not os.path.exists(ruta):
        return ""
    im = Image.open(ruta).convert("RGB")
    if im.width > ancho:
        im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=calidad, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def poster_util(ruta: str, piso: float = 20.0) -> bool:
    """Un poster plano (desviación < 20 sobre gris) es un rótulo que no se dibujó:
    se ve como un rectángulo vacío. Mejor fuera de la vitrina que un cuadro en blanco."""
    if not ruta or not os.path.exists(ruta):
        return False
    im = Image.open(ruta).convert("L").resize((160, 160))
    return ImageStat.Stat(im).stddev[0] >= piso


# ───────────────────────────────────────────────────── piezas
def normalizar(p: dict) -> dict:
    fmt = (p.get("formato") or "9x16").replace(":", "x").replace("/", "x")
    if fmt not in FMT_TXT:
        fmt = "9x16"
    return {
        "id": p.get("id") or "",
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
        "descarga": p.get("descarga") or p.get("stream") or "",
        "ficha": p.get("ficha") or "",
        "destacada": bool(p.get("destacada", True)),
    }


def tarjeta(p: dict, i: int) -> str:
    buscar = " ".join([p["titulo"], p["desc"], p["cola"], " ".join(p["tags"])]).lower()
    ancho = ANCHOS.get(p["fmt"], 420)
    alto = round(ancho * (1920 / 1080)) if p["fmt"] in ("9x16", "4x5", "2x3") else ancho
    return f"""<article class="card" data-fmt="{p['fmt']}" data-cola="{p['cola']}" data-buscar="{buscar}" data-idx="{i}" style="--i:{min(i, 12)}">
  <button class="card__hit" type="button" aria-label="Abrir {p['titulo']}">
    <span class="card__marco">
      <img class="card__img" src="{p['img']}" alt="{p['titulo']} — pieza de {p['seg']:.0f} segundos en {p['fmt_txt']}" loading="lazy" decoding="async" width="{ancho}" height="{alto}">
      <span class="card__b"><span class="b b--fmt">{p['fmt_txt']}</span><span class="b">{p['seg']:.0f}&#8239;s</span></span>
      <span class="card__play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="currentColor"/></svg></span>
    </span>
    <span class="card__cuerpo">
      <span class="card__cola">{p['cola']}</span>
      <span class="card__t">{p['titulo']}</span>
      <span class="card__d">{p['desc']}</span>
      <span class="card__tags">{''.join(f'<span class="tag">#{t.replace(" ", "")}</span>' for t in p['tags'][:4])}</span>
    </span>
  </button>
</article>"""


def tira(p: dict) -> str:
    return f"""<li class="ti"><button class="ti__hit" type="button" data-idx="{p['idx']}">
  <img src="{p['img']}" alt="" loading="lazy" decoding="async" width="152" height="270">
  <span class="ti__t">{p['titulo']}</span><span class="ti__m">{p['fmt_txt']} · {p['seg']:.0f}&#8239;s</span>
</button></li>"""


def indice(piezas: list[dict]) -> str:
    ligero = [{
        "base": p["id"], "mp4": (p["video"].split("/")[-1] or p["id"]),
        "titulo": p["titulo"], "desc": p["desc"], "col": p["cola"], "fmt": p["fmt_txt"],
        "seg": p["seg"], "tags": p["tags"], "local": p["video"], "src": p["stream"],
        "id": p["id_drive"], "ver": p["ficha"], "dl": p["descarga"],
    } for p in piezas]
    return json.dumps(ligero, ensure_ascii=False, separators=(",", ":"))


def jsonld(piezas: list[dict], m: dict) -> str:
    base = "https://" + m["marca"]["dominio"]
    items = []
    for p in piezas:
        items.append({
            "@type": "VideoObject",
            "name": p["titulo"],
            "description": p["desc"] or p["titulo"],
            "thumbnailUrl": [f"{base}/thumbs/{p['id']}.jpg"],
            "uploadDate": p.get("fecha") or "2026-01-01",
            "duration": "PT" + str(max(1, round(p["seg"]))) + "S",
            "inLanguage": m["marca"]["locale"],
            "isFamilyFriendly": True,
            "contentUrl": p["stream"] or p["video"],
            "embedUrl": p["ficha"] or (base + "/#v-" + p["id"]),
            "keywords": ", ".join(p["tags"]),
            "publisher": {"@type": "Organization", "name": m["marca"]["nombre"]},
        })
    grafo = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "name": m["marca"]["nombre"], "url": base,
             "inLanguage": m["marca"]["locale"], "description": m["marca"]["descripcion"]},
            {"@type": "Organization", "name": m["marca"]["nombre"], "url": base},
            {"@type": "ItemList", "name": "Piezas de video", "itemListElement":
                [{"@type": "ListItem", "position": i + 1, "item": it} for i, it in enumerate(items)]},
        ],
    }
    return json.dumps(grafo, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ───────────────────────────────────────────────────── ensamblado
def tokens(m: dict, piezas: list[dict]) -> dict:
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
    return {
        "__DOMINIO__": m["marca"]["dominio"],
        "__DESC__": m["marca"]["descripcion"],
        "{{MARCA}}": m["marca"]["nombre"],
        "{{CLAIM}}": m["marca"]["claim"],
        "{{SECTOR}}": m["marca"]["sector"],
        "{{KEYWORDS}}": m["marca"]["keywords"],
        "{{AUTOR}}": m["marca"]["autor"],
        "{{LOCALE}}": m["marca"]["locale"],
        "{{LOCALE_OG}}": m["marca"]["locale_og"],
        "{{C_VERDE}}": c["verde"], "{{C_FONDO}}": c["fondo"], "{{C_CREMA}}": c["crema"],
        "{{C_ACENTO}}": c["acento"], "{{C_ALERTA}}": c["alerta"], "{{C_HUESO}}": c["hueso"],
        "{{C_GRIS}}": c["gris"], "{{C_LINEA}}": c["linea"],
        "{{LOGO}}": m.get("logo_svg") or (
            '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="3" '
            'fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 9l5 3-5 3z" fill="currentColor"/></svg>'),
        "{{FAVICON}}": m.get("favicon") or (
            "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
            "%3Crect width='32' height='32' rx='8' fill='%230B1512'/%3E%3Cpath d='M13 9l10 7-10 7z' fill='%23F4D786'/%3E%3C/svg%3E"),
        "{{OGIMG}}": "https://" + m["marca"]["dominio"] + "/thumbs/" + (dest[0]["id"] if dest else "poster") + ".jpg",
        "{{LUGAR_CORTO}}": m["lugar"]["corto"],
        "{{KICKER}}": t.get("kicker", f"{m['marca']['sector']} · {m['lugar']['largo']}"),
        "{{H1}}": t.get("h1", m["marca"]["claim"]),
        "{{H1EM}}": t.get("h1em", "Galería de piezas"),
        "__HEROP__": t.get("hero_p", m["marca"]["descripcion"]),
        "{{CTA2}}": t.get("cta2", "Ver todas las piezas"),
        "{{PIE_TXT}}": t.get("pie_txt", "másters por formato"),
        "{{MANIF_H2}}": t.get("manif_h2", "Lo que hacemos.<br><em>Y cómo se ve.</em>"),
        "{{MANIF_P1}}": t.get("manif_p1", ""),
        "{{MANIF_P2}}": t.get("manif_p2", ""),
        "{{CIFRA1_TXT}}": t.get("cifra1", "piezas en la galería"),
        "{{CIFRA2_TXT}}": t.get("cifra2", "formatos por pieza"),
        "{{CIFRA3_TXT}}": t.get("cifra3", "piezas descargables"),
        "{{FICHA_ALT}}": t.get("ficha_alt", "Fotograma de una de las piezas"),
        "{{FICHA_PIE}}": t.get("ficha_pie", m["lugar"]["largo"]),
        "{{GAL_KICKER}}": t.get("gal_kicker", "La galería"),
        "{{GAL_TIT}}": t.get("gal_tit", "Selección"),
        "{{GAL_NOTA}}": t.get("gal_nota", "piezas · todas se pueden ver y descargar"),
        "{{VACIO}}": t.get("vacio", "Ninguna pieza coincide con la búsqueda. Probá con otra palabra o mirá el archivo completo."),
        "{{AVISO}}": t.get("aviso", "Los pósters son fotogramas reales de cada pieza. La duración y el formato están medidos sobre el máster, no estimados."),
        "{{FMT_TIT}}": t.get("fmt_tit", "Un rodaje, cinco formatos"),
        "{{FMT_INTRO}}": t.get("fmt_intro", "Cada proporción se compone aparte y se audita con su propia zona segura: nada se estira."),
        "{{ARCH_TIT}}": t.get("arch_tit", "Archivo completo"),
        "{{ARCH_INTRO}}": t.get("arch_intro", "piezas más del taller, todas descargables. Se abren en el mismo visor."),
        "{{PIE_DESC}}": t.get("pie_desc", m["marca"]["descripcion"]),
        "{{WA_URL}}": k.get("whatsapp_url") or "#contacto",
        "{{WA_TXT}}": k.get("whatsapp_texto") or "Escribinos",
        "{{PIE_USO}}": "\n        ".join(f"<li>{x}</li>" for x in uso),
        "{{PIE_TAGS_TIT}}": t.get("pie_tags_tit", "Etiquetas"),
        "{{HASHTAGS_PIE}}": " ".join(hashtags),
        "{{LEGAL}}": t.get("legal", ""),
        "{{BTN_DESC}}": t.get("btn_desc", "Descargar el máster"),
        "{{BTN_FICHA}}": t.get("btn_ficha", "Ver la ficha"),
        "__CARPETA__": k.get("carpeta") or "#galeria",
        "__JSONLD__": jsonld(piezas, m),
        "__N__": str(len(dest)),
        "__TOTAL__": str(len(piezas)),
        "__REST__": str(len(resto)),
        "__HASHTAGS__": "".join(f"<span>{h}</span>" for h in hashtags) * 2,

    }


def generar(cfg: dict, piezas_crudas: list[dict], salida: str) -> dict:
    os.makedirs(salida, exist_ok=True)
    os.makedirs(os.path.join(salida, "thumbs"), exist_ok=True)

    piezas = []
    for crudo in piezas_crudas:
        p = normalizar(crudo)
        ancho = 360 if p["destacada"] else 152
        calidad = 50 if p["destacada"] else 44
        if not poster_util(p["poster"]):
            print(f"  · fuera: {p['id']} (póster ausente o plano)")
            continue
        p["img"] = thumb(p["poster"], ancho, calidad)
        p["img_og"] = thumb(p["poster"], 240, 55)
        # el id de la carpeta de Drive se usa para el reproductor de respaldo
        m = re.search(r"(?:id=)?([A-Za-z0-9_-]{25,})", p["stream"] or "")
        p["id_drive"] = m.group(1) if m else ""
        piezas.append(p)

    for i, p in enumerate(piezas):
        p["idx"] = i

    dest = [p for p in piezas if p["destacada"]]
    resto = [p for p in piezas if not p["destacada"]]
    if not dest:
        sys.exit("✗ no quedó ninguna pieza destacada con póster válido")

    for p in dest:
        with open(os.path.join(salida, "thumbs", p["id"] + ".jpg"), "wb") as f:
            f.write(base64.b64decode(p["img_og"].split(",", 1)[1]))

    t = tokens(cfg, piezas)
    t["__CARDS__"] = "\n".join(tarjeta(p, p["idx"]) for p in dest)
    t["__TIRAS__"] = "\n".join(tira(p) for p in resto)
    t["__FICHA__"] = cfg.get("ficha_img") and thumb(cfg["ficha_img"], 460, 62) or dest[0]["img"]
    for k, v in (("f916", "9x16"), ("f169", "16x9"), ("f45", "4x5"), ("f11", "1x1"), ("f23", "2x3")):
        muestra = next((p for p in piezas if p["fmt"] == v), None)
        t["{" + k + "}"] = f'<img src="{muestra["img"]}" alt="">' if muestra else ""

    html = open(PLANTILLA, encoding="utf-8").read()
    for k, v in t.items():
        html = html.replace(k, v)
    # El índice de piezas se inyecta AL FINAL, en su propio <script>. Si se reemplazara como
    # token, también pisaría el `window.__PIEZAS__` que lee el visor y lo dejaría en blanco.
    html = html.replace("</body>", "<script>window.__PIEZAS__=" + indice(piezas) + ";</script>\n</body>")
    sobran = sorted(set(re.findall(r"\{\{[A-Z0-9_]+\}\}|__[A-Z]+__|\{[a-z0-9]+\}", html)) - {"__PIEZAS__"})
    if sobran:
        print("  ⚠ tokens sin reemplazar:", " ".join(sobran))

    destino = os.path.join(salida, "index.html")
    with open(destino, "w", encoding="utf-8") as f:
        f.write(html)

    dom = cfg["marca"]["dominio"]
    with open(os.path.join(salida, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: https://{dom}/sitemap.xml\n")
    urls = "".join(f"  <url><loc>https://{dom}/#v-{p['id']}</loc></url>\n" for p in piezas)
    with open(os.path.join(salida, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                f'  <url><loc>https://{dom}/</loc><priority>1.0</priority></url>\n{urls}</urlset>\n')

    return {"html": destino, "kb": round(os.path.getsize(destino) / 1e6, 2),
            "destacadas": len(dest), "archivo": len(resto), "total": len(piezas)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera la galería de un cliente desde su marca.json y su piezas.json")
    ap.add_argument("--config", required=True, help="marca.json del cliente")
    ap.add_argument("--piezas", required=True, help="piezas.json del cliente")
    ap.add_argument("--salida", required=True, help="carpeta donde se escribe el sitio")
    a = ap.parse_args()

    cfg = fundir(DEFECTOS, leer_json(a.config))
    crudas = leer_json(a.piezas)
    if isinstance(crudas, dict):
        crudas = crudas.get("piezas", [])
    # las rutas de póster son relativas a la carpeta del JSON de piezas
    raiz = os.path.dirname(os.path.abspath(a.piezas))
    for c in crudas:
        if c.get("poster") and not os.path.isabs(c["poster"]):
            c["poster"] = os.path.join(raiz, c["poster"])
    if cfg.get("ficha_img") and not os.path.isabs(cfg["ficha_img"]):
        cfg["ficha_img"] = os.path.join(os.path.dirname(os.path.abspath(a.config)), cfg["ficha_img"])

    r = generar(cfg, crudas, a.salida)
    print(f"  ✓ {r['html']} · {r['kb']} MB · {r['destacadas']} destacadas + {r['archivo']} de archivo")
    print(f"  ✓ thumbs/ · robots.txt · sitemap.xml · {r['total']} piezas")


if __name__ == "__main__":
    main()
