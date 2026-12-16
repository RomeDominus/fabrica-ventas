#!/usr/bin/env python3
"""
CONSTRUCTOR DEL KERNEL DE GPU — mete las placas y los audios dentro del kernel.

Un kernel de Kaggle no puede leer archivos de esta máquina: o se sube un dataset, o los
datos van dentro del propio notebook. Van dentro (base64): son 570 KB de placas y 360 KB
de voz, y así no hay dependencias externas ni pasos manuales.

Uso:
    python3 kaggle/construir_kernel.py         # genera kaggle/fabrica_gpu.py
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORT = os.path.join(RAIZ, "cortometraje")
PLACAS = [
    ("mara_medio", "plates2/mara_medio.jpg", (571, 147, 168, 168)),
    ("barman", "plates/s7_barman.jpg", (640, 30, 380, 530)),
    ("mara_final", "plates2/mara_final.jpg", (432, 38, 523, 523)),
]
LINEAS = [
    ("mara_medio", "¿Viste a mi hermano? Se llama Tomás.", "es-CR-MariaNeural"),
    ("barman", "Su camioneta está afuera. Eso ya lo vi.", "es-CR-JuanNeural"),
    ("mara_final", "Tomás no toma café.", "es-CR-MariaNeural"),
]

CABEZA = '''#!/usr/bin/env python3
"""
KERNEL GPU — SadTalker (audio → cabeza que habla) sobre las placas del corto.

Por qué este kernel existe: en el sandbox de la fábrica no hay GPU, y aunque Wav2Lip en
ONNX funciona en CPU (0,28 s/fotograma), los modelos que de verdad cambian el resultado
—SadTalker, LivePortrait, LatentSync, Real-ESRGAN— piden GPU. Kaggle la da gratis.

Qué hace:
1. Instala SadTalker y sus pesos.
2. Decodifica las placas y los audios que van incrustados aquí abajo.
3. Genera, por cada réplica, un vídeo de cara hablando (512, alineado, estable).
4. Empaqueta todo en /kaggle/working/resultado.zip y escribe un resumen.

