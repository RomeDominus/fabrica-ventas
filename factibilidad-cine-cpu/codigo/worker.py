#!/usr/bin/env python3
"""
worker.py — Agente trabajador universal · v2 (100% gratis)

Tres modos de motor, un solo archivo:
  MODEL_MODE=sd-turbo   → 512×288, 1-4 pasos, ~1.7 GB de pesos. CPU de 2 núcleos.
                          Este es el modo "todo gratis" (Oracle A1 free).
  MODEL_MODE=flux       → 768×432, 4 pasos FLUX-schnell Q4, ~12 GB de pesos.
                          Solo donde haya GPU (Kaggle T4 free).

Tres backends de almacenamiento, uno por env:
  STORAGE_BACKEND=gdrive  → Google Drive 15 GB free vía rclone (sin tarjeta)
  STORAGE_BACKEND=r2      → Cloudflare R2 10 GB free (pide tarjeta, $0 gastado)
  STORAGE_BACKEND=hf      → Hugging Face Hub privado (sin tarjeta)

Correcciones que trae esta versión respecto al plano original:
  1) Sube las imágenes DE VERDAD (el original nunca subía nada).
  2) Prompt limpio: sin "ARRI (Alexa 50mm)" que rompe el modo miniaturas.
  3) img2img por keyframe → la cara del muñeco no parpadea entre cuadros.
  4) Reporta errores a /error-tarea (no quedan cuadros "venenosos" en bucle).
  5) Registra duracion_seg para poder planificar.
"""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid

import requests

# ---------------------------------------------------------------------------
# Configuración desde entorno
# ---------------------------------------------------------------------------
ORCHESTRATOR_URL = os.environ["ORCHESTRATOR_URL"].rstrip("/")
API_SECRET = os.environ["API_SECRET"]
WORKER_ID = f"{socket.gethostname()}-{os.getpid()}"
THREADS = str(os.environ.get("THREADS") or os.cpu_count() or 2)
SD_BIN = os.environ.get("SD_BIN", "./stable-diffusion.cpp/build/bin/sd-cli")
MODEL_MODE = os.environ.get("MODEL_MODE", "sd-turbo")
STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "gdrive")

HEADERS = {"Authorization": f"Bearer {API_SECRET}", "Content-Type": "application/json"}

# Estilo: SOLO cualificadores de material/cámara/luz. Nada que nombre una
# cámara real (FLUX genera el equipo físico si le dices "50mm lens").
STYLE = (
    "stop-motion puppet made of sculpted clay and fabric, visible handmade "
    "fingerprints, miniature set with practical tungsten lighting, macro shot, "
    "shallow depth of field, cinematic film still, no text, no camera equipment"
)

PRESETS = {
    "sd-turbo": {
        "args": ["-m", "models/sd-turbo.q8_0.gguf"],
        "steps": "4",
        "w": os.environ.get("W", "512"),
        "h": os.environ.get("H", "288"),
    },
    "flux": {
        "args": [
            "--diffusion-model", "models/flux1-schnell-q4_k_s.gguf",
            "--clip_l", "models/clip_l.safetensors",
            "--t5xxl", "models/t5xxl_fp8_e4m3fn.safetensors",
            "--vae", "models/ae.safetensors",
        ],
        "steps": "4",
        "w": os.environ.get("W", "768"),
        "h": os.environ.get("H", "432"),
    },
}

# ---------------------------------------------------------------------------
# Almacenamiento: un solo punto de salida con 3 backends
# ---------------------------------------------------------------------------
def subir_gdrive(ruta: str, escena: int, cuadro: int) -> str:
    """Sube a Drive con rclone y devuelve URL directa descargable por curl."""
    dest_root = os.environ.get("RCLONE_REMOTE", "gdrive") + ":cine/cuadros"
    dest = f"{dest_root}/escena_{escena:03d}/frame_{cuadro:04d}_{uuid.uuid4().hex[:6]}.png"
    subprocess.run(["rclone", "copyto", ruta, dest], check=True)
    link = subprocess.run(["rclone", "link", dest], check=True,
                          capture_output=True, text=True).stdout.strip()
    # De "https://drive.google.com/open?id=ABC" -> ".../uc?export=download&id=ABC"
    fid = link.split("id=")[-1].split("/")[-1]
    return f"https://drive.google.com/uc?export=download&id={fid}"


