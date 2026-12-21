#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""checkpoint.py — la foto restaurable, hecha por comando y no a mano.

Un checkpoint sirve si se puede comprobar. Por eso este script no solo copia: escribe el
manifiesto SHA-256, vuelve a leer cada archivo y compara. Si algo no coincide, no hay checkpoint.

    python3 motor/checkpoint.py                       # crea checkpoint_v6 desde el estado actual
    python3 motor/checkpoint.py --nombre cp_2026_12   # otro destino
    python3 motor/checkpoint.py --verificar checkpoint_v6   # solo comprueba uno existente

Qué entra y qué no:
  · entra el motor (código, plantilla, pruebas), los datos de la casa y los proyectos, y la
    documentación que explica cómo se usa.
  · NO entra la salida (`salidas/`): se regenera con un comando y pesa más que todo lo demás.
  · NO entran las baselines visuales: se regeneran con `test_visual.py --actualizar` y viven en
    git. Meterlas aquí engordaría la foto sin agregar capacidad de restaurar el motor.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOPE_WORKSPACE = 85 * 1024 * 1024        # 85 MB: el límite operativo del taller

DOCS = ("ARQUITECTURA.md", "REPORTE_TECNICO.md", "REPORTE_ESTADO.md", "INVESTIGACION_MEJORAS.md",
        "ALTA_DE_PROYECTO.md", "OFERTA_SERVICIO.md", "GUIA_CLAVES_PASO_A_PASO.md",
        "requirements.txt", "arquitectura.svg")
DIRECTORIOS = ("motor", "clientes")
EXCLUIR_DIRS = ("__pycache__", "baselines", ".git")
# Las imágenes de los clientes (pósters) NO entran: son material del cliente, pesan 11 MB y ya
# están en `clientes/` y en el respaldo externo. La foto guarda lo que hace falta para reconstruir
# el motor y sus datos: código, plantilla, pruebas, JSON y documentación.
EXCLUIR_EXT = (".pyc", ".jpg", ".jpeg", ".png", ".webp", ".avif", ".mp4")


def sha256(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def inventario() -> list[tuple[str, str]]:
    """(ruta_relativa, ruta_absoluta) de lo que sí entra en la foto."""
    items: list[tuple[str, str]] = []
    for d in DOCS:
        p = os.path.join(RAIZ, d)
        if os.path.isfile(p):
            items.append((d, p))
    for carpeta in DIRECTORIOS:
        base = os.path.join(RAIZ, carpeta)
        for b, dirs, archivos in os.walk(base):
            dirs[:] = [x for x in dirs if x not in EXCLUIR_DIRS]
            for f in sorted(archivos):
                if f.endswith(EXCLUIR_EXT):
                    continue
                p = os.path.join(b, f)
                items.append((os.path.relpath(p, RAIZ), p))
    return sorted(items)


def crear(nombre: str, version: str) -> None:
    destino = os.path.join(RAIZ, nombre)
    if os.path.exists(destino):
        sys.exit(f"✗ {nombre} ya existe: se borra a mano o se elige otro --nombre")
    items = inventario()
    if not items:
        sys.exit("✗ no hay nada que copiar: ¿estás en la raíz del taller?")

    print(f"\n  CHECKPOINT · {nombre}")
    print("  " + "─" * 66)
    detalle = []
    for rel, origen in items:
        dst = os.path.join(destino, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(origen, dst)
        detalle.append({"ruta": rel, "bytes": os.path.getsize(dst), "sha256": sha256(dst)})

    manifiesto = {"checkpoint": os.path.basename(destino), "version_motor": version,
                  "fecha": dt.date.today().isoformat(),
                  "archivos": len(detalle), "bytes": sum(d["bytes"] for d in detalle),
                  "detalle": detalle}
    with open(os.path.join(destino, "manifiesto_sha256.txt"), "w", encoding="utf-8") as f:
        for d in detalle:
            f.write(f"{d['sha256']}  {d['ruta']}\n")
    with open(os.path.join(destino, "manifiesto.json"), "w", encoding="utf-8") as f:
        json.dump(manifiesto, f, indent=1, ensure_ascii=False)

    # verificación inmediata: si un byte no coincide, esto no es un checkpoint
    fallas = [d["ruta"] for d in detalle if sha256(os.path.join(destino, d["ruta"])) != d["sha256"]]
    print(f"  archivos: {len(detalle)} · {manifiesto['bytes']/1e3:.0f} KB · motor {version}")
    if fallas:
        sys.exit(f"  ✗ {len(fallas)} archivo(s) no coinciden con su hash: {fallas[:3]}")
    print(f"  ✓ {len(detalle)}/{len(detalle)} verificados contra su SHA-256")

    total = workspace_bytes()
    print(f"  workspace: {total/1e6:.1f} MB de {TOPE_WORKSPACE/1e6:.0f} MB "
          f"({total/TOPE_WORKSPACE*100:.0f} %)")
    if total > TOPE_WORKSPACE:
        print("  ! el workspace pasó el tope: hay que limpiar antes de seguir")
    print(f"  → restaurar:  cd {nombre} && sha256sum -c manifiesto_sha256.txt\n")


def verificar(nombre: str) -> None:
    ruta = os.path.join(RAIZ, nombre)
    man = os.path.join(ruta, "manifiesto_sha256.txt")
    if not os.path.exists(man):
        sys.exit(f"✗ {nombre} no tiene manifiesto_sha256.txt")
    esperado = {}
    for linea in open(man, encoding="utf-8"):
        h, rel = linea.rstrip("\n").split("  ", 1)
        esperado[rel] = h
    malos = [rel for rel, h in esperado.items()
             if not os.path.exists(os.path.join(ruta, rel)) or sha256(os.path.join(ruta, rel)) != h]
    print(f"\n  VERIFICACIÓN · {nombre}")
    print(f"  {len(esperado) - len(malos)}/{len(esperado)} archivos íntegros")
    if malos:
        print("  ✗ no coinciden: " + ", ".join(malos[:6]))
        sys.exit(1)
    print("  ✓ el checkpoint restaura\n")


def workspace_bytes() -> int:
    total = 0
    for b, dirs, archivos in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in (".cache", ".local", ".git", "__pycache__")]
        for f in archivos:
            try:
                total += os.path.getsize(os.path.join(b, f))
            except OSError:
                pass
    return total


def main() -> None:
    ap = argparse.ArgumentParser(description="Crea o verifica una foto restaurable del taller")
    ap.add_argument("--nombre", default="checkpoint_v6")
    ap.add_argument("--version", default="2.1.0")
    ap.add_argument("--verificar", metavar="NOMBRE", help="solo comprueba un checkpoint existente")
    a = ap.parse_args()
    if a.verificar:
        verificar(a.verificar)
    else:
        crear(a.nombre, a.version)


if __name__ == "__main__":
    main()
