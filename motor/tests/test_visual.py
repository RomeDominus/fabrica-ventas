#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_visual.py — el ojo que le faltaba a las 24 puertas.

Las puertas comprueban contratos (¿hay canonical?, ¿el índice es JSON válido?). Ninguna puede ver
que una tarjeta se estiró, que el oro se volvió verde o que la portada perdió su rejilla. Eso se
ve mirando, y mirar 83 páginas a mano no escala.

Aquí se compila el sitio, se fotografían cuatro vistas fijas y se comparan contra su baseline con
`pixelmatch`. Si más del 0,5 % de los píxeles cambia, el test falla y deja el mapa de calor en
`logs/diff_visual/`.

    python3 motor/tests/test_visual.py                 # compara contra las baselines
    python3 motor/tests/test_visual.py --actualizar    # regenera las baselines (decisión humana)

Determinismo: se mata toda animación y transición, se espera a las fuentes y a las imágenes, y se
usa escala 1. Sin eso, el mismo sitio da capturas distintas y el test se vuelve ruido.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pixelmatch
from PIL import Image
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
BASELINES = os.path.join(AQUI, "baselines")
SITIO = "/tmp/visual_sitio"
DIFFS = os.path.join(RAIZ, "logs", "diff_visual")
UMBRAL = 0.005          # 0,5 % de píxeles distintos: por encima, alguien movió algo

CASA = os.path.join(RAIZ, "clientes/altura/casa.json")
PROYECTOS = os.path.join(RAIZ, "clientes/altura/proyectos.json")
PIEZAS = os.path.join(RAIZ, "clientes/altura/proyectos/fresas/piezas.json")

CONGELA = """
*, *::before, *::after { animation: none !important; transition: none !important;
  caret-color: transparent !important; scroll-behavior: auto !important }
#carga { display: none !important }            /* el preloader depende de cuándo cargue la red */
[data-rev] { opacity: 1 !important; transform: none !important }  /* sin esperar al observer */
html, body { overflow: auto !important }      /* el velo bloqueaba el scroll */
"""


