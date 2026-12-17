# -*- coding: utf-8 -*-
"""Genera el script de notebook de Kaggle para lip-sync con LatentSync 1.5 (T4 16GB, fp16 forzado)."""
NOTEBOOK_PY = r'''# =====================================================================
# A-14 LIPSYNC · Kaggle T4 (16 GB) · LatentSync 1.5 · 256px · fp16
# Entrada : Supabase bucket "lipsync" (público): {JOBS: face.jpg, audio.mp3}
# Salida  : sube <name>.mp4 por URL firmada (x-upsert) al mismo bucket
# =====================================================================
import os, sys, json, time, math, subprocess, urllib.request

BUCKET_PUB = "https://kxmmxatmbruutheyuelm.supabase.co/storage/v1/object/public/lipsync"
JOBS_URL = BUCKET_PUB + "/jobs.json"        # [{"name","face","audio","steps","guidance"}]
UPLOADS  = json.loads(os.environ.get("LS_UPLOADS", "{}"))  # name -> signed upload url

def sh(cmd, check=True):
    print("+", cmd[:200], flush=True)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-3000:])
    if r.returncode != 0:
        print(r.stderr[-4000:])
        if check: raise RuntimeError(f"rc={r.returncode}: {cmd[:120]}")
    return r

def dl(url, path):
    print("↓", url.split("/")[-1], flush=True)
    urllib.request.urlretrieve(url, path)

def upload(name, path):
    url = UPLOADS[name]
    data = open(path, "rb").read()
    req = urllib.request.Request(url, data=data, method="PUT", headers={"Content-Type": "video/mp4"})
    with urllib.request.urlopen(req, timeout=300) as r:
        print("↑", name, len(data)//1024, "KB ->", r.status, r.read()[:120], flush=True)

# ---------- 0. entorno ----------
T0 = time.time()
print("GPU:", sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", check=False).stdout)
os.makedirs("checkpoints/whisper", exist_ok=True)
WORK = "/kaggle/working" if os.path.isdir("/kaggle/working") else os.getcwd()

# ---------- 1. descargar jobs + insumos ----------
jobs = json.loads(urllib.request.urlopen(JOBS_URL, timeout=60).read())
print("jobs:", jobs, flush=True)
for j in jobs:
    dl(f"{BUCKET_PUB}/{j['face']}", f"{j['name']}_face.jpg")
    dl(f"{BUCKET_PUB}/{j['audio']}", f"{j['name']}_audio.mp3")

# ---------- 2. repo + pesos ----------
if not os.path.isdir("LatentSync"):
    sh("git clone --depth 1 https://github.com/bytedance/LatentSync.git")
sh("pip -q install 'huggingface_hub[hf_transfer]' imageio-ffmpeg 2>&1 | tail -1", check=False)
os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
sh("hf download ByteDance/LatentSync-1.5 whisper/tiny.pt --local-dir checkpoints")
sh("hf download ByteDance/LatentSync-1.5 latentsync_unet.pt --local-dir checkpoints")
print("pesos:", sh("du -sh checkpoints/*", check=False).stdout, flush=True)

# ---------- 3. parche fp16 en T4 (capability 7.5 -> el código oficial usa fp32) ----------
p = "LatentSync/scripts/inference.py"
src = open(p).read()
if "get_device_capability()[0] > 7" in src:
    src = src.replace("get_device_capability()[0] > 7", "get_device_capability()[0] >= 7")
    open(p, "w").write(src)
    print("PARCHE fp16 aplicado (capability >= 7)", flush=True)
assert ">= 7" in open(p).read()

# ---------- 4. preparar vídeo desde la foto (25 fps) ----------
for j in jobs:
    name = j["name"]
    vid = f"{name}_base.mp4"
    sh(f'ffmpeg -y -loglevel error -loop 1 -framerate 25 -i {name}_face.jpg -t 30 -c:v libx264 -pix_fmt yuv420p -crf 16 {vid}')
    # duración del audio
    d = sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 {name}_audio.mp3').stdout.strip().splitlines()[-1]
    print(name, "audio dur", d, flush=True)

# ---------- 5. inferencia por job ----------
for j in jobs:
    name = j["name"]; steps = int(j.get("steps", 20)); gs = float(j.get("guidance", 1.5))
    adur = float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 {name}_audio.mp3').stdout.strip().splitlines()[-1])
    # el vídeo base debe cubrir el audio -> recortar a duración audio + colchón
    t_v = min(30, math.ceil(adur) + 1)
    out_raw = f"{name}_ls_raw.mp4"
    cmd = (f'cd LatentSync && python -m scripts.inference --unet_config_path configs/unet/stage2.yaml '
           f'--inference_ckpt_path {WORK}/checkpoints/latentsync_unet.pt '
           f'--inference_steps {steps} --guidance_scale {gs} --enable_deepcache '
           f'--video_path {WORK}/{name}_base.mp4 --audio_path {WORK}/{name}_audio.mp3 '
           f'--video_out_path {WORK}/{out_raw} --temp_dir {WORK}/temp_{name} --seed 1247')
    t1 = time.time(); sh(cmd); print(name, "inferencia", round(time.time()-t1, 1), "s", flush=True)
    # recortar a la duración exacta del audio y recomprimir
    out = f"{name}_lipsync.mp4"
    sh(f'ffmpeg -y -loglevel error -i {out_raw} -t {adur:.3f} -an -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p {out}')
    print(name, "listo", round(os.path.getsize(out)/1024), "KB", flush=True)
    try:
        upload(name, out)
    except Exception as e:
        print("upload FAIL", name, e, flush=True)

print("TOTAL", round(time.time()-T0, 1), "s", flush=True)
'''

if __name__ == "__main__":
    import json
    print(json.dumps({"len": len(NOTEBOOK_PY)}))
    open('/home/user/lipsync/notebook_body.py','w').write(NOTEBOOK_PY)
