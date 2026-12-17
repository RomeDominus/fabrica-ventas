# -*- coding: utf-8 -*-
"""Genera el .ipynb completo de LatentSync 1.5 para Kaggle T4."""
import json

CELLS = []
def md(s): CELLS.append({"cell_type":"markdown","id":"md%d"%len(CELLS),"metadata":{},"source":s.splitlines(keepends=True)})
def code(s): CELLS.append({"cell_type":"code","id":"cd%d"%len(CELLS),"metadata":{},"source":s.splitlines(keepends=True),"outputs":[],"execution_count":None})

md("""# A-14 · Lip-sync de las dos frases de Elena — LatentSync 1.5 (T4) · $0

- Bucket público: `https://kxmmxatmbruutheyuelm.supabase.co/storage/v1/object/public/lipsync`
- Lee `jobs.json` → `II13` (lágrima/estudio) y `V4` (almacén)
- Resultado: sube `<name>_lipsync.mp4` por URL firmada (x-upsert) al mismo bucket
- Notas: T4 = capability (7,5): se parchea `get_device_capability()[0] > 7` → `>= 7` para forzar fp16
""")

code(r'''import os, sys, json, time, math, subprocess, urllib.request, urllib.error
T0 = time.time()
BUCKET = "https://kxmmxatmbruutheyuelm.supabase.co/storage/v1/object/public/lipsync"
WORK = "/kaggle/working"
os.chdir(WORK)

def sh(cmd, check=True, timeout=7200):
    print("+", cmd[:250], flush=True)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    tail = (r.stdout or "")[-2500:]
    if tail: print(tail, flush=True)
    if r.returncode != 0:
        print("STDERR:", (r.stderr or "")[-4000:], flush=True)
        if check: raise RuntimeError(f"rc={r.returncode}: {cmd[:160]}")
    return r

print(sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", check=False).stdout)
''')

code('''# ---------- 1. jobs + insumos ----------
jobs = json.loads(urllib.request.urlopen(BUCKET + "/jobs.json", timeout=60).read())
print("jobs:", jobs, flush=True)
import shutil
for j in jobs:
    for key, ext in (("face", ".jpg"), ("audio", ".mp3")):
        url = f"{BUCKET}/{j[key]}"
        dst = f"{j['name']}_{key}{ext}"
        if not os.path.exists(dst):
            print("↓", url, flush=True)
            urllib.request.urlretrieve(url, dst)
print(sorted(os.listdir(".")))
''')

code('''# ---------- 2. repo ----------
if not os.path.isdir("LatentSync"):
    sh("git clone --depth 1 https://github.com/bytedance/LatentSync.git")
print(sh("ls LatentSync | head -30", check=False).stdout)
''')

code('''# ---------- 3. entorno Python 3.10 con uv (torch 2.5.1+cu121) ----------
if not os.path.isdir("venv310"):
    sh("pip -q install uv")
    sh("uv venv venv310 --python 3.10 2>&1 | tail -2")
    sh("uv pip install --python venv310/bin/python torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121 2>&1 | tail -3")
    sh("uv pip install --python venv310/bin/python -r LatentSync/requirements.txt 2>&1 | tail -4")
    sh("uv pip install --python venv310/bin/python imageio-ffmpeg 2>&1 | tail -1")
print(sh("venv310/bin/python -c \\"import torch, decord, diffusers, insightface, onnxruntime; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.version.cuda); print('ort', onnxruntime.__version__, onnxruntime.get_available_providers())\\"", check=False).stdout)
print(sh("venv310/bin/python -c \\"import decord; print('decord', decord.__version__ if hasattr(decord,'__version__') else 'ok')\\"", check=False).stdout)
''')

code('''# ---------- 4. pesos LatentSync 1.5 ----------
os.makedirs("checkpoints/whisper", exist_ok=True)
def dl_hf(repo, path, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print("ya existe", dst, os.path.getsize(dst)//1024, "KB"); return
    url = f"https://huggingface.co/{repo}/resolve/main/{path}?download=true"
    print("↓", url, flush=True)
    t = time.time()
    sh(f"curl -L --retry 3 -sS -o '{dst}' '{url}'", timeout=3600)
    print(dst, os.path.getsize(dst)//1024//1024, "MB", round(time.time()-t), "s", flush=True)
dl_hf("ByteDance/LatentSync-1.5", "whisper/tiny.pt", "checkpoints/whisper/tiny.pt")
dl_hf("ByteDance/LatentSync-1.5", "latentsync_unet.pt", "checkpoints/latentsync_unet.pt")
print(sh("ls -la checkpoints checkpoints/whisper", check=False).stdout)
''')

