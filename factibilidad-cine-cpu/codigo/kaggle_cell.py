# ============================================================================
# kaggle_cell.py — Pega TODO este bloque en una celda de Kaggle (GPU T4 FREE)
#
# Por qué Kaggle: GPU T4 gratis (30 h/semana), entorno ya con git/gcc/cmake,
# y el modo "Save & Run All" ejecuta sin tu PC (ojo: no es 24/7; se pausa
# por inactividad de la sesión de Kaggle, pero las 9 h de una ejecución
# programada sí sirven para una tanda de keyframes).
#
# Requisito: los valores de abajo (URL, secret, storage). Sí, van en el
# notebook tal cual: Kaggle no expone "secrets" en CPU/GPU notebooks
# gratuitos de forma estable para este uso. NO subas este notebook público.
# ============================================================================

# --- 1. Configuración -------------------------------------------------------
ORCHESTRATOR_URL = "https://TU-WORKER.tu-usuario.workers.dev"
API_SECRET       = "CAMBIA_ESTO"
STORAGE_BACKEND  = "hf"                    # hf = Hugging Face (sin tarjeta)
HF_TOKEN         = "hf_..."                # token con permiso de escritura
HF_REPO          = "tu-usuario/stopmotion-frames"

# --- 2. Instalar piezas -----------------------------------------------------
!pip install -q requests huggingface_hub
!cd /kaggle/working && \
  git clone --depth 1 https://github.com/leejet/stable-diffusion.cpp 2>/dev/null || true
!cd /kaggle/working/stable-diffusion.cpp && \
  cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON && \
  cmake --build build -j$(nproc) 2>&1 | tail -5

# --- 3. Pesos FLUX (~12 GB). Kaggle tiene ~20 GB de disco, justo de sobra --
!mkdir -p /kaggle/working/models && cd /kaggle/working/models && \
  (test -f flux1-schnell-q4_k_s.gguf || \
   wget -q --show-progress -c -O flux1-schnell-q4_k_s.gguf \
     https://huggingface.co/leejet/FLUX.1-schnell-gguf/resolve/main/flux1-schnell-q4_k_s.gguf) && \
  (test -f clip_l.safetensors || \
   wget -q -c -O clip_l.safetensors \
     https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors) && \
  (test -f t5xxl_fp8_e4m3fn.safetensors || \
   wget -q -c -O t5xxl_fp8_e4m3fn.safetensors \
     https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp8_e4m3fn.safetensors) && \
  (test -f ae.safetensors || \
   wget -q -c -O ae.safetensors \
     https://huggingface.co/black-forest-labs/FLUX.1-schnell/resolve/main/ae.safetensors)

# --- 4. Lanzar el worker (bloquea la celda; es lo que quieres) --------------
import os, subprocess
os.environ.update(
    ORCHESTRATOR_URL=ORCHESTRATOR_URL,
    API_SECRET=API_SECRET,
    MODEL_MODE="flux",
    STORAGE_BACKEND=STORAGE_BACKEND,
    HF_TOKEN=HF_TOKEN,
    HF_REPO=HF_REPO,
    SD_BIN="/kaggle/working/stable-diffusion.cpp/build/bin/sd-cli",
)
# Descarga worker.py del repo (o pégalo arriba como celda aparte)
subprocess.run(["wget", "-q", "-O", "/kaggle/working/worker.py",
                f"{ORCHESTRATOR_URL}/worker.py"])  # si no lo tienes ya
subprocess.run(["python3", "/kaggle/working/worker.py"], check=False)