def compilar() -> str:
    """Compila a un /tmp limpio: la baseline no debe depender de la fecha ni de corridas previas."""
    shutil.rmtree(SITIO, ignore_errors=True)
    r = subprocess.run([sys.executable, os.path.join(RAIZ, "motor/galeria.py"),
                        "--config", CASA, "--proyectos", PROYECTOS, "--piezas", PIEZAS,
                        "--salida", SITIO, "--estricto"], cwd=RAIZ, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"✗ no compiló:\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    return SITIO


def vistas() -> list[tuple[str, str, int, int]]:
    piezas = json.load(open(PIEZAS, encoding="utf-8"))["piezas"]
    # la ficha se fotografía en una pieza de formato horizontal (la más común y la más frágil)
    p = next((x for x in piezas if x.get("formato", "9:16") in ("16:9", "16x9")), piezas[0])
    slug = (p.get("id") or "").split("_")
    # el slug real lo calcula el motor: se busca en la salida para no replicar la regla aquí
    carpeta = os.path.join(SITIO, "pieza")
    slug = sorted(os.listdir(carpeta))[0] if os.path.isdir(carpeta) else ""
    horizontales = [d for d in sorted(os.listdir(carpeta)) if "16x9" in d] if os.path.isdir(carpeta) else []
    if horizontales:
        slug = horizontales[0]
    return [
        ("portada-desktop", "/index.html", 1440, 900),
        ("portada-movil", "/index.html", 390, 844),
        ("proyecto", "/proyecto/fresas/index.html", 1440, 900),
        ("pieza", f"/pieza/{slug}/index.html", 1440, 900),
    ]


def capturar(fotos: list[tuple[str, str, int, int]]) -> dict[str, str]:
    """Devuelve {nombre: ruta_png}. Todas las capturas se hacen en la misma sesión."""
    os.makedirs("/tmp/visual_shots", exist_ok=True)
    hechas = {}
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for nombre, ruta, ancho, alto in fotos:
            ctx = nav.new_context(viewport={"width": ancho, "height": alto},
                                  device_scale_factor=1, reduced_motion="reduce",
                                  locale="es-CR", timezone_id="America/Costa_Rica")
            pg = ctx.new_page()
            # se inyecta antes de pintar: si la animación arranca primero, la captura no es comparable
            init = ("document.addEventListener('DOMContentLoaded',()=>{"
                    "const s=document.createElement('style');s.textContent=" + repr(CONGELA) + ";"
                    "document.head.appendChild(s);});")
            pg.add_init_script(init)
            pg.set_default_timeout(20_000)
            pg.goto(f"file://{SITIO}{ruta}", wait_until="load")
            pg.add_style_tag(content=CONGELA)
            # nunca se espera «a que carguen todas»: las imágenes con loading="lazy" que están
            # fuera del pliegue no cargan jamás y la espera se cuelga. Se espera con techo.
            pg.evaluate("""() => Promise.race([
                document.fonts ? document.fonts.ready : 0,
                new Promise(r => setTimeout(r, 2000))])""")
            pg.wait_for_timeout(700)          # margen para pintar pósters y sombras
            destino = f"/tmp/visual_shots/{nombre}.png"
            pg.screenshot(path=destino)
            hechas[nombre] = destino
            ctx.close()
        nav.close()
    return hechas


def compara(nombre: str, actual: str, base: str) -> tuple[float, str]:
    """Devuelve (% de píxeles distintos, ruta del mapa de calor si hubo diferencias)."""
    # pixelmatch trabaja en RGBA (width*height*4): con RGB aborta por tamaño
    a = Image.open(base).convert("RGBA")
    b = Image.open(actual).convert("RGBA")
    if a.size != b.size:
        return 1.0, f"tamaños distintos: {a.size} vs {b.size}"
    w, h = a.size
    # `bytes`, no ndarray: pixelmatch hace `if img1 == img2` y con numpy eso revienta
    plano_a = a.tobytes()
    plano_b = b.tobytes()
    # el conteo va sin buffer: pixelmatch valida `output` con bool() y un ndarray revienta
    distintos = pixelmatch.pixelmatch(plano_a, plano_b, w, h, threshold=0.1, includeAA=False)
    pct = distintos / (w * h)
    mapa = ""
    if distintos:
        os.makedirs(DIFFS, exist_ok=True)
        mapa = os.path.join(DIFFS, f"{nombre}.png")
        buf = bytearray(w * h * 4)              # mutable, como pide la firma
        pixelmatch.pixelmatch(plano_a, plano_b, w, h, buf, threshold=0.1, includeAA=False)
        Image.frombytes("RGBA", (w, h), bytes(buf)).convert("RGB").save(mapa)
        if nombre == "portada-desktop":      # el más representativo, además con nombre fijo
            shutil.copy(mapa, os.path.join(RAIZ, "logs", "diff_visual.png"))
    return pct, mapa


def main() -> None:
    ap = argparse.ArgumentParser(description="Regresión visual del sitio compilado")
    ap.add_argument("--actualizar", action="store_true", help="regenera las baselines")
    ap.add_argument("--umbral", type=float, default=UMBRAL, help="fracción tolerada (0.005 = 0,5 %%)")
    a = ap.parse_args()

    compilar()
    fotos = vistas()
    shots = capturar(fotos)
    os.makedirs(BASELINES, exist_ok=True)

    print(f"\n  REGRESIÓN VISUAL · {len(fotos)} vistas · umbral {a.umbral*100:.2f} %")
    print("  " + "─" * 64)
    fallos = 0
    for nombre, _ruta, ancho, alto in fotos:
        base = os.path.join(BASELINES, f"{nombre}.png")
        actual = shots[nombre]
        if a.actualizar or not os.path.exists(base):
            shutil.copy(actual, base)
            kb = os.path.getsize(base) / 1e3
            print(f"  ✚ {nombre:<18} {ancho}x{alto:<5} baseline creada · {kb:.0f} KB")
            continue
        pct, mapa = compara(nombre, actual, base)
        if pct > a.umbral:
            fallos += 1
            print(f"  ✗ {nombre:<18} {ancho}x{alto:<5} {pct*100:6.2f} % distinto → {mapa}")
        else:
            print(f"  ✓ {nombre:<18} {ancho}x{alto:<5} {pct*100:6.2f} % distinto")

    if fallos:
        print(f"\n  ✗ {fallos} vista(s) cambiaron por encima del {a.umbral*100:.2f} %.")
        print("    Mirá logs/diff_visual/ y, si el cambio es el buscado: --actualizar")
        sys.exit(1)
    print("\n  ✓ sin cambios visuales fuera de tolerancia\n")


if __name__ == "__main__":
    main()