code('''# ---------- 5. parche fp16 para T4 (capability 7,5) ----------
p = "LatentSync/scripts/inference.py"
src = open(p).read()
if "get_device_capability()[0] > 7" in src:
    src = src.replace("get_device_capability()[0] > 7", "get_device_capability()[0] >= 7")
    open(p, "w").write(src); print("PARCHE aplicado")
else:
    print("parche: ya estaba o cambió el código ->", "get_device_capability" in src)
print([l for l in open(p).read().splitlines() if "fp16_supported" in l])
# insightface: que use CPU si CUDAExecutionProvider falla
fa = "LatentSync/latentsync/utils/face_detector.py"
s = open(fa).read()
if 'providers=["CUDAExecutionProvider"]' in s:
    s = s.replace('providers=["CUDAExecutionProvider"]', 'providers=["CUDAExecutionProvider","CPUExecutionProvider"]')
    open(fa, "w").write(s); print("face_detector: providers con fallback CPU")
''')

code('''# ---------- 6. bases de vídeo (25 fps) y duraciones ----------
def probe_dur(p):
    return float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{p}"').stdout.strip().splitlines()[-1])
for j in jobs:
    name = j["name"]
    base = f"{name}_base.mp4"
    adur = probe_dur(f"{name}_audio.mp3")
    t = min(30, math.ceil(adur) + 1)
    if not os.path.exists(base):
        sh(f'ffmpeg -y -loglevel error -loop 1 -framerate 25 -i {name}_face.jpg -t {t} -c:v libx264 -pix_fmt yuv420p -crf 16 {base}')
    print(name, "audio", round(adur,2), "s · base", t, "s", flush=True)
''')

code('''# ---------- 7. inferencia LatentSync ----------
for j in jobs:
    name = j["name"]; steps = int(j.get("steps", 20)); gs = float(j.get("guidance", 1.5))
    adur = probe_dur(f"{name}_audio.mp3")
    out_raw = f"{name}_ls_raw.mp4"
    t1 = time.time()
    cmd = (f'cd LatentSync && ../venv310/bin/python -m scripts.inference '
           f'--unet_config_path configs/unet/stage2.yaml '
           f'--inference_ckpt_path {WORK}/checkpoints/latentsync_unet.pt '
           f'--inference_steps {steps} --guidance_scale {gs} --enable_deepcache '
           f'--video_path {WORK}/{name}_base.mp4 --audio_path {WORK}/{name}_audio.mp3 '
           f'--video_out_path {WORK}/{out_raw} --temp_dir {WORK}/temp_{name} --seed 1247')
    r = sh(cmd, check=False, timeout=5400)
    print(name, "rc", r.returncode, "en", round(time.time()-t1,1), "s", flush=True)
    if r.returncode != 0 or not os.path.exists(out_raw):
        print("FALLO", name, "-> sigo con el siguiente", flush=True); continue
    out = f"{name}_lipsync.mp4"
    sh(f'ffmpeg -y -loglevel error -i {out_raw} -t {adur:.3f} -an -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p {out}')
    print("OK", name, os.path.getsize(out)//1024, "KB", flush=True)
print(sh("ls -la /kaggle/working/*.mp4", check=False).stdout)
''')

code('''# ---------- 8. subir resultados (URLs firmadas inyectadas en este notebook) ----------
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

uploads = open('/home/user/lipsync/uploads_signed.json').read()
for c in CELLS:
    if c['cell_type']=='code':
        c['source'] = [l.replace('__UPLOADS__', uploads.strip()) for l in c['source']]

nb = {"cells": CELLS,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
open('/home/user/lipsync/a14_lipsync.ipynb','w').write(json.dumps(nb, ensure_ascii=False))
print("celdas:", len(CELLS), "bytes:", len(json.dumps(nb)))
