#!/usr/bin/env python3
"""
worker_cloud.py — Agente trabajador agnóstico de motor y de nube · v4

Corre IGUAL en GitHub Actions, en un notebook de Kaggle o en cualquier host
con Python. Sin rutas locales, sin rclone, sin credenciales interactivas.

Variables de entorno:
  ORCHESTRATOR_URL, API_SECRET              (orquestador)
  SUPABASE_URL, SUPABASE_SERVICE_KEY        (bucket de imágenes)
  BUCKET=cuadros
  ENGINE=sdcpp|diffusers                    (motor de render)
  SD_BIN=...                                (solo ENGINE=sdcpp)
  MODEL=...                                 (solo ENGINE=sdcpp)
  W=512 H=288 STEPS=4
  MAX_MINUTOS=330                           (ventana de trabajo del job)
  WORKER_ID=...                             (opcional)
"""
import io
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid

import requests

ORCHESTRATOR_URL = os.environ["ORCHESTRATOR_URL"].rstrip("/")
API_SECRET = os.environ["API_SECRET"]
SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
BUCKET = os.environ.get("BUCKET", "cuadros")
ENGINE = os.environ.get("ENGINE", "diffusers")
W = int(os.environ.get("W", 512))
H = int(os.environ.get("H", 288))
STEPS = int(os.environ.get("STEPS", 4))
MAX_MINUTOS = float(os.environ.get("MAX_MINUTOS", 330))
WORKER_ID = os.environ.get(
    "WORKER_ID", f"{socket.gethostname()}-{os.getpid()}-{uuid.uuid4().hex[:4]}"
)

HDR = {"Authorization": f"Bearer {API_SECRET}", "Content-Type": "application/json"}
STYLE = (
    "stop-motion puppet made of sculpted clay and fabric, visible handmade "
    "fingerprints, miniature set with practical tungsten lighting, macro shot, "
    "shallow depth of field, cinematic film still, no text, no camera equipment"
)

