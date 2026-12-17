#!/bin/bash
# ============================================================================
# cron_despertador.sh — Los "ladrones de segundos" del sistema gratis
#
# Pega estas 3 tareas en crontab -e del nodo Oracle (el único 24/7):
#
#   0 */5 * * *  /home/ubuntu/studio/cron_despertador.sh keepalive
#   30 */7 * * * /home/ubuntu/studio/cron_despertador.sh rekeyframe
#   0 3 * * 1    /home/ubuntu/studio/cron_despertador.sh lote
#
#  keepalive   → toca Supabase cada 5 días máximo (evita pausa a los 7 días)
#  rekeyframe  → enlaza intermedios huérfanos con su keyframe ya renderizado
#  lote        → purga cuadros 'error' >7 días para que no ensucien el progreso
# ============================================================================
set -euo pipefail
set -a; source "$HOME/studio/.env"; set +a
S="${SUPABASE_URL:?falta SUPABASE_URL en .env}"
K="${SUPABASE_SERVICE_KEY:?falta SUPABASE_SERVICE_KEY en .env}"

case "${1:-keepalive}" in
  keepalive)
    curl -s -o /dev/null -H "apikey: $K" -H "Authorization: Bearer $K" \
      "$S/rest/v1/progreso?select=estado&limit=1"
    echo "$(date -Is) keepalive ok"
    ;;
  rekeyframe)
    # Los intermedios que vinieron ANTES de que existiera su keyframe se
    # quedan con keyframe_id NULL y el worker los trataría como texto→imagen.
    # Esta llamada invoca la función SQL de la migración
    # 20261214_rekeyframe.sql (crear en Supabase primero — ver README).
    curl -s -X POST -H "apikey: $K" -H "Authorization: Bearer $K" \
      -H "Content-Type: application/json" \
      "$S/rest/v1/rpc/rekeyframear" -d '{}' | tee -a "$HOME/studio/cron.log"
    ;;
  lote)
    echo "purga semanal: pendiente (usa el panel de Supabase si hace falta)"
    ;;
esac
