# ============================================================================
# bootstrap_oracle.sh — Nodo 24/7 gratis en Oracle Cloud Always Free (A1 ARM)
#
# LÍMITES REALES 2026 (Oracle recortó el free tier en junio de 2026):
#   - 2 OCPUs + 12 GB de RAM (antes eran 4/24). 1 o 2 VMs.
#   - 200 GB de block storage. 10 TB de salida/mes.
#   - Reclamación por inactividad: se considera "idle" si durante 7 días el
#     percentil 95 de CPU < 20%, red < 20% y RAM < 20% (solo shapes A1).
#     Traducido al worker: NO lo tengas parado; renderizando superas el 20%
#     de CPU solo. Con SD-Turbo a 512×288 en 2 núcleos, la CPU va al 100%.
#   - Cuenta sin actividad 30 días → puede ser suspendida. Entra al panel
#     cada poco.
#
# Uso (dentro de la VM, como ubuntu):
#   curl -sLO <raw-url>/bootstrap_oracle.sh && bash bootstrap_oracle.sh
# ============================================================================
set -euo pipefail

MODE="${1:-lite}"        # lite = SD-Turbo (lo que cabe en 2 OCPU/12 GB)

echo "=== [1/5] Dependencias ==="
sudo apt-get update -qq
sudo apt-get install -y -qq build-essential cmake git wget curl python3-pip \
                            libopenblas-dev rclone tmux

echo "=== [2/5] Swap de 4 GB (12 GB de RAM + swap evita OOM del compilador) ==="
if [ ! -f /swapfile ]; then
  sudo fallocate -l 4G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi

echo "=== [3/5] Código del worker ==="
mkdir -p "$HOME/studio" && cd "$HOME/studio"
if [ ! -f worker.py ]; then
  echo "FALTA worker.py en $HOME/studio (sube el repo primero)"
  exit 1
fi
chmod +x setup_and_run.sh

echo "=== [4/5] Credenciales ==="
cat > "$HOME/studio/.env" <<'ENVEOF'
# Rellena estos valores (chmod 600):
ORCHESTRATOR_URL=https://TU-WORKER.tu-usuario.workers.dev
API_SECRET=CAMBIA_ESTO
MODEL_MODE=lite
STORAGE_BACKEND=gdrive
RCLONE_REMOTE=gdrive
# Ojo con la config de rclone: al crear el remote de Drive, autoriza con la
# cuenta correcta y copia el bloque del remote a ~/.config/rclone/rclone.conf
ENVEOF
chmod 600 "$HOME/studio/.env"
echo "→ Edita $HOME/studio/.env y configura rclone (rclone config)."
echo "  SIN eso el worker no puede subir imágenes y no arrancará."

echo "=== [5/5] Arranque persistente en tmux ==="
cat > "$HOME/studio/run.sh" <<'RUNEOF'
#!/bin/bash
set -a; source "$HOME/studio/.env"; set +a
cd "$HOME/studio"
exec ./setup_and_run.sh "${MODEL_MODE:-lite}"
RUNEOF
chmod +x "$HOME/studio/run.sh"

echo
echo "Listo. Ahora:"
echo "  1) tmux new -s cine"
echo "  2) ./run.sh"
echo "  3) Ctrl+B, luego D  → el worker sigue aunque cierres la sesión SSH"
echo
echo "Aviso Oracle: mantén el nodo trabajando (renderizando), entra al panel"
echo "de vez en cuando y guarda copias de las imágenes FUERA de Oracle."