# ===========================================================================
# MOTOR A — stable-diffusion.cpp (binario compilado, rápido en CPU)
# ===========================================================================
def _render_sdcpp(tarea: dict) -> bytes:
    sd_bin = os.environ.get("SD_BIN", "/opt/sdcpp/build/bin/sd-cli")
    model = os.environ.get("MODEL", "/opt/models/sd-turbo-q8_0.gguf")
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "f.png")
        args = [
            sd_bin, "-m", model,
            "-p", f"{tarea['prompt']}, {STYLE}",
            "--cfg-scale", "1.0", "--steps", str(STEPS),
            "-W", str(W), "-H", str(H),
            "--seed", str(tarea["seed"]),
            "--threads", str(os.cpu_count() or 4),
            "-o", out,
        ]
        if tarea.get("url_keyframe") and not tarea.get("es_keyframe"):
            ref = os.path.join(tmp, "ref.png")
            with open(ref, "wb") as f:
                f.write(requests.get(tarea["url_keyframe"], timeout=90).content)
            args += ["-i", ref, "--strength", str(tarea.get("fuerza_img2img") or 0.55)]
        subprocess.run(args, check=True, timeout=1800,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(out, "rb") as f:
            return f.read()


# ===========================================================================
# MOTOR B — diffusers (puro pip, sin compilar)
# ===========================================================================
_pipe = None


def _pipe_diffusers():
    global _pipe
    if _pipe is not None:
        return _pipe
    import torch
    from diffusers import AutoPipelineForText2Image

    dtype = torch.float16 if torch.cuda.is_available() else torch.float32
    _pipe = AutoPipelineForText2Image.from_pretrained(
        "stabilityai/sd-turbo", torch_dtype=dtype, safety_checker=None
    )
    _pipe.set_progress_bar_config(disable=True)
    _pipe.to("cuda" if torch.cuda.is_available() else "cpu")
    return _pipe


def _render_diffusers(tarea: dict) -> bytes:
    import torch
    from PIL import Image

    pipe = _pipe_diffusers()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    gen = torch.Generator(device=device).manual_seed(int(tarea["seed"]))
    prompt = f"{tarea['prompt']}, {STYLE}"

    if tarea.get("url_keyframe") and not tarea.get("es_keyframe"):
        raw = requests.get(tarea["url_keyframe"], timeout=90).content
        ref = Image.open(io.BytesIO(raw)).convert("RGB").resize((W, H))
        img = pipe(prompt=prompt, image=ref,
                   strength=float(tarea.get("fuerza_img2img") or 0.55),
                   num_inference_steps=STEPS, guidance_scale=0.0,
                   generator=gen).images[0]
    else:
        img = pipe(prompt=prompt, width=W, height=H,
                   num_inference_steps=STEPS, guidance_scale=0.0,
                   generator=gen).images[0]

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def renderizar(tarea: dict) -> bytes:
    return _render_sdcpp(tarea) if ENGINE == "sdcpp" else _render_diffusers(tarea)


# ===========================================================================
# Almacenamiento: Supabase Storage
# ===========================================================================
def subir(png: bytes, escena: int, cuadro: int) -> str:
    key = f"escena_{escena:03d}/frame_{cuadro:04d}_{uuid.uuid4().hex[:6]}.png"
    r = requests.post(
        f"{SUPABASE_URL}/storage/v1/object/{BUCKET}/{key}",
        headers={"Authorization": f"Bearer {SUPABASE_KEY}",
                 "apikey": SUPABASE_KEY, "Content-Type": "image/png"},
        data=png, timeout=120,
    )
    r.raise_for_status()
    return f"{SUPABASE_URL}/storage/v1/object/public/{BUCKET}/{key}"


# ===========================================================================
# Bucle
# ===========================================================================
def main() -> int:
    print(f"[{WORKER_ID}] engine={ENGINE} {W}x{H} steps={STEPS} "
          f"ventana={MAX_MINUTOS} min", flush=True)
    limite = time.time() + MAX_MINUTOS * 60
    hechos = errores = 0

    while time.time() < limite:
        tarea = None
        try:
            r = requests.post(f"{ORCHESTRATOR_URL}/pedir-tarea", headers=HDR,
                              json={"worker_id": WORKER_ID}, timeout=30)
            if r.status_code in (429, 502, 503):
                time.sleep(15)
                continue
            r.raise_for_status()
            tarea = r.json()
            if not tarea:
                print(f"cola vacía ({hechos} hechos). Fin del turno.", flush=True)
                break

            t0 = time.time()
            png = renderizar(tarea)
            url = subir(png, tarea["escena"], tarea["cuadro"])
            dur = round(time.time() - t0, 1)
            requests.post(f"{ORCHESTRATOR_URL}/completar-tarea", headers=HDR,
                          json={"id": tarea["id"], "url_imagen": url,
                                "worker_id": WORKER_ID, "duracion_seg": dur},
                          timeout=30)
            hechos += 1
            print(f"✓ esc {tarea['escena']:03d} cu {tarea['cuadro']:04d} "
                  f"{'KEY' if tarea['es_keyframe'] else 'int'} {dur}s ({hechos})",
                  flush=True)
        except Exception as e:  # noqa: BLE001
            errores += 1
            print(f"✗ {type(e).__name__}: {e}", flush=True)
            if isinstance(tarea, dict) and tarea.get("id"):
                try:
                    requests.post(f"{ORCHESTRATOR_URL}/error-tarea", headers=HDR,
                                  json={"id": tarea["id"], "error": str(e)[:400]},
                                  timeout=15)
                except Exception:  # noqa: BLE001
                    pass
            time.sleep(10)

    print(f"[{WORKER_ID}] resumen: {hechos} cuadros, {errores} errores, "
          f"{int((time.time() - (limite - MAX_MINUTOS*60))/60)} min", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
