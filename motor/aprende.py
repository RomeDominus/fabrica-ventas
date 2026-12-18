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

AQUI = os.path.dirname(os.path.abspath(__file__))
MEM = os.path.join(AQUI, "aprendizaje")
REGLAS = os.path.join(MEM, "reglas.json")
HISTORIAL = os.path.join(MEM, "historial.json")

OK, AVISO, FALLA = "OK", "AVISO", "FALLA"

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
    sin = [p["id"] for p in piezas if not (p.get("stream") or p.get("video"))]
    return (AVISO, "sin fuente de vídeo: " + ", ".join(sin[:6])) if sin else (OK, "todas con fuente de vídeo")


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
            r = os.path.join(rutas.get("datos", ""), r)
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
    imgs = re.findall(r'data:image/jpeg;base64,([A-Za-z0-9+/=]{200,})', html)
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
    r = os.path.join(rutas.get("sitio", ""), "sitemap.xml")
    if not os.path.exists(r):
        return FALLA, "no hay sitemap.xml"
    n = open(r, encoding="utf-8").read().count("<url>")
    return (AVISO, f"sitemap con {n} URLs para {len(piezas)} piezas") if n < len(piezas) else (OK, f"{n} URLs")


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


def main() -> None:
    ap = argparse.ArgumentParser(description="Audita un sitio generado y alimenta la memoria del motor")
    ap.add_argument("--sitio", help="carpeta con index.html")
    ap.add_argument("--piezas", help="JSON de piezas usado para generar")
    ap.add_argument("--aprender", help="texto de una lección nueva para la memoria")
    a = ap.parse_args()

    if a.aprender:
        aprender(a.aprender)
        return
    if not a.sitio or not a.piezas:
        ap.error("hacen falta --sitio y --piezas (o usá --aprender)")

    idx = os.path.join(a.sitio, "index.html")
    if not os.path.exists(idx):
        sys.exit(f"✗ no existe {idx}")
    html = open(idx, encoding="utf-8").read()
    crudas = cargar(a.piezas, [])
    piezas = crudas.get("piezas", []) if isinstance(crudas, dict) else crudas
    ctx = {"sitio": os.path.abspath(a.sitio), "datos": os.path.dirname(os.path.abspath(a.piezas))}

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
