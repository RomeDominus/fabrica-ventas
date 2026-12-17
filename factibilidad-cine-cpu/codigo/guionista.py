#!/usr/bin/env python3
"""
guionista.py — Convierte una idea en el storyboard técnico completo.

Idea (1 frase) → API de Gemini (free tier) → guion escena-por-escena →
planificación de keyframes (1 keyframe cada 8 cuadros) → llena Supabase.

Requisitos:
  pip install google-genai supabase
Variables:
  GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY

Diseño:
  * Numeración de cuadros: escena * 1000 + pose_idx * 8 + k  → única por escena.
  * Cada pose de 8 cuadros = 1 keyframe (k=0) + 7 intermedios img2img.
  * Los intermedios se enlazan al id REAL del keyframe después del upsert.
  * Los "cuadros" solo llevan prompt de POSICIÓN/ACCIÓN. El estilo, material y
    luz van en el cliente (worker.py) para no duplicar tokens.
"""
import json
import os
import random

from google import genai
from supabase import create_client

CUADROS_POR_KEYFRAME = 8   # 1 render nuevo cada 8 cuadros; el resto img2img

PROMPT_SISTEMA = """Eres director técnico de stop-motion miniatures.
Devuelve SOLO JSON válido, sin markdown, con este esquema:
{"titulo": "...", "escenas": [{"numero": 1, "descripcion": "...",
  "poses": ["pose 1", "pose 2", "pose 3", "pose 4"]}]}
Reglas:
- 3 a 8 escenas, 4 poses clave por escena.
- Cada "pose" describe SOLO la postura/acción/expresión del personaje y del
  objeto en cuadro (cinemática, no estilo ni material).
- Español, conciso, sin nombres de marcas de cámaras ni de películas."""


def planificar_keyframes(pose: str, escena: int, pose_idx: int) -> list:
    """Filas de una pose: 1 keyframe + 7 intermedios (misma seed base)."""
    filas, base_seed = [], random.randint(0, 2**32 - 1)
    inicio = escena * 1000 + pose_idx * CUADROS_POR_KEYFRAME
    for k in range(CUADROS_POR_KEYFRAME):
        filas.append({
            "escena": escena,
            "cuadro": inicio + k,
            "es_keyframe": k == 0,
            # Solo columnas REALES de la tabla (PostgREST rechaza las demás)
            "fuerza_img2img": 0.0 if k == 0 else round(0.35 + k * 0.02, 2),
            "prompt": pose if k == 0 else f"{pose}, slight motion, following through",
            "seed": base_seed,
            "estado": "pendiente",
            "keyframe_id": None,   # se enlaza tras el upsert (abajo)
        })
    return filas, inicio


def genera_guion(idea: str) -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    resp = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=f"{PROMPT_SISTEMA}\n\nIDEA: {idea}",
    )
    return json.loads(resp.text)


def main():
    idea = os.environ.get("IDEA") or input("Idea en una frase: ")
    guion = genera_guion(idea)
    print(f"✓ Guion: {guion['titulo']} ({len(guion['escenas'])} escenas)")

    supa = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    total = 0
    for esc in guion["escenas"]:
        for pose_idx, pose in enumerate(esc["poses"]):
            filas, inicio = planificar_keyframes(pose, esc["numero"], pose_idx)
            # UNIQUE(escena, cuadro) protege contra duplicados si se re-ejecuta
            res = supa.table("fotogramas").upsert(
                filas, on_conflict="escena,cuadro").execute()
            total += len(res.data)

            # Enlazar los 7 intermedios con el id REAL del keyframe insertado
            kf = next((f for f in res.data if f["es_keyframe"]), None)
            if kf:
                (supa.table("fotogramas")
                     .update({"keyframe_id": kf["id"]})
                     .eq("escena", esc["numero"])
                     .eq("es_keyframe", False)
                     .is_("keyframe_id", "null")
                     .gte("cuadro", inicio)
                     .lte("cuadro", inicio + CUADROS_POR_KEYFRAME - 1)
                     .execute())
    print(f"✓ Planificados {total} fotogramas "
          f"({total // CUADROS_POR_KEYFRAME} keyframes + intermedios img2img)")


if __name__ == "__main__":
    main()
