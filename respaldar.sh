#!/usr/bin/env bash
# RESPALDO + LIMPIEZA — ritual obligatorio después de cada entrega.
# Uso:  bash respaldar.sh
set -euo pipefail
cd /home/user
FECHA=$(date +%Y-%m-%d)
DEST=_respaldo_tmp
mkdir -p "$DEST"

echo "== 1. Empaquetando código y documentos =="
tar czf "$DEST/codigo_$FECHA.tgz" \
  --exclude=build --exclude=salidas --exclude=.git --exclude=__pycache__ \
  --exclude=node_modules --exclude=_respaldo_tmp --exclude=.privado \
  --exclude='*.pyc' --exclude='*.mp4' --exclude='*.jpg' --exclude='*.png' .
tar czf "$DEST/claves_$FECHA.tgz" .privado factibilidad-cine-cpu/.privado 2>/dev/null || true
ls -lh "$DEST" | tail -3

echo "== 2. Limpieza de regenerables =="
rm -rf build/audio build/canvas2 build/clips build/material 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true
rm -rf .pytest_cache */__pycache__ */*/__pycache__ */*/*/__pycache__ 2>/dev/null || true
rm -rf fabrica_ventas/build/spot_tmp 2>/dev/null || true

echo "== 3. Presupuesto (límite duro: 128 MB / 10.000 archivos) =="
USADO=$(du -sm --exclude=build --exclude=.git . | cut -f1)
FICHEROS=$(find . -path ./build -prune -o -type f -print | wc -l)
echo "   ${USADO} MB de 128 MB · ${FICHEROS} archivos de 10.000"
if [ "$USADO" -gt 100 ]; then
  echo "   ⚠  PASADO DE PESO. Recomprime vídeos de salidas/ antes de seguir:"
  echo "      ffmpeg -i in.mp4 -c:v libx264 -crf 27 -preset fast -c:a aac -b:a 112k -movflags +faststart out.mp4"
fi

echo "== 4. Pendiente: subir a Dropbox (lo hace el agente) =="
echo "   $DEST/codigo_$FECHA.tgz  →  /FabricaStopMotion/$FECHA/"
echo "   $DEST/claves_$FECHA.tgz  →  /FabricaStopMotion/$FECHA/"
echo "   salidas/*.mp4            →  /FabricaStopMotion/$FECHA/videos/"
