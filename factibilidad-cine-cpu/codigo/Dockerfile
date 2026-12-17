# ============================================================================
# Dockerfile — Worker stop-motion para Hugging Face Spaces (contenedor privado)
#
# HF free da 2 vCPU / 16 GB RAM / 50 GB de disco EFÍMERO. Ojo: el disco
# persistente en Spaces es de PAGO; en free, al despertar el Space se
# re-descargan los pesos. Por eso este Dockerfile usa MODEL_MODE=lite
# (SD-Turbo, 1.7 GB) y NO flux (12 GB se re-descargan cada arranque).
#
# Además: los Spaces free se duermen tras ~48 h sin peticiones HTTP. Para
# mantenerlo despierto, apunta un monitor gratis (UptimeRobot, 5 min) a la
# URL pública del Space. Es una solución de "segundo nodo", no la columna.
#
# Deploy:
#   1) Crea un Space PRIVADO: SDK = Docker → "Blank"
#   2) Settings → Secretos: ORCHESTRATOR_URL, API_SECRET (+ storage)
#   3) Sube este Dockerfile, setup_and_run.sh y worker.py
# ============================================================================
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    STUDIO=/data/studio \
    MODEL_MODE=lite \
    STORAGE_BACKEND=gdrive

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential cmake git wget curl ca-certificates python3 python3-pip \
      libopenblas-dev rclone libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --no-cache-dir requests

# /data es el punto de montaje del disco persistente del Space.
# Los pesos se quedan ahí: el segundo arranque ya no descarga nada.
WORKDIR /data/studio
RUN mkdir -p /data/studio/models

COPY setup_and_run.sh worker.py /data/studio/
RUN chmod +x /data/studio/setup_and_run.sh

EXPOSE 7860
# El puerto 7860 es obligatorio para que HF reconozca la app como viva.
RUN printf 'import http.server,threading\n\
class H(http.server.BaseHTTPRequestHandler):\n\
    def do_GET(self):\n\
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")\n\
    def log_message(self,*a): pass\n\
threading.Thread(target=lambda: http.server.HTTPServer(("0.0.0.0",7860),H).serve_forever(),daemon=True).start()\n\
import runpy; runpy.run_path("/data/studio/worker.py", run_name="__main__")\n' > /data/studio/boot.py

CMD ["python3", "/data/studio/boot.py"]
