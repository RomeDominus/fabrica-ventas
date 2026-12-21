#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""alta.py — dar de alta un proyecto en la casa.

Sumar un proyecto no se hace editando el motor: se hace pidiendo seis datos y una carpeta de
pósters. Este comando hace las dos mitades de ese trámite:

    # 1. crear el esqueleto (carpeta, piezas.json vacío y la línea en proyectos.json)
    python3 motor/alta.py nuevo <slug> --nombre "Nombre del proyecto" \
        [--lugar "Ciudad"] [--anio 2026] [--whatsapp 0000 0000] [--resumen "una línea"]

    # 2. saber exactamente qué falta para publicar (esto es lo que se le pide al cliente)
    python3 motor/alta.py revisar <slug>

`revisar` no opina: corre el mismo `validar()` que usa la compilación, así que la lista que
imprime es la lista de datos que hay que pedir. Si dice «listo para compilar», compila.

También sirve para cualquier proyecto ya cargado: `python3 motor/alta.py revisar fresas`.

    # 3. ¿los enlaces de vídeo responden y a qué ancho de banda? (necesita red)
    python3 motor/alta.py ancho fresas

`ancho` pide un solo byte de cada `stream` (Range: bytes=0-0) y calcula los Mbps reales del
máster. Un enlace muerto hoy se descubre de noche, con el cliente mirando la ficha.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import galeria  # noqa: E402  (mismo validador y mismo slug: una sola verdad)

CASA = os.path.join(os.path.dirname(AQUI), "clientes", "altura")

# lo que hay que pedirle a un proyecto, en el orden en que se pide
HOJA_DE_DATOS = [
    ("nombre", "El nombre público del proyecto, como debe aparecer en el sitio"),
    ("lugar", "Ciudad o zona donde se rodó (ej.: «Poás de Alajuela»)"),
    ("anio", "Año del proyecto (4 dígitos)"),
    ("resumen", "Una o dos frases que cuenten de qué trata el proyecto (≥ 60 caracteres)"),
    ("contacto.whatsapp_url", "WhatsApp con código de país en formato https://wa.me/506XXXXXXXX, o no se pone"),
    ("contacto.whatsapp_texto", "Cómo se muestra ese contacto (ej.: «Pedidos · WhatsApp 6065 1612»)"),
    ("portada", "Un fotograma representativo, relativo a la carpeta del proyecto"),
    ("piezas", "Un objeto por pieza: id, titulo, desc, coleccion, formato, segundos, tags, poster, stream, descarga, destacada"),
]


def ruta_casa(casa: str) -> str:
    return casa if os.path.isabs(casa) else os.path.join(os.path.dirname(AQUI), casa)


def leer(ruta: str):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def guardar(ruta: str, datos) -> None:
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


def nuevo(args) -> None:
    casa = ruta_casa(args.casa)
    pr_path = os.path.join(casa, "proyectos.json")
    if not os.path.exists(pr_path):
        sys.exit(f"✗ no existe {pr_path}")
    datos = leer(pr_path)
    lista = datos["proyectos"] if isinstance(datos, dict) else datos
    sl = galeria.slug(args.slug)
    if any(p.get("slug") == sl for p in lista):
        sys.exit(f"✗ el proyecto «{sl}» ya existe en proyectos.json")

    carpeta = os.path.join(casa, "proyectos", sl)
    os.makedirs(os.path.join(carpeta, "posters"), exist_ok=True)
    piezas_path = os.path.join(carpeta, "piezas.json")
    if not os.path.exists(piezas_path):
        guardar(piezas_path, {"_leeme": "Una pieza por objeto. Borrá este comentario al cargar.",
                               "piezas": []})

    contacto = {}
    if args.whatsapp:
        numero = re.sub(r"\D", "", args.whatsapp)
        if len(numero) <= 9:      # sin código de país: se guarda igual, pero se avisa
            print(f"  · aviso: «{args.whatsapp}» no trae código de país (ej.: 506 para Costa Rica)")
        contacto = {"whatsapp_url": "https://wa.me/" + numero,
                    "whatsapp_texto": (args.whatsapp_texto or f"Pedidos · WhatsApp {args.whatsapp}")}
    entrada = {"slug": sl, "nombre": args.nombre, "cliente": args.nombre,
               "lugar": args.lugar or "", "anio": args.anio or 2026,
               "resumen": args.resumen or "", "contacto": contacto,
               "portada": "", "piezas": f"proyectos/{sl}/piezas.json"}
    lista.append(entrada)
    if isinstance(datos, dict):
        datos["proyectos"] = lista
        guardar(pr_path, datos)
    else:
        guardar(pr_path, lista)

    print(f"  ✓ proyecto «{sl}» creado")
    print(f"    carpeta: {os.path.relpath(carpeta)}")
    print(f"    pósters: {os.path.relpath(os.path.join(carpeta, 'posters'))}/")
    print(f"    piezas:  {os.path.relpath(piezas_path)}")
    print("  → ahora llená las piezas y los pósters; después: python3 motor/alta.py revisar " + sl)


