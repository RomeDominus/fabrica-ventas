# ============================================================================
# worker_kaggle.py — Nodo de cómputo 100% en la nube (Kaggle, $0)
#
# Pega este archivo COMO SCRIPT de un Kaggle Notebook (o súbelo como kernel).
# En Kaggle: Settings → Accelerator = GPU T4 x2 · Internet = ON
#            Add-ons → Secrets:
#              ORCHESTRATOR_URL, API_SECRET, SUPABASE_URL, SUPABASE_SERVICE_KEY
#
# Qué hace: pide cuadros a la Edge Function, los renderiza con SD-Turbo
# (diffusers, ~1.5 GB), los sube a Supabase Storage y marca 'listo'.
# Se apaga solo a los MAX_MINUTOS para no quemar la cuota semanal (30 h).
# ============================================================================

import io
import os
import socket
import time
import uuid

import requests

# ---- Config ---------------------------------------------------------------
ORCHESTRATOR_URL = os.environ["ORCHESTRATOR_URL"].rstrip("/")
API_SECRET = os.environ["API_SECRET"]
SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
BUCKET = os.environ.get("BUCKET", "cuadros")
W = int(os.environ.get("W", 512))
H = int(os.environ.get("H", 288))
STEPS = int(os.environ.get("STEPS", 4))
MAX_MINUTOS = float(os.environ.get("MAX_MINUTOS", 660))

WORKER_ID = f"kaggle-{socket.gethostname()}-{uuid.uuid4().hex[:6]}"
HDR = {"Authorization": f"Bearer {API_SECRET}", "Content-Type": "application/json"}
STYLE = (
    "stop-motion puppet made of sculpted clay and fabric, visible handmade "
    "fingerprints, miniature set with practical tungsten lighting, macro shot, "
    "shallow depth of field, cinematic film still, no text, no camera equipment"
)

# ---- Motor ----------------------------------------------------------------
import torch
from diffusers import AutoPipelineForText2Image
from PIL import Image

device = "cuda" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if device == "cuda" else torch.float32
pipe = AutoPipelineForText2Image.from_pretrained(
    "stabilityai/sd-turbo", torch_dtype=dtype, safety_checker=None
)
pipe.set_progress_bar_config(disable=True)
pipe.to(device)
print(f"[motor] sd-turbo en {device} · {W}x{H} · {STEPS} pasos", flush=True)


def renderizar(tarea: dict) -> bytes:
    gen = torch.Generator(device=device).manual_seed(int(tarea["seed"]))
    prompt = f"{tarea['prompt']}, {STYLE}"

    if tarea.get("url_keyframe") and not tarea.get("es_keyframe"):
        ref = Image.open(io.BytesIO(requests.get(tarea["url_keyframe"], timeout=90).content))
        ref = ref.convert("RGB").resize((W, H))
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


# ---- Bucle ----------------------------------------------------------------
print(f"[{WORKER_ID}] listo. Ventana de {MAX_MINUTOS} min.", flush=True)
limite = time.time() + MAX_MINUTOS * 60
hechos = 0

while time.time() < limite:
    tarea = None
    try:
        r = requests.post(f"{ORCHESTRATOR_URL}/pedir-tarea", headers=HDR,
                          json={"worker_id": WORKER_ID}, timeout=30)
        if r.status_code in (429, 502, 503):
            print(f"orquestador {r.status_code}, reintento 20 s", flush=True)
            time.sleep(20)
            continue
        r.raise_for_status()
        tarea = r.json()
        if not tarea:
            print(f"cola vacía ({hechos} hechos). 60 s...", flush=True)
            time.sleep(60)
            continue

        t0 = time.time()
        png = renderizar(tarea)
        url = subir(png, tarea["escena"], tarea["cuadro"])
        dur = round(time.time() - t0, 1)
        requests.post(f"{ORCHESTRATOR_URL}/completar-tarea", headers=HDR,
                      json={"id": tarea["id"], "url_imagen": url,
                            "worker_id": WORKER_ID, "duracion_seg": dur},
                      timeout=30)
        print(f"✓ esc {tarea['escena']} cuadro {tarea['cuadro']} "
              f"({'KEY' if tarea['es_keyframe'] else 'int'}) {dur}s → {url}", flush=True)
        hechos += 1
    except Exception as e:  # noqa: BLE001
        print(f"Error: {e}", flush=True)
        if isinstance(tarea, dict) and tarea.get("id"):
            try:
                requests.post(f"{ORCHESTRATOR_URL}/error-tarea", headers=HDR,
                              json={"id": tarea["id"], "error": str(e)}, timeout=15)
            except Exception:  # noqa: BLE001
                pass
        time.sleep(15)

print(f"[{WORKER_ID}] turno terminado: {hechos} cuadros", flush=True)
