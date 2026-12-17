#!/usr/bin/env python3
"""MEJORAR UNA PLACA CON REAL-ESRGAN EN CPU (Hugging Face, ONNX).

Qué es: `RealESR_Gx4_fp16.onnx` (SRVGGNetCompact, Real-ESRGAN general, BSD-3-Clause) del
repo `Zakyrie/best-image-upscale-models`. 2,4 MB, corre en `onnxruntime` con
`CPUExecutionProvider` — no hace falta GPU.

Medido en esta máquina (CPU, 18-dic-2026), sobre un recorte de 512×512 de una placa del
carrusel:
    · 512² → 2048² en **8,9 s**
    · nitidez (varianza del laplaciano a 2048²): Lanczos **2,5** vs Real-ESRGAN **21,8**
    · a la vista: la escarcha y los bordes de la hoja conservan textura, en lugar de
      quedarse en manchas suaves.

Dónde SÍ y dónde NO:
    · SÍ para **placas, pósters y miniaturas** (una imagen, se puede esperar 1-2 minutos).
    · NO para vídeo: 445 fotogramas × 9 teselas ≈ 10 horas por pieza de 18 s.

El modelo NO se guarda en el taller (presupuesto de 128 MB): va en /tmp y se descarga solo.
"""
from __future__ import annotations

import os
import sys
import time
import urllib.request

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw

MODELO = "/tmp/up/RealESR_Gx4_fp16.onnx"
URL = ("https://huggingface.co/Zakyrie/best-image-upscale-models/resolve/main/"
       "RealESR_Gx4_fp16.onnx")
# 256 y no 512: esta máquina tiene ~945 MB libres y una tesela de 512 sale a 2048² float32
# (~50 MB) con la arena de onnxruntime creciendo: el proceso moría por memoria a la 2.ª tesela.
TESELA = 256
SOLAPE = 24


def modelo() -> ort.InferenceSession:
    if not os.path.exists(MODELO):
        os.makedirs(os.path.dirname(MODELO), exist_ok=True)
        print(f"  · descargando el modelo ({URL})")
        urllib.request.urlretrieve(URL, MODELO)
    opciones = ort.SessionOptions()
    opciones.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    opciones.enable_cpu_mem_arena = False   # sin arena, la memoria se libera en cada tesela
    opciones.enable_mem_pattern = False
    return ort.InferenceSession(MODELO, sess_options=opciones,
                                providers=["CPUExecutionProvider"])


def _teselas(lado: int) -> list[int]:
    """Origen de cada tesela: se solapan para que no se vea la costura."""
    fuera, x = [], 0
    while True:
        if x + TESELA >= lado:
            fuera.append(max(0, lado - TESELA))
            break
        fuera.append(x)
        x += TESELA - SOLAPE
    return fuera


def ampliar(ruta: str, salida: str, escala: int = 2) -> dict:
    """Amplía una placa x4 y la devuelve a `escala`× con Lanczos (sin inventar tamaño)."""
    im = Image.open(ruta).convert("RGB")
    W, H = im.size
    s = modelo()
    # el lienzo se crea YA al tamaño final (2×), no a 4×: el de 4320x5400 pedía 70 MB y el
    # proceso moría por memoria. Cada tesela se reduce antes de pegarla.
    destino = Image.new("RGB", (W * escala, H * escala))
    xs, ys = _teselas(W), _teselas(H)
    t0 = time.time()
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            trozo = im.crop((x, y, x + TESELA, y + TESELA))
            a = np.asarray(trozo).astype(np.float32) / 255.0
            xin = np.transpose(a, (2, 0, 1))[None]
            y_out = s.run(None, {"input": xin})[0]
            o = np.clip(np.transpose(y_out[0], (1, 2, 0)), 0, 1)
            trozo_grande = Image.fromarray((o * 255).round().astype(np.uint8))
            del y_out, o, xin
            t = trozo_grande.resize((TESELA * escala, TESELA * escala), Image.LANCZOS)
            # fundido en el solape: sin esto se ve una raya donde empieza cada tesela
            mascara = Image.new("L", t.size, 255)
            dm = ImageDraw.Draw(mascara)
            paso = max(1, SOLAPE * escala)
            for k in range(paso):
                a = int(255 * k / paso)
                if x > 0:
                    dm.line([(k, 0), (k, t.height)], fill=a)
                if x + TESELA < W:
                    dm.line([(t.width - 1 - k, 0), (t.width - 1 - k, t.height)], fill=a)
                if y > 0:
                    dm.line([(0, k), (t.width, k)], fill=a)
                if y + TESELA < H:
                    dm.line([(0, t.height - 1 - k), (t.width, t.height - 1 - k)], fill=a)
            destino.paste(t, (x * escala, y * escala), mascara)
            del trozo_grande, t, mascara
            print(f"    tesela {j * len(xs) + i + 1}/{len(xs) * len(ys)} "
                  f"({x},{y}) {time.time() - t0:.0f} s")
    final = destino
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    final.save(salida, quality=92, optimize=True)
    return dict(salida=salida, w=final.width, h=final.height,
                mb=round(os.path.getsize(salida) / 1048576, 2),
                segundos=round(time.time() - t0, 1))


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    origen = sys.argv[1]
    salida = sys.argv[2] if len(sys.argv) > 2 else origen.replace(".jpg", "_2x.jpg")
    escala = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    d = ampliar(origen, salida, escala)
    print(f"✓ {d['salida']} · {d['w']}x{d['h']} · {d['mb']} MB · {d['segundos']} s")


if __name__ == "__main__":
    main()
