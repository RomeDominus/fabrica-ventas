# -*- coding: utf-8 -*-
"""v2 del notebook LatentSync 1.5 para Kaggle T4: instalación filtrada (mediapipe retirado de PyPI)."""
import json

CELLS = []
def md(s): CELLS.append({"cell_type":"markdown","id":"md%d"%len(CELLS),"metadata":{},"source":s.splitlines(keepends=True)})
def code(s): CELLS.append({"cell_type":"code","id":"cd%d"%len(CELLS),"metadata":{},"source":s.splitlines(keepends=True),"outputs":[],"execution_count":None})

md("""# A-14 · Lip-sync Elena (LatentSync 1.5, T4) — v2

- `uv` falla en bloque si una versión no existe (`mediapipe==0.10.11` retirado de PyPI) → filtramos requirements.
- Comprobación de imports antes de inferir; fallback sin DeepCache.
""")

code(r'''import os, sys, json, time, math, subprocess, urllib.request, urllib.error
T0 = time.time()
BUCKET = "https://kxmmxatmbruutheyuelm.supabase.co/storage/v1/object/public/lipsync"
WORK = "/kaggle/working"
os.chdir(WORK)

def sh(cmd, check=True, timeout=7200):
    print("+", cmd[:250], flush=True)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    tail = (r.stdout or "")[-2000:]
    if tail: print(tail, flush=True)
    if r.returncode != 0:
        print("STDERR:", (r.stderr or "")[-3000:], flush=True)
        if check: raise RuntimeError(f"rc={r.returncode}: {cmd[:160]}")
    return r

print(sh("nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader", check=False).stdout)
print(sh("ls /kaggle/working | head -40", check=False).stdout)
''')

code('''# ---------- 1. jobs + insumos ----------
jobs = json.loads(urllib.request.urlopen(BUCKET + "/jobs.json", timeout=60).read())
print("jobs:", jobs, flush=True)
for j in jobs:
    for key, ext in (("face", ".jpg"), ("audio", ".mp3")):
        url = f"{BUCKET}/{j[key]}"; dst = f"{j['name']}_{key}{ext}"
        if not os.path.exists(dst):
            print("↓", url, flush=True); urllib.request.urlretrieve(url, dst)
if not os.path.isdir("LatentSync"):
    sh("git clone --depth 1 https://github.com/bytedance/LatentSync.git")
# limpiar venv viejo incompleto
sh("rm -rf venv310", check=False)
''')

code('''# ---------- 2. entorno py3.10 con uv ----------
sh("pip -q install uv 2>&1 | tail -1", check=False)
sh("uv venv venv310 --python 3.10 2>&1 | tail -1")
sh("uv pip install --python venv310/bin/python torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121 2>&1 | tail -2")

# requirements filtrados: fuera torch/torchvision (ya instalados), fuera mediapipe (retirado de PyPI; solo preprocess/eval)
lines = [l.strip() for l in open("LatentSync/requirements.txt") if l.strip() and not l.startswith("#")]
keep, drop = [], []
for l in lines:
    n = l.split("==")[0].strip().lower()
    if n in ("torch", "torchvision", "mediapipe") or l.startswith("--extra-index-url"):
        drop.append(l)
    else:
        keep.append(l)
print("DROP:", drop)
open("req_filtered.txt", "w").write("\\n".join(keep))
print("KEEP:", len(keep), "paquetes")
r = sh("uv pip install --python venv310/bin/python -r req_filtered.txt 2>&1 | tail -5", check=False)
print("rc install:", r.returncode)
''')

code('''# ---------- 3. verificación de imports ----------
probe = (
 "import torch, diffusers, transformers, decord, insightface, kornia, librosa, soundfile, omegaconf, ffmpeg, imageio, einops\\n"
 "print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.version.cuda)\\n"
 "import onnxruntime; print('ort', onnxruntime.__version__, onnxruntime.get_available_providers())\\n"
 "from diffusers import AutoencoderKL, DDIMScheduler\\n"
 "from DeepCache import DeepCacheSDHelper\\n"
 "from latentsync.models.unet import UNet3DConditionModel\\n"
 "from latentsync.pipelines.lipsync_pipeline import LipsyncPipeline\\n"
 "from latentsync.whisper.audio2feature import Audio2Feature\\n"
 "print('IMPORTS OK')\\n"
)
open("probe.py","w").write(probe)
r = sh('cd LatentSync && ../venv310/bin/python ../probe.py', check=False)
print("probe rc:", r.returncode)
if r.returncode != 0:
    # instalar lo que falte uno a uno según ModuleNotFoundError
    miss = [l.split("No module named")[1].strip().strip("'\\"") for l in (r.stderr or "").splitlines() if "No module named" in l]
    print("faltan:", miss)
    pipmap = {"cv2":"opencv-python-headless", "PIL":"pillow", "ffmpeg":"ffmpeg-python", "lws":"lws",
              "python_speech_features":"python_speech_features", "yaml":"pyyaml", "soundfile":"soundfile"}
    for m in set(miss):
        pkg = pipmap.get(m, m)
        sh(f"uv pip install --python venv310/bin/python {pkg} 2>&1 | tail -1", check=False)
    r = sh('cd LatentSync && ../venv310/bin/python ../probe.py', check=False)
    print("probe rc tras instalar faltantes:", r.returncode)
''')