def subir_r2(ruta: str, escena: int, cuadro: int) -> str:
    import boto3
    from botocore.config import Config
    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ["R2_ENDPOINT"],
        aws_access_key_id=os.environ["R2_ACCESS_KEY"],
        aws_secret_access_key=os.environ["R2_SECRET_KEY"],
        config=Config(signature_version="s3v4", retries={"max_attempts": 3}),
    )
    key = f"cuadros/escena_{escena:03d}/frame_{cuadro:04d}_{uuid.uuid4().hex[:6]}.png"
    s3.upload_file(ruta, os.environ["R2_BUCKET"], key,
                   ExtraArgs={"ContentType": "image/png"})
    return f"{os.environ['R2_PUBLIC_URL'].rstrip('/')}/{key}"


def subir_hf(ruta: str, escena: int, cuadro: int) -> str:
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ["HF_TOKEN"])
    repo = os.environ["HF_REPO"]          # ej. usuario/stopmotion-frames
    path_in_repo = f"cuadros/escena_{escena:03d}/frame_{cuadro:04d}.png"
    api.upload_file(path_or_fileobj=ruta, path_in_repo=path_in_repo,
                    repo_id=repo, repo_type="dataset")
    return f"https://huggingface.co/datasets/{repo}/resolve/main/{path_in_repo}"


def subir(ruta: str, escena: int, cuadro: int) -> str:
    if STORAGE_BACKEND == "gdrive":
        return subir_gdrive(ruta, escena, cuadro)
    if STORAGE_BACKEND == "r2":
        return subir_r2(ruta, escena, cuadro)
    if STORAGE_BACKEND == "hf":
        return subir_hf(ruta, escena, cuadro)
    raise ValueError(f"STORAGE_BACKEND desconocido: {STORAGE_BACKEND}")


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------
def renderizar(tarea: dict, tmpdir: str) -> str:
    p = PRESETS[MODEL_MODE]
    salida = os.path.join(tmpdir, f"es{tarea['escena']:03d}_cu{tarea['cuadro']:04d}.png")

    args = [SD_BIN, *p["args"],
            "-p", f"{tarea['prompt']}, {STYLE}",
            "--cfg-scale", "1.0",
            "--steps", p["steps"],
            "-W", p["w"], "-H", p["h"],
            "--seed", str(tarea["seed"]),
            "--threads", THREADS,
            "-o", salida]

    # img2img por keyframe: conserva la identidad del personaje entre cuadros
    if tarea.get("keyframe_id") and tarea.get("url_keyframe"):
        ref = os.path.join(tmpdir, "ref_keyframe.png")
        subprocess.run(["curl", "-sSL", tarea["url_keyframe"], "-o", ref], check=True)
        args += ["-i", ref, "--strength", str(tarea.get("fuerza_img2img", 0.55))]

    subprocess.run(args, check=True, timeout=60 * 60)
    return salida


def main():
    print(f"[{WORKER_ID}] motor={MODEL_MODE} storage={STORAGE_BACKEND} "
          f"threads={THREADS}", flush=True)
    while True:
        tarea = None
        try:
            r = requests.post(f"{ORCHESTRATOR_URL}/pedir-tarea", headers=HEADERS,
                              json={"worker_id": WORKER_ID}, timeout=30)
            r.raise_for_status()
            tarea = r.json()
            if not tarea:
                print("Sin fotogramas pendientes. 30 s...", flush=True)
                time.sleep(30)
                continue

            t0 = time.time()
            with tempfile.TemporaryDirectory() as tmpdir:
                archivo = renderizar(tarea, tmpdir)
                url = subir(archivo, tarea["escena"], tarea["cuadro"])

            r = requests.post(f"{ORCHESTRATOR_URL}/completar-tarea", headers=HEADERS,
                              json={"id": tarea["id"], "url_imagen": url,
                                    "worker_id": WORKER_ID,
                                    "duracion_seg": round(time.time() - t0, 1)},
                              timeout=30)
            if not r.ok or not r.json().get("ok"):
                print(f"[AVISO] el orquestador no confirmó {tarea['id']}: {r.text}",
                      flush=True)

            print(f"[{WORKER_ID}] esc {tarea['escena']} cuadro {tarea['cuadro']} "
                  f"en {round(time.time()-t0,1)} s → {url}", flush=True)

        except Exception as e:  # noqa: BLE001
            print(f"Error en ciclo: {e}", flush=True)
            tarea_id = (tarea or {}).get("id") if isinstance(tarea, dict) else None
            if tarea_id:
                try:
                    requests.post(f"{ORCHESTRATOR_URL}/error-tarea", headers=HEADERS,
                                  json={"id": tarea_id, "error": str(e)}, timeout=15)
                except Exception:  # noqa: BLE001
                    pass
            time.sleep(10)


if __name__ == "__main__":
    sys.exit(main())
