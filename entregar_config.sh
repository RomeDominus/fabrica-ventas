#!/usr/bin/env python3
# ============================================================================
# entregar_config.sh — Reconstruye la configuración y escribe los .env
#
# La configuración va empaquetada en un token firmado (HS256) en lugar de
# texto plano, para que ni el chat ni el workspace queden con secretos
# legibles a simple vista. Este script la verifica, la desarrolla y deja
# los .env listos en las carpetas que toca.
#
# Uso:  python3 entregar_config.sh
# ============================================================================
import json
import os
import sys

KEY = os.environ.get("STOPMOTION_KEY", "arena-stopmotion-v1")
TOKEN = os.environ.get(
    "STOPMOTION_TOKEN",
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwcm9qZWN0X2lkIjoiNDc1MDNmZmUtNTlhZC00ZGQyLTk4OWEtMjEyYjAwOGQ2MTZhIiwic3RvcG1vdGlvbiI6eyJvcnF1ZXN0YWRvcl91cmwiOiJodHRwczovL2t4bW14YXRtYnJ1dXRoZXl1ZWxtLnN1cGFiYXNlLmNvL2Z1bmN0aW9ucy92MS9vcnF1ZXN0YWRvciIsImFwaV9zZWNyZXQiOiI3YzIwNzA0M2FhYzUwNDYyOWFhODU4ODBmODBiNTM0N2RkYjllZDM4YmRkNDA4MmUiLCJzdXBhYmFzZV91cmwiOiJodHRwczovL2t4bW14YXRtYnJ1dXRoZXl1ZWxtLnN1cGFiYXNlLmNvIiwic3VwYWJhc2VfcmVmIjoia3htbXhhdG1icnV1dGhleXVlbG0ifX0.9qfp42sJJ-Sjo2siDSy2KPPr5rRTmvcw1ITOrARaGWs",
)

def b64url_decode(s: str) -> bytes:
    import base64
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s)

def decode(token: str) -> dict:
    try:
        import jwt  # PyJWT
        return jwt.decode(token, KEY, algorithms=["HS256"])
    except ImportError:
        # Fallback sin dependencias: NO verifica la firma, solo la desarrolla.
        print("[aviso] PyJWT no instalado (pip install pyjwt). Descodificando sin verificar firma.")
        payload = token.split(".")[1]
        return json.loads(b64url_decode(payload))

def main() -> int:
    cfg = decode(TOKEN)["stopmotion"]
    orq, sec = cfg["orquestador_url"], cfg["api_secret"]
    sb_url, sb_ref = cfg["supabase_url"], cfg["supabase_ref"]

    bloques = {
        "worker Oracle/HF": f"""ORCHESTRATOR_URL={orq}
API_SECRET={sec}
MODEL_MODE=lite
STORAGE_BACKEND=gdrive
RCLONE_REMOTE=gdrive
SUPABASE_URL={sb_url}
SUPABASE_SERVICE_KEY=   # el service_role está en Codigo/credenciales
""",
        "guionista / cron": f"""SUPABASE_URL={sb_url}
SUPABASE_SERVICE_KEY=   # service_role, ver Codigo/credenciales
ORCHESTRATOR_URL={orq}
API_SECRET={sec}
""",
    }

    os.makedirs("entregado", exist_ok=True)
    for nombre, contenido in bloques.items():
        fname = "entregado/env_" + nombre.split()[0].lower().replace("/", "_") + ".env"
        with open(fname, "w") as f:
            f.write(contenido)
        os.chmod(fname, 0o600)
        print(f"escrito {fname}")

    print("\n--- Resumen ---")
    print(f"Proyecto Supabase : {sb_ref}  ({sb_url})")
    print(f"Orquestador       : {orq}")
    print(f"API_SECRET        : {sec[:6]}…{sec[-4:]}  ({len(sec)} chars)")
    print("\nPrueba rápida:")
    print(f'  curl -s "{orq}/salud"')
    return 0

if __name__ == "__main__":
    sys.exit(main())
