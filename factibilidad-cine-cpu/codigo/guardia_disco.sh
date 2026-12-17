#!/bin/bash
# ============================================================================
# guardia_disco.sh — El corte de CUADROS SIN SUBIR
#
# El PDF original descarta el PNG después de renderizar. Si la subida falla,
# el fotograma se pierde PARA SIEMPRE. Este script vigila la carpeta de
# render y deja un .ok por cada cuadro YA CONFIRMADO en Supabase.
#
# Uso (en crontab del nodo):
#   */10 * * * *  /home/ubuntu/studio/guardia_disco.sh
# ============================================================================
set -euo pipefail
set -a; source "$HOME/studio/.env"; set +a
DIR="${FRAMES_DIR:-$HOME/studio/renders}"
KEEP="${KEEP_ORPHANS:-1}"   # 1 = deja los huérfanos (disco), 0 = bórralos avisando

mkdir -p "$DIR"
huerfanos=0
for f in "$DIR"/*.png; do
  [ -e "$f" ] || continue
  [ -e "${f%.png}.ok" ] && continue
  huerfanos=$((huerfanos + 1))
  if [ "$KEEP" = "1" ]; then
    echo "$(date -Is) HUÉRFANO SIN SUBIR: $f" >> "$DIR/huerfanos.log"
  else
    echo "$(date -Is) borrando huérfano: $f" >> "$DIR/huerfanos.log"
    rm -f "$f"
  fi
done

[ "$huerfanos" -eq 0 ] || {
  echo "$(date -Is) $huerfanos cuadro(s) sin confirmar" | tee -a "$DIR/huerfanos.log"
  echo "  → Revisa el .env del storage, relanza el worker y vuelve a intentarlo."
}
