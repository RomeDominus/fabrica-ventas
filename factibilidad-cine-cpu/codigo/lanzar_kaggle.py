#!/usr/bin/env python3
"""
lanzar_kaggle.py — Empuja el notebook de la fábrica a Kaggle sin abrir navegador.

Uso (desde CI, o desde cualquier sitio con Python):
    KAGGLE_USERNAME=tu_usuario \
    KAGGLE_KEY=KGAT_... \
    STOPMOTION_ORCHESTRATOR=... STOPMOTION_SECRET=... \
    SUPABASE_URL=... SUPABASE_SERVICE_KEY=... \
    python3 lanzar_kaggle.py

Requiere:  pip install kaggle

Qué hace:
  1) Escribe `kernel-metadata.json` con enable_gpu, enable_internet y
     machine_shape=NvidiaTeslaT4 (T4 x2, la única GPU free desde sep-2026).
  2) `kaggle kernels push -p . -t 39600` → sesión de 11 h (límite Kaggle: 12 h).

Entregas las 4 claves como *secrets* en Kaggle para que el notebook las lea:
   Kaggle → Add-ons → Secrets → ORCHESTRATOR_URL / API_SECRET / SUPABASE_URL /
   SUPABASE_SERVICE_KEY
"""
import json
import os
import subprocess
import sys

USER = os.environ.get("KAGGLE_USERNAME", "")
SLUG = os.environ.get("KAGGLE_KERNEL", "stopmotion-worker")
TITLE = "StopMotion Worker"
TIMEOUT = os.environ.get("KAGGLE_TIMEOUT", str(11 * 3600))


def main() -> int:
    if not USER:
        print("Falta KAGGLE_USERNAME (y KAGGLE_KEY en el entorno).")
        return 2

    meta = {
        "id": f"{USER}/{SLUG}",
        "title": TITLE,
        "code_file": "worker_kaggle.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
    }
    with open("kernel-metadata.json", "w") as f:
        json.dump(meta, f, indent=2)
    print("kernel-metadata.json escrito")

    cmd = ["kaggle", "kernels", "push", "-p", ".", "-t", TIMEOUT]
    print(" ".join(cmd))
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print("El push falló. Verifica KAGGLE_KEY y que exista el dataset de pesos si lo usas.")
    return res.returncode


if __name__ == "__main__":
    sys.exit(main())
