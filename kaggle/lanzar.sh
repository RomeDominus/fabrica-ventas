#!/usr/bin/env bash
# Lanza el kernel de GPU en Kaggle, espera y se trae el resultado.
# Requisito: ~/.privado/kaggle.json (Kaggle → Account → Create New Token).
set -e
cd "$(dirname "$0")"
TOKEN="${KAGGLE_JSON:-/home/user/.privado/kaggle.json}"
if [ ! -f "$TOKEN" ]; then
  echo "FALTA el token: copiá kaggle.json en $TOKEN"
  echo "  Kaggle → tu foto → Settings → API → Create New Token"
  exit 1
fi
python3 -m pip install -q --no-cache-dir kaggle 2>/dev/null || true
export KAGGLE_CONFIG_DIR=/home/user/.config-kaggle
mkdir -p "$KAGGLE_CONFIG_DIR" && cp "$TOKEN" "$KAGGLE_CONFIG_DIR/kaggle.json"
USUARIO=$(python3 -c "import json;print(json.load(open('$TOKEN'))['username'])")
echo "usuario: $USUARIO"
python3 - "$USUARIO" <<'PY'
import json, sys
m = json.load(open('kernel-metadata.json'))
m['id'] = f"{sys.argv[1]}/fabrica-stopmotion-gpu"
json.dump(m, open('kernel-metadata.json', 'w'), indent=2)
print("metadata →", m['id'])
PY
python3 kaggle/construir_kernel.py 2>/dev/null || python3 construir_kernel.py
echo "empujando el kernel…"
kaggle kernels push -p .
echo "esperando el estado (esto tarda: la GPU arranca en 1-3 min)…"
for i in $(seq 1 60); do
  ESTADO=$(kaggle kernels status "$USUARIO/fabrica-stopmotion-gpu" 2>/dev/null | tail -1)
  echo "  [$i] $ESTADO"
  case "$ESTADO" in *complete*|*error*|*cancel*) break;; esac
  sleep 30
done
echo "bajando resultado…"
kaggle kernels output "$USUARIO/fabrica-stopmotion-gpu" -p /home/user/kaggle/salida_gpu
ls -la /home/user/kaggle/salida_gpu