La fábrica se queda con la parte barata (paralaje 2.5D, montaje, grano) y le pasa a la
GPU solo lo caro (la cara). El resultado vuelve como parches de cara que se pegan solo
en boca y barbilla, igual que ya hace Wav2Lip en CPU.
"""
import base64, json, os, subprocess, sys, zipfile

TRABAJO = "/kaggle/working"
SAD = os.path.join(TRABAJO, "SadTalker")
ENTRADA = os.path.join(TRABAJO, "entrada")
SALIDA = os.path.join(TRABAJO, "salida")

ACTIVOS = __ACTIVOS__


def sh(cmd, cwd=None, check=False):
    print("$", " ".join(cmd)[:200], flush=True)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0 and check:
        print(r.stdout[-1500:], r.stderr[-1500:], flush=True)
        raise RuntimeError("falló: " + " ".join(cmd)[:120])
    return r


def preparar():
    os.makedirs(ENTRADA, exist_ok=True)
    os.makedirs(SALIDA, exist_ok=True)
    for nombre, datos in ACTIVOS.items():
        ruta = os.path.join(ENTRADA, nombre)
        with open(ruta, "wb") as f:
            f.write(base64.b64decode(datos))
        print("activo:", nombre, os.path.getsize(ruta), "B", flush=True)


def instalar_sadtalker():
    if not os.path.isdir(SAD):
        sh(["git", "clone", "--depth", "1", "https://github.com/OpenTalker/SadTalker", SAD], check=True)
    # torchvision nuevo rompió el import que usa basicsr: parche clásico y conocido
    for base in ("/opt/conda/lib/python3.11/site-packages",
                 "/usr/local/lib/python3.11/site-packages",
                 "/opt/conda/lib/python3.10/site-packages"):
        f = os.path.join(base, "basicsr", "data", "degradations.py")
        if os.path.exists(f):
            with open(f) as fh:
                t = fh.read()
            t = t.replace("from torchvision.transforms.functional_tensor import rgb_to_grayscale",
                          "from torchvision.transforms.functional import rgb_to_grayscale")
            with open(f, "w") as fh:
                fh.write(t)
            print("parche aplicado a", f, flush=True)
    sh([sys.executable, "-m", "pip", "install", "-q", "--no-input",
        "face_alignment", "imageio-ffmpeg", "librosa", "basicsr", "facexlib",
        "gfpgan", "yacs", "av", "safetensors"], check=False)
    pesos = os.path.join(SAD, "checkpoints")
    if not os.path.isdir(pesos) or len(os.listdir(pesos)) < 3:
        sh(["bash", "scripts/download_models.sh"], cwd=SAD, check=False)


def generar():
    trabajos = json.loads(ACTIVOS["__trabajos__"].decode())
    hechos = []
    for t in trabajos:
        nombre = t["nombre"]
        placa = os.path.join(ENTRADA, t["placa"])
        audio = os.path.join(ENTRADA, t["audio"])
        destino = os.path.join(SALIDA, nombre)
        os.makedirs(destino, exist_ok=True)
        cmd = [sys.executable, "inference.py",
               "--driven_audio", audio, "--source_image", placa,
               "--result_dir", destino, "--preprocess", "crop",
               "--still", "--enhancer", "gfpgan", "--size", "512"]
        r = sh(cmd, cwd=SAD)
        ok = r.returncode == 0
        if not ok:
            print("SadTalker falló, reintento sin enhancer:", r.stderr[-400:], flush=True)
            cmd = [c for c in cmd if c not in ("--enhancer", "gfpgan")]
            r = sh(cmd, cwd=SAD)
            ok = r.returncode == 0
        hechos.append({"nombre": nombre, "ok": ok, "detalle": (r.stdout or r.stderr)[-400:]})
    return hechos


def empaquetar(hechos):
    zip_path = os.path.join(TRABAJO, "resultado.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as z:
        for raiz, _, archivos in os.walk(SALIDA):
            for a in archivos:
                p = os.path.join(raiz, a)
                z.write(p, os.path.relpath(p, TRABAJO))
        z.writestr("resumen.json", json.dumps(hechos, ensure_ascii=False, indent=1))
    print("LISTO:", zip_path, round(os.path.getsize(zip_path) / 1048576, 1), "MB", flush=True)
    print("CONTENIDO:", [h["nombre"] for h in hechos if h["ok"]], flush=True)


def main():
    print(subprocess.run(["nvidia-smi"], capture_output=True, text=True).stdout, flush=True)
    preparar()
    instalar_sadtalker()
    hechos = generar()
    empaquetar(hechos)


if __name__ == "__main__":
    main()
'''


def b64(ruta: str) -> str:
    with open(ruta, "rb") as f:
        return base64.b64encode(f.read()).decode()


def construir() -> str:
    activos: dict[str, str] = {}
    trabajos = []
    tmp = tempfile.mkdtemp()
    for nombre, rel, _caja in PLACAS:
        ext = os.path.splitext(rel)[1]
        activos[f"{nombre}{ext}"] = b64(os.path.join(CORT, rel))
    # audios: se regeneran aquí para que el kernel sea autosuficiente
    try:
        import asyncio
        import edge_tts
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        for i, (nombre, texto, voz) in enumerate(LINEAS):
            mp3, wav = os.path.join(tmp, f"l{i}.mp3"), os.path.join(tmp, f"l{i}.wav")
            asyncio.run(edge_tts.Communicate(texto, voz).save(mp3))
            subprocess.run([ff, "-y", "-loglevel", "error", "-i", mp3, "-ar", "16000", "-ac", "1",
                            "-af", "loudnorm=I=-16:TP=-1.5", wav], check=True)
            activos[f"{nombre}.wav"] = b64(wav)
            placa = [p for p in PLACAS if p[0] == nombre][0][1]
            trabajos.append({"nombre": nombre, "placa": os.path.basename(placa),
                             "audio": f"{nombre}.wav", "texto": texto})
    except Exception as e:
        print("aviso: no se pudieron generar los audios (", e, ") — el kernel los pedirá igual")

    activos["__trabajos__"] = base64.b64encode(
        json.dumps(trabajos, ensure_ascii=False).encode()).decode()
    cuerpo = CABEZA.replace("__ACTIVOS__", repr(activos))
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fabrica_gpu.py")
    with open(destino, "w", encoding="utf-8") as f:
        f.write(cuerpo)
    print("kernel generado:", destino,
          round(os.path.getsize(destino) / 1048576, 2), "MB ·", len(trabajos), "trabajos")
    return destino


if __name__ == "__main__":
    construir()
