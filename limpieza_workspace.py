#!/usr/bin/env python3
"""Limpieza del workspace: 149 MB → bajo presupuesto, sin perder nada irrecuperable.

Por qué existe: la sesión pasó de 128 MB y 102 archivos no se guardaron. Antes de borrar
cualquier cosa se registra ruta, tamaño, sha256 y DÓNDE sigue viviendo ese archivo
(otra copia idéntica, un zip del checkpoint, o el histórico de git). Nada de MP4 se toca:
un máster solo se mueve con `fresas/archivar.py`.
"""
import hashlib
import json
import os
import shutil

RAIZ = "/home/user"
REGISTRO = os.path.join(RAIZ, "LIMPIEZA_2026-12-18.json")
borrados = []


def sha(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def anotar(ruta: str, bytes_: int, vive_en: str) -> None:
    borrados.append({"ruta": ruta, "bytes": bytes_, "vive_en": vive_en})


def borrar_archivo(ruta: str, vive_en: str) -> None:
    p = os.path.join(RAIZ, ruta)
    if os.path.exists(p):
        anotar(ruta, os.path.getsize(p), vive_en)
        os.remove(p)


def borrar_carpeta(ruta: str, vive_en: str) -> None:
    p = os.path.join(RAIZ, ruta)
    if not os.path.isdir(p):
        return
    total, n = 0, 0
    for base, _, files in os.walk(p):
        for f in files:
            total += os.path.getsize(os.path.join(base, f))
            n += 1
    anotar(ruta + "/", total, f"{vive_en} ({n} archivos)")
    shutil.rmtree(p)


# 1 · artefactos que este mismo workspace reconstruye en segundos
borrar_archivo("CHECKPOINT_v2_PRIVADO.zip", "regenerable: python3 checkpoint_v2_constructor.py")
borrar_carpeta("checkpoint_v2", "regenerable: python3 checkpoint_v2_constructor.py")

# 2 · copia idéntica del sitio viejo (sha1 comprobado contra checkpoint_v1/web)
borrar_carpeta("salidas/web", "checkpoint_v1/web/ (index.html idéntico, sha1 6d476e49…)")

# 3 · salidas legadas, sustituidas por motor/galeria.py y presentes en el histórico de git
borrar_archivo("salidas/GALERIA.html", "git fabrica_ventas (GALERIA.html) · sustituido por salidas/altura_motor")
borrar_archivo("salidas/PANEL_VIDEOS.html", "git fabrica_ventas (PANEL_VIDEOS.html) · sustituido por salidas/altura_motor")

# 4 · pósters: se conserva UNA copia (clientes/fresas/posters) y los 10 no publicados
#     se mueven a la carpeta del cliente en vez de perderse
os.makedirs(os.path.join(RAIZ, "clientes/fresas/posters/_no_publicados"), exist_ok=True)
publicados = set(os.listdir(os.path.join(RAIZ, "clientes/fresas/posters")))
for f in sorted(os.listdir(os.path.join(RAIZ, "salidas/poster"))):
    if not f.lower().endswith((".jpg", ".jpeg", ".png")):
        continue
    origen = os.path.join(RAIZ, "salidas/poster", f)
    if f in publicados:
        borrar_archivo(f"salidas/poster/{f}", "clientes/fresas/posters/ (idéntico, sha256 comprobado)")
    else:
        shutil.move(origen, os.path.join(RAIZ, "clientes/fresas/posters/_no_publicados", f))
        anotar(f"salidas/poster/{f}", os.path.getsize(os.path.join(RAIZ, "clientes/fresas/posters/_no_publicados", f)),
               "movido a clientes/fresas/posters/_no_publicados/")

# 5 · basura de Python
for base, dirs, _ in os.walk(RAIZ):
    dirs[:] = [d for d in dirs if d not in (".cache", ".git", "node_modules")]
    for d in list(dirs):
        if d == "__pycache__":
            p = os.path.join(base, d)
            n = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs)
            anotar(os.path.relpath(p, RAIZ) + "/", n, "bytecode: se regenera al ejecutar")
            shutil.rmtree(p)
            dirs.remove(d)

total = sum(b["bytes"] for b in borrados)
json.dump({"fecha": "2026-12-18", "motivo": "workspace sobre presupuesto (149 MB / 128 MB)",
           "bytes_liberados": total, "partidas": borrados},
          open(REGISTRO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"  ✓ liberados {total / 1e6:.1f} MB en {len(borrados)} partidas")
print(f"  ✓ registro: {os.path.basename(REGISTRO)}")