def revisar(args) -> None:
    casa = ruta_casa(args.casa)
    datos = leer(os.path.join(casa, "proyectos.json"))
    lista = datos["proyectos"] if isinstance(datos, dict) else datos
    pr = next((p for p in lista if p.get("slug") == args.slug), None)
    if not pr:
        sys.exit(f"✗ no hay proyecto «{args.slug}» en proyectos.json")

    print(f"\n  PROYECTO · {pr.get('nombre') or args.slug} ({args.slug})")
    print("  " + "─" * 62)
    faltan = []
    for campo, _ayuda in HOJA_DE_DATOS:
        if "." in campo:
            a, b = campo.split(".", 1)
            valor = (pr.get(a) or {}).get(b)
        else:
            valor = pr.get(campo)
        if campo == "piezas":
            continue
        if not valor:
            faltan.append(campo)
            print(f"  ✗ falta  {campo}")
        else:
            print(f"  ✓ {campo:<24} {str(valor)[:40]}")
    for campo in faltan:
        ayuda = next(a for c, a in HOJA_DE_DATOS if c == campo)
        print(f"      → {ayuda}")

    piezas_path = os.path.join(casa, pr.get("piezas") or f"proyectos/{args.slug}/piezas.json")
    if not os.path.exists(piezas_path):
        print(f"  ✗ falta  {os.path.relpath(piezas_path)}")
        return
    crudo = leer(piezas_path)
    piezas = crudo.get("piezas", crudo) if isinstance(crudo, dict) else crudo
    raiz = os.path.dirname(os.path.abspath(piezas_path))

    print(f"\n  PIEZAS · {len(piezas)}")
    if not piezas:
        print("  ✗ no hay piezas todavía: un proyecto sin piezas no se publica")
    petados = 0
    for p in piezas:
        if p.get("poster") and not os.path.isabs(p["poster"]):
            p["poster"] = os.path.join(raiz, p["poster"])
        if not p.get("proyecto"):
            p["proyecto"] = args.slug
    # los textos son de la casa, no del proyecto: se cargan para no pedirle al proyecto lo que ya está
    casa_cfg = {"marca": {"nombre": pr.get("nombre") or "", "dominio": "ejemplo.cr",
                          "descripcion": pr.get("resumen") or "", "locale": "es-CR"},
                "textos": {}, "colores": {"acento": "#000"}, "__proyectos__": lista}
    ruta_casa_json = os.path.join(casa, "casa.json")
    if os.path.exists(ruta_casa_json):
        casa_cfg = galeria.fundir(galeria.DEFECTOS, leer(ruta_casa_json))
        casa_cfg["__proyectos__"] = lista
    errores, avisos = galeria.validar(casa_cfg, piezas)
    avisos = [x for x in avisos if not x.startswith("marca.json")]   # eso es de la casa
    for e in errores:
        print("  ✗", e)
        petados += 1
    for a in avisos:
        print("  ·", a)

    pesadas, muertas, video_ok = ([], [], True)
    if piezas and not args.sin_red:
        pesadas, muertas, video_ok = _informe_video(piezas, args.tope, pr.get("nombre") or args.slug)

    if petados or not piezas or faltan:
        print(f"\n  ✗ faltan datos: {petados + len(faltan)} puntos. Esta es la lista que se le pide al proyecto.")
        sys.exit(1)
    if muertas:
        print(f"\n  ✗ {len(muertas)} enlace(s) de vídeo no responden: no se publica así.")
        sys.exit(1)
    if pesadas:
        print(f"\n  ✓ datos completos · ! vídeo: {len(pesadas)} pieza(s) piden versión móvil antes de publicar")
        return
    print("\n  ✓ listo para compilar y auditar")


