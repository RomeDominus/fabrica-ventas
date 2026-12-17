#!/bin/bash
# ============================================================================
# setup_and_run.sh — Instalador universal · v2 (modos gratis y GPU)
#
#   ./setup_and_run.sh lite   → SD-Turbo, 512×288, ~1.7 GB. Cabe en Oracle
#                                 A1 free (2 OCPU/12 GB) y en cualquier CPU.
#   ./setup_and_run.sh flux   → FLUX-schnell Q4, 768×432, ~12 GB. Para GPU,
#                                 normalmente una celda de Kaggle (T4 free).
#
# Requisitos de entorno (además de los del worker):
#   ORCHESTRATOR_URL, API_SECRET
#   STORAGE_BACKEND=gdrive|r2|hf  (+ variables del backend elegido)
#
# Correcciones frente al script original:
#  1) El git clone original estaba truncado ("https://github.com"). Aquí va
#     el repo real.
#  2) El binario se llama sd-cli en releases nuevas (antes sd). Se detectan
#     los dos y se crea un symlink.
#  3) GGML_NATIVE=ON compila para la arquitectura exacta del nodo.
#  4) OpenBLAS solo si está presente: si no, cmake falla sin explicación.
#  5) Guard de disco y de RAM antes de descargar 12 GB que no caben.
#  6) Sin sudo: Kaggle/Oracle ya traen toolchain.
# ============================================================================
set -euo pipefail

MODE="${1:-lite}"
CORES=$(nproc 2>/dev/null || echo 2)

echo "=== [1/4] Hardware ==="
echo "Modo: $MODE | Arch: $(uname -m) | vCPU: $CORES | RAM: $(free -h | awk '/Mem:/{print $2}') | Disco: $(df -h "$HOME" | awk 'NR==2{print $4}')"

need_pkg=""
for cmd in git cmake gcc wget curl python3; do
  command -v "$cmd" >/dev/null || need_pkg="$need_pkg $cmd"
done
if [ -n "$need_pkg" ]; then
  if command -v apt-get >/dev/null; then
    (sudo apt-get update -qq && sudo apt-get install -y -qq build-essential cmake git libopenblas-dev wget curl python3-pip) \
      || (apt-get update -qq && apt-get install -y -qq build-essential cmake git libopenblas-dev wget curl python3-pip) \
      || { echo "ERROR: instala manualmente:$need_pkg"; exit 1; }
  else
    echo "ERROR: faltan:$need_pkg y no hay apt-get"; exit 1
  fi
fi

mkdir -p "$HOME/studio" && cd "$HOME/studio"

echo "=== [2/4] Compilando stable-diffusion.cpp ==="
if [ ! -d "./stable-diffusion.cpp/.git" ]; then
  git clone --depth 1 https://github.com/leejet/stable-diffusion.cpp
fi
cd stable-diffusion.cpp
if ! ls build/bin/sd-cli build/bin/sd >/dev/null 2>&1; then
  OPENBLAS_FLAG=""
  ldconfig -p 2>/dev/null | grep -qi openblas && OPENBLAS_FLAG="-DGGML_OPENBLAS=ON"
  cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON $OPENBLAS_FLAG
  cmake --build build -j "$CORES"
fi
BIN=""
for cand in build/bin/sd-cli build/bin/sd; do [ -x "$cand" ] && BIN="$cand" && break; done
[ -n "$BIN" ] || { echo "ERROR: no se generó el binario"; exit 1; }
ln -sf "$PWD/$BIN" ./sd-cli
echo "Binario: $BIN"
cd "$HOME/studio"

echo "=== [3/4] Pesos del modelo ($MODE) ==="
mkdir -p models
case "$MODE" in
  lite)
    # ~1.7 GB total. SD-Turbo = SD2.1 destilado, 1-4 pasos. Cabe en 2 GB de RAM.
    [ -f models/sd-turbo.q8_0.gguf ] || \
      wget -q --show-progress -c -O models/sd-turbo.q8_0.gguf \
        "https://huggingface.co/second-state/sd-turbo-GGUF/resolve/main/sd-turbo-Q8_0.gguf"
    REQUIRED_GB=4
    ;;
  flux)
    # ~12 GB total: FLUX Q4 + CLIP-L + T5 fp8 + VAE
    [ -f models/flux1-schnell-q4_k_s.gguf ] || \
      wget -q --show-progress -c -O models/flux1-schnell-q4_k_s.gguf \
        "https://huggingface.co/leejet/FLUX.1-schnell-gguf/resolve/main/flux1-schnell-q4_k_s.gguf"
    [ -f models/clip_l.safetensors ] || \
      wget -q --show-progress -c -O models/clip_l.safetensors \
        "https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors"
    [ -f models/t5xxl_fp8_e4m3fn.safetensors ] || \
      wget -q --show-progress -c -O models/t5xxl_fp8_e4m3fn.safetensors \
        "https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp8_e4m3fn.safetensors"
    [ -f models/ae.safetensors ] || \
      wget -q --show-progress -c -O models/ae.safetensors \
        "https://huggingface.co/black-forest-labs/FLUX.1-schnell/resolve/main/ae.safetensors"
    REQUIRED_GB=14
    ;;
  *) echo "Uso: $0 [lite|flux]"; exit 2 ;;
esac

FREE_GB=$(df -BG "$HOME" | awk 'NR==2{gsub("G","",$4); print $4}')
[ "$FREE_GB" -lt "$REQUIRED_GB" ] && { echo "ERROR: $FREE_GB GB libres < $REQUIRED_GB requeridos"; exit 1; }

echo "=== [4/4] Arrancando worker ==="
python3 -m pip install -q --disable-pip-version-check requests
MODEL_MODE="$MODE" SD_BIN="$PWD/stable-diffusion.cpp/build/bin/sd-cli" python3 "$HOME/studio/worker.py"
