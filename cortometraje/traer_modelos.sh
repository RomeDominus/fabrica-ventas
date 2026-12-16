#!/usr/bin/env bash
# Modelos que NO viven en el workspace (pesan más que todo el proyecto).
# Se bajan a /tmp: si se pierden, este script los repone en 10 segundos.
set -e
DESTINO="${1:-/tmp/w2l256.onnx}"
if [ ! -f "$DESTINO" ]; then
  echo "bajando wav2lip_256.onnx (204 MB)…"
  curl -sL -o "$DESTINO" \
    https://github.com/instant-high/wav2lip-onnx-256/releases/download/v1.0.0/wav2lip_256.onnx
fi
python3 - "$DESTINO" <<'PY'
import sys, os, onnxruntime as ort
ruta = sys.argv[1]
s = ort.InferenceSession(ruta, providers=["CPUExecutionProvider"])
print("modelo listo:", round(os.path.getsize(ruta)/1048576, 1), "MB")
for i in s.get_inputs():  print("  IN ", i.name, i.shape)
for o in s.get_outputs(): print("  OUT", o.name, o.shape)
PY