TOPE_MOVIL = 1.5      # Mbps: por encima de esto un 3G no arranca el vídeo


def _mide_una(p: dict) -> dict:
    """Peso y cabeceras de un máster sin descargarlo (regla de la casa: no se baja el vídeo).

    Primero HEAD, que es lo barato y lo que exige la puerta 24. Si el CDN no devuelve
    `content-length` o no anuncia `Accept-Ranges` en HEAD, se cae a `Range: bytes=0-0`:
    cuesta un byte y el total viene en `content-range`.
    """
    url = str(p.get("stream") or "")
    if not url:
        return {"id": p.get("id", "?"), "error": "sin stream", "bytes": 0, "mbps": 0.0,
                "rangos": False, "estado": 0, "seg": float(p.get("segundos") or 0)}
    seg = max(float(p.get("segundos") or 0), 0.1)
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=25) as r:
            total = int(r.headers.get("content-length") or 0)
            rangos = "bytes" in (r.headers.get("accept-ranges") or "").lower()
            estado = r.status
        if not total or not rangos:
            req = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                cr = r.headers.get("content-range") or ""
                total = int(cr.rsplit("/", 1)[1]) if "/" in cr else int(r.headers.get("content-length") or 0)
                rangos = "bytes" in (r.headers.get("accept-ranges") or "bytes").lower()
                estado = r.status
        return {"id": p.get("id", "?"), "bytes": total, "seg": seg, "mbps": round(total * 8 / seg / 1e6, 2),
                "rangos": rangos, "estado": estado, "error": ""}
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as e:
        return {"id": p.get("id", "?"), "error": str(e)[:50], "bytes": 0, "mbps": 0.0,
                "rangos": False, "estado": 0, "seg": seg}


def _medir(piezas: list[dict]) -> list[dict]:
    with ThreadPoolExecutor(max_workers=8) as ex:
        return list(ex.map(_mide_una, piezas))


def _sin_movil(p: dict) -> bool:
    """Una pieza no declara versión ligera: ni `stream_movil` ni HLS."""
    return not str(p.get("stream_movil") or "").strip() and ".m3u8" not in str(p.get("stream") or "").lower()


def _informe_video(piezas: list[dict], tope: float, titulo: str) -> tuple[list, list, bool]:
    """Imprime el bloque de vídeo y devuelve (pesadas, muertas, todo_bien)."""
    print(f"\n  VÍDEO · {titulo} · {len(piezas)} piezas · tope móvil {tope:g} Mbps")
    if not piezas:
        print("  · sin piezas: no hay nada que medir")
        return [], [], True
    med = _medir(piezas)
    vivas = [m for m in med if m["bytes"] and not m["error"]]
    muertas = [m for m in med if m["error"] or not m["bytes"]]
    pesadas = [m for m, p in zip(med, piezas) if m in vivas and m["mbps"] > tope and _sin_movil(p)]
    if vivas:
        v = sorted(m["mbps"] for m in vivas)
        tot = sum(m["bytes"] for m in vivas) / 1e6
        seg = sum(m["seg"] for m in vivas) / 60
        print(f"  responden {len(vivas)}/{len(med)} · {tot:.0f} MB · {seg:.1f} min · "
              f"mín {v[0]:.2f} · mediana {v[len(v)//2]:.2f} · máx {v[-1]:.2f} Mbps")
        if not all(m["rangos"] for m in vivas):
            print("  ✗ alguna respuesta no anuncia Accept-Ranges (sin rangos el vídeo no se puede buscar)")
    if pesadas:
        print(f"  ! {len(pesadas)} de {len(vivas)} pasan de {tope:g} Mbps y no declaran versión móvil:")
        for m in sorted(pesadas, key=lambda x: -x["mbps"]):
            print(f"    · {m['id'][:34]:36} {m['seg']:5.1f}s {m['bytes']/1e6:6.2f} MB {m['mbps']:5.2f} Mbps")
    if muertas:
        print(f"  ✗ {len(muertas)} enlace(s) no responden:")
        for m in muertas[:10]:
            print(f"    · {m['id'][:34]:36} {m['error']}")
    return pesadas, muertas, (not pesadas and not muertas)


