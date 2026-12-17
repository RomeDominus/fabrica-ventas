#!/usr/bin/env python3
"""
CATÁLOGO — una sola lista con TODO lo entregado, esté donde esté.

`registrar.py --prune` limpia las fichas cuyo MP4 ya no vive en el taller (viven en Drive), y
eso dejaba el registro vacío: quedaba el id de Drive en `archivo_drive.json` pero se perdían
duración, loudness, auditoría y guion. Este script reconstruye la ficha completa cruzando
tres fuentes que sí existen:

  · `build/archivo_drive.json`  → nombre de archivo, id de Drive y peso (la verdad del archivo)
  · `fresas/build/montaje.json` → voz, rótulos y planos de las piezas que aún están en disco
  · `fresas/build/catalogo_fichas.json` → lo medido a mano pieza por pieza (duración, LUFS,
    auditoría, formato, observaciones). Es el único archivo que se edita a mano.

Salida: `fresas/build/catalogo.json` + `salidas/fresas/CATALOGO.md` (tabla legible).

Uso: python3 fresas/catalogo.py
"""
from __future__ import annotations

import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = f"{RAIZ}/fresas/build"
SAL = f"{RAIZ}/salidas/fresas"

FMT = {"9x16": "9:16", "16x9": "16:9", "1x1": "1:1", "4x5": "4:5", "2x3": "2:3"}


def formato_de(nombre: str) -> str:
    for k in ("9x16", "16x9", "1x1", "4x5", "2x3"):
        if f"_{k}" in nombre:
            return FMT[k]
    return "—" if nombre.lower().endswith(".jpg") else "?"


def main() -> None:
    archivo = json.load(open(f"{BUILD}/archivo_drive.json"))
    fichas = (json.load(open(f"{BUILD}/catalogo_fichas.json"))
              if os.path.exists(f"{BUILD}/catalogo_fichas.json") else {})
    piezas = []
    for nombre, meta in archivo.items():
        f = fichas.get(nombre, {})
        m = re.search(r"_(\d+)s_", nombre)
        piezas.append(dict(
            archivo=nombre,
            drive=meta.get("drive"),
            bytes=meta.get("bytes") or f.get("bytes"),
            formato=f.get("formato") or formato_de(nombre),
            segundos=f.get("segundos") or (float(m.group(1)) if m else None),
            lufs=f.get("lufs"),
            audit=f.get("audit"),
            guion=f.get("guion"),
            nota=f.get("nota"),
            fecha=meta.get("fecha") or f.get("fecha"),
        ))
    piezas.sort(key=lambda p: (p["archivo"].lower()))
    salida = dict(total=len(piezas), actualizado="2026-12-17", piezas=piezas)
    json.dump(salida, open(f"{BUILD}/catalogo.json", "w"), ensure_ascii=False, indent=1)

    lineas = ["# Catálogo de entregas · FRESAS DE COSTA RICA", "",
              f"{len(piezas)} archivos subidos a Drive (carpeta `1go093nIMe2b3dhvBCFtZiS0g6aCKq13r`).",
              "", "| archivo | formato | seg | LUFS | auditoría | Drive |",
              "|---|---|---|---|---|---|"]
    for p in piezas:
        lineas.append(f"| `{p['archivo']}` | {p['formato']} | "
                      f"{p['segundos'] if p['segundos'] else '—'} | "
                      f"{p['lufs'] if p['lufs'] else '—'} | {p['audit'] or '—'} | "
                      f"{p['drive']} |")
    open(f"{SAL}/CATALOGO.md", "w").write("\n".join(lineas) + "\n")
    print(f"  ✓ catálogo: {len(piezas)} piezas → build/catalogo.json · {SAL}/CATALOGO.md")


if __name__ == "__main__":
    main()
