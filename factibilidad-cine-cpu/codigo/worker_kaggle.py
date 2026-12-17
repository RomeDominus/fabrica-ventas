#!/usr/bin/env python3
"""
worker.py — Agente trabajador · v3 «cloud pura» (sin PC, sin rclone, sin tarjeta)

Diseñado para correr DENTRO de un notebook de Kaggle (o cualquier nube con
Python), no en una máquina personal. Cambios frente a v2:

  · Almacenamiento: Supabase Storage (bucket público `cuadros`) por HTTP.
    Sin rclone, sin Drive, sin OAuth interactivo, sin boto3.
  · Modelo en la nube: por defecto `sdturbo` (diffusers, sin compilar nada).
    `flux` queda disponible si algún día hay GPU con más VRAM.
  · Bucle limitado por tiempo (`MAX_MINUTOS`) para no quemar la cuota de
    Kaggle (12 h de sesión / 30 h semanales de GPU).
  · Auto-reintento de errores 502/429.

CLAVES DE ENTORNO (Kaggle → Add-ons → Secrets, o variables):
  ORCHESTRATOR_URL, API_SECRET,
  SUPABASE_URL, SUPABASE_SERVICE_KEY  (para subir al bucket)
"""

import io
import os
import socket
import sys
import time
import uuid

import requests

ORCHESTRATOR_URL = os.environ["ORCHESTRATOR_URL"].rstrip("/")
API_SECRET = os.environ["API_SECRET"]
SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
BUCKET = os.environ.get("BUCKET", "cuadros")
WORKER_ID = f"{socket.gethostname()}-{uuid.uuid4().hex[:6]}"
MAX_MINUTOS = float(os.environ.get("MAX_MINUTOS", "660"))  # 11 h < 12 h de Kaggle
MODEL_MODE = os.environ.get("MODEL_MODE", "sdturbo")

H = {"Authorization": f"Bearer {API_SECRET}", "Content-Type": "application/json"}

STYLE = (
    "stop-motion puppet made of sculpted clay and fabric, visible handmade "
    "fingerprints, miniature set with practical tungsten lighting, macro shot, "
    "shallow depth of field, cinematic film still, no text, no camera equipment"
)


# --------------------------------------------------------------------------
# Motor: diffusers (sin compilar stable-diffusion.cpp)
# --------------------------------------------------------------------------
_pipe = None


def _cargar_pipe():
    global _pipe
    if _pipe is not None:
        return _pipe
    import torch
    from diffusers import AutoPipelineForText2Image

    if MODEL_MODE == "sdturbo":
        model_id = "stabilityai/sd-turbo"
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        _pipe = AutoPipelineForText2Image.from_pretrained(
            model_id, torch_dtype=dtype, safety_checker=None
        )
        _pipe.set_progress_bar_config(disable=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _pipe.to(device)
        print(f"[motor] {model_id} en {device}", flush=True)
    else:
        raise SystemExit(
            f"MODEL_MODE={MODEL_MODE} no soportado en modo cloud pura. "
            "Usa 'sdturbo' (diffusers)."
        )
    return _pipe


def renderizar(tarea: dict) -> bytes:
    """Devuelve PNG en memoria. Nada toca disco: no hay disco persistente."""
    import torch
    from PIL import Image  # noqa: F401  (necesario para img2img)

    pipe = _cargar_pipe()
    prompt = f"{tarea['prompt']}, {STYLE}"
    W = int(os.environ.get("W", 512))
    Hh = int(os.environ.get("H", 288))

    gen = torch.Generator(device="cuda" if torch.cuda.is_available() else "cpu")
    gen.manual_seed(int(tarea["seed"]))

    # img2img: el intermedio hereda la identidad del keyframe
    if tarea.get("url_keyframe") and not tarea.get("es_keyframe"):
        ref = Image.open(io.BytesIO(requests.get(tarea["url_keyframe"], timeout=60).content))
        ref = ref.convert("RGB").resize((W, Hh))
        out = pipe(
            prompt=prompt,
            image=ref,
            strength=float(tarea.get("fuerza_img2img") or 0.55),
            num_inference_steps=4,
            guidance_scale=0.0,
            generator=gen,
        ).images[0]
    else:
        out = pipe(
            prompt=prompt,
            width=W,
            height=Hh,
            num_inference_steps=4,
            guidance_scale=0.0,
            generator=gen,
        ).images[0]

    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


# --------------------------------------------------------------------------
# Almacenamiento: Supabase Storage por HTTP
# --------------------------------------------------------------------------
def subir(png: bytes, escena: int, cuadro: int) -> str:
    key = f"escena_{escena:03d}/frame_{cuadro:04d}_{uuid.uuid4().hex[:6]}.png"
    r = requests.post(
        f"{SUPABASE_URL}/storage/v1/object/{BUCKET}/{key}",
        headers={
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "apikey": SUPABASE_KEY,
            "Content-Type": "image/png",
        },
        data=png,
        timeout=120,
    )
    r.raise_for_status()
    return f"{SUPABASE_URL}/storage/v1/object/public/{BUCKET}/{key}"


# --------------------------------------------------------------------------
# Bucle
# --------------------------------------------------------------------------
def main():
    print(f"[{WORKER_ID}] modo={MODEL_MODE} storage=supabase/{BUCKET}", flush=True)
    limite = time.time() + MAX_MINUTOS * 60
    hechos = 0

    while time.time() < limite:
        tarea = None
        try:
            r = requests.post(
                f"{ORCHESTRATOR_URL}/pedir-tarea", headers=H,
                json={"worker_id": WORKER_ID}, timeout=30,
            )
            if r.status_code in (429, 502, 503):
                print(f"orquestador {r.status_code}; reintento en 20 s", flush=True)
                time.sleep(20)
                continue
            r.raise_for_status()
            tarea = r.json()
            if not tarea:
                print(f"cola vacía ({hechos} hechos, quedan "
                      f"{int((limite-time.time())/60)} min). 60 s...", flush=True)
                time.sleep(60)
                continue

            t0 = time.time()
            png = renderizar(tarea)
            url = subir(png, tarea["escena"], tarea["cuadro"])
            dur = round(time.time() - t0, 1)

            c = requests.post(
                f"{ORCHESTRATOR_URL}/completar-tarea", headers=H,
                json={"id": tarea["id"], "url_imagen": url,
                      "worker_id": WORKER_ID, "duracion_seg": dur},
                timeout=30,
            )
            print(f"[{WORKER_ID}] esc {tarea['escena']} cuadro {tarea['cuadro']} "
                  f"{'KEYFRAME' if tarea['es_keyframe'] else 'intermedio'} "
                  f"en {dur} s → {url} (confirmado: {c.ok})", flush=True)
            hechos += 1

        except KeyboardInterrupt:
            break
        except Exception as e:  # noqa: BLE001
            print(f"Error: {e}", flush=True)
            if isinstance(tarea, dict) and tarea.get("id"):
                try:
                    requests.post(f"{ORCHESTRATOR_URL}/error-tarea", headers=H,
                                  json={"id": tarea["id"], "error": str(e)}, timeout=15)
                except Exception:  # noqa: BLE001
                    pass
            time.sleep(15)

    print(f"[{WORKER_ID}] fin del turno. Cuadros completados: {hechos}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