def ancho(args) -> None:
    """Código HTTP, Accept-Ranges y bitrate real de cada pieza del catálogo."""
    casa = ruta_casa(args.casa)
    lista = leer(os.path.join(casa, "proyectos.json")).get("proyectos") or []
    pr = next((p for p in lista if p.get("slug") == args.slug), None)
    if not pr:
        sys.exit(f"✗ no hay proyecto «{args.slug}» en proyectos.json")
    piezas = leer(os.path.join(casa, pr.get("piezas") or f"proyectos/{args.slug}/piezas.json")).get("piezas") or []
    print(f"\n  ANCHO DE BANDA · {pr.get('nombre') or args.slug}")
    _pesadas, muertas, _ok = _informe_video(piezas, args.tope, pr.get("nombre") or args.slug)
    if muertas:
        sys.exit(1)


def hoja(_args) -> None:
    """La hoja de datos que se le manda a un proyecto nuevo."""
    print("\n  HOJA DE DATOS · lo que se pide para dar de alta un proyecto\n")
    for campo, ayuda in HOJA_DE_DATOS:
        print(f"  {campo:<26} {ayuda}")
    print("\n  Además, por cada vídeo:")
    print("    · el enlace de descarga de Drive (el que empieza con drive.usercontent.google.com)")
    print("    · un fotograma JPG del propio vídeo (vertical 1080×1920 o el formato real)")
    print("    · la duración REAL en segundos (se mide, no se estima)")
    print("    · a qué colección pertenece (El oficio, El producto… o el nombre que use)\n")


def main() -> None:
    ap = argparse.ArgumentParser(description="Alta y revisión de proyectos de la casa")
    ap.add_argument("--casa", default=CASA, help="carpeta de la casa (defecto: clientes/altura)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("nuevo", help="crea la carpeta, el piezas.json y la línea en proyectos.json")
    n.add_argument("slug")
    n.add_argument("--nombre", required=True)
    n.add_argument("--lugar", default="")
    n.add_argument("--anio", type=int, default=2026)
    n.add_argument("--whatsapp", default="", help="número del proyecto (ej.: 6065 1612)")
    n.add_argument("--whatsapp-texto", dest="whatsapp_texto", default="")
    n.add_argument("--resumen", default="")
    n.set_defaults(fn=nuevo)

    r = sub.add_parser("revisar", help="dice qué datos faltan para publicar")
    r.add_argument("slug")
    r.add_argument("--tope", type=float, default=TOPE_MOVIL, help="Mbps máximos para móvil (1.5)")
    r.add_argument("--sin-red", dest="sin_red", action="store_true",
                   help="no mide el vídeo (rápido y offline; deja la puerta 24 sin datos)")
    r.set_defaults(fn=revisar)

    an = sub.add_parser("ancho", help="¿los enlaces de vídeo responden y a qué Mbps? (necesita red)")
    an.add_argument("slug")
    an.add_argument("--tope", type=float, default=TOPE_MOVIL, help="Mbps máximos para móvil (defecto 1.5)")
    an.set_defaults(fn=ancho)

    h = sub.add_parser("hoja", help="imprime la hoja de datos que se le pide al proyecto")
    h.set_defaults(fn=hoja)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