code('''# ---------- 4. pesos ----------
os.makedirs("checkpoints/whisper", exist_ok=True)
def dl_hf(repo, path, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print("ya existe", dst, os.path.getsize(dst)//1048576, "MB"); return
    url = f"https://huggingface.co/{repo}/resolve/main/{path}?download=true"
    print("↓", url, flush=True); t = time.time()
    sh(f"curl -L --retry 3 -sS -o '{dst}' '{url}'", timeout=3600)
    print(dst, os.path.getsize(dst)//1048576, "MB", round(time.time()-t), "s", flush=True)
dl_hf("ByteDance/LatentSync-1.5", "whisper/tiny.pt", "checkpoints/whisper/tiny.pt")
dl_hf("ByteDance/LatentSync-1.5", "latentsync_unet.pt", "checkpoints/latentsync_unet.pt")
''')

code('''# ---------- 5. parches ----------
p = "LatentSync/scripts/inference.py"
src = open(p).read()
if "get_device_capability()[0] > 7" in src:
    src = src.replace("get_device_capability()[0] > 7", "get_device_capability()[0] >= 7")
    open(p, "w").write(src); print("PARCHE fp16 aplicado")
assert ">= 7" in open(p).read(), "parche fp16 no aplicado"
print([l.strip() for l in open(p).read().splitlines() if "fp16_supported =" in l])
fa = "LatentSync/latentsync/utils/face_detector.py"
s = open(fa).read()
if 'providers=["CUDAExecutionProvider"]' in s:
    s = s.replace('providers=["CUDAExecutionProvider"]', 'providers=["CUDAExecutionProvider","CPUExecutionProvider"]')
    open(fa, "w").write(s); print("face_detector: fallback CPU añadido")
''')

code('''# ---------- 6. bases ----------
def probe_dur(p):
    return float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{p}"').stdout.strip().splitlines()[-1])
for j in jobs:
    name = j["name"]; base = f"{name}_base.mp4"
    adur = probe_dur(f"{name}_audio.mp3")
    t = min(30, math.ceil(adur) + 1)
    if not os.path.exists(base):
        sh(f'ffmpeg -y -loglevel error -loop 1 -framerate 25 -i {name}_face.jpg -t {t} -c:v libx264 -pix_fmt yuv420p -crf 16 {base}')
    print(name, "audio", round(adur,2), "s · base", t, "s", flush=True)
''')

code('''# ---------- 7. inferencia ----------
def infer(name, steps, gs, deepcache=True):
    out_raw = f"{name}_ls_raw.mp4"
    if os.path.exists(out_raw): os.remove(out_raw)
    dc = " --enable_deepcache" if deepcache else ""
    cmd = (f'cd LatentSync && ../venv310/bin/python -m scripts.inference '
           f'--unet_config_path configs/unet/stage2.yaml '
           f'--inference_ckpt_path {WORK}/checkpoints/latentsync_unet.pt '
           f'--inference_steps {steps} --guidance_scale {gs}{dc} '
           f'--video_path {WORK}/{name}_base.mp4 --audio_path {WORK}/{name}_audio.mp3 '
           f'--video_out_path {WORK}/{out_raw} --temp_dir {WORK}/temp_{name} --seed 1247')
    t1 = time.time()
    r = sh(cmd, check=False, timeout=5400)
    print(name, "rc", r.returncode, "en", round(time.time()-t1,1), "s", flush=True)
    return r.returncode == 0 and os.path.exists(out_raw)

for j in jobs:
    name = j["name"]; steps = int(j.get("steps", 20)); gs = float(j.get("guidance", 1.5))
    ok = infer(name, steps, gs, deepcache=True)
    if not ok:
        print("reintento SIN deepcache…", flush=True)
        ok = infer(name, steps, gs, deepcache=False)
    if not ok:
        print("FALLO DEFINITIVO", name, flush=True); continue
    adur = probe_dur(f"{name}_audio.mp3")
    out = f"{name}_lipsync.mp4"
    sh(f'ffmpeg -y -loglevel error -i {name}_ls_raw.mp4 -t {adur:.3f} -an -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p {out}')
    print("OK", name, os.path.getsize(out)//1024, "KB", flush=True)
print(sh("ls -la /kaggle/working/*.mp4", check=False).stdout)
''')

code('''# ---------- 8. subir ----------
UPLOADS = json.loads(r\'\'\'__UPLOADS__\'\'\')
for name, url in UPLOADS.items():
    f = f"{name}_lipsync.mp4"
    if not os.path.exists(f):
        print("no existe", f); continue
    data = open(f, "rb").read()
    req = urllib.request.Request(url, data=data, method="PUT", headers={"Content-Type": "video/mp4"})
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            print("↑", name, len(data)//1024, "KB →", resp.status, resp.read()[:120], flush=True)
    except urllib.error.HTTPError as e:
        print("subida ERR", name, e.code, e.read()[:200], flush=True)
print("TOTAL", round(time.time()-T0,1), "s", flush=True)
print("FIN OK", flush=True)
''')

uploads = open('/home/user/lipsync/uploads_signed.json').read().strip()
for c in CELLS:
    if c['cell_type']=='code':
        c['source'] = [l.replace('__UPLOADS__', uploads) for l in c['source']]

nb = {"cells": CELLS,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
open('/home/user/lipsync/a14_lipsync_v2.ipynb','w').write(json.dumps(nb, ensure_ascii=False))
print("v2: celdas", len(CELLS), "bytes", len(json.dumps(nb, ensure_ascii=False)))
