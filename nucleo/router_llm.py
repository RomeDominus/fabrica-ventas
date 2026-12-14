"""Router de LLM con presupuesto diario y degradación en cascada.

Cadena:  Cloudflare Workers AI  →  NVIDIA NIM  →  OpenRouter :free
Si el primero devuelve 429 o agota cupo, baja al siguiente. Nunca lanza:
devuelve siempre un texto (si todo falla, una plantilla).

Los cupos son los verificados el 14-dic-2026:
  CF  : 10 000 neuronas/día  (gpt-oss-20b ≈ 26 neuronas por respuesta)
  NIM : ~40 rpm, sin tope diario publicado, solo prototipado
  OR  : 20 rpm, 50/día en modelos :free
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

CF_ACCOUNT = os.environ.get("CF_ACCOUNT_ID", "")
CF_TOKEN = os.environ.get("CF_AI_TOKEN", "")
NIM_KEY = os.environ.get("NVIDIA_API_KEY", "")
OR_KEY = os.environ.get("OPENROUTER_API_KEY", "")

ESTADO_CUPO = os.environ.get(
    "CUPO_JSON", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cupo.json")
)


@dataclass(frozen=True)
class Proveedor:
    nombre: str
    url: str
    modelo: str
    clave: str
    cupo_dia: int          # 0 = sin tope conocido
    coste: int             # unidades de cupo por llamada
    unidad: str


def proveedores() -> list[Proveedor]:
    """Se construye en cada llamada para que las claves puedan cargarse después."""
    return [
    Proveedor("cloudflare",
              f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/v1/chat/completions",
              "@cf/openai/gpt-oss-20b", CF_TOKEN, 10000, 26, "neuronas"),
    Proveedor("nim",
              "https://integrate.api.nvidia.com/v1/chat/completions",
              "meta/llama-3.3-70b-instruct", NIM_KEY, 0, 1, "req"),
    Proveedor("openrouter",
              "https://openrouter.ai/api/v1/chat/completions",
              "openrouter/free", OR_KEY, 50, 1, "req"),
    ]

PLANTILLA = (
    "Gracias por escribir. En este momento el asistente está saturado; "
    "una persona del equipo te responde en menos de 2 horas hábiles."
)


# ------------------------------------------------------------------ cupo
def _hoy() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def cargar_cupo() -> dict:
    try:
        with open(ESTADO_CUPO, encoding="utf-8") as f:
            est = json.load(f)
    except (OSError, ValueError):
        est = {}
    if est.get("fecha") != _hoy():
        est = {"fecha": _hoy(), "uso": {}}
    return est


def guardar_cupo(est: dict) -> None:
    try:
        with open(ESTADO_CUPO, "w", encoding="utf-8") as f:
            json.dump(est, f, indent=2)
    except OSError:
        pass


def restante(p: Proveedor, est: dict) -> int:
    if p.cupo_dia == 0:
        return 10 ** 9
    return p.cupo_dia - est["uso"].get(p.nombre, 0)


# ------------------------------------------------------------------ llamada
@dataclass
class Respuesta:
    texto: str
    proveedor: str = "plantilla"
    intentos: list[str] = field(default_factory=list)
    degradado: bool = False


def _post(url: str, clave: str, cuerpo: dict, timeout: int = 30) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(cuerpo).encode(),
        headers={"Authorization": f"Bearer {clave}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def elegir(est: dict | None = None) -> list[Proveedor]:
    """Proveedores con clave configurada y cupo disponible, en orden de preferencia."""
    est = est or cargar_cupo()
    return [p for p in proveedores() if p.clave and restante(p, est) >= p.coste]


def responder(mensajes: list[dict], temperatura: float = 0.4,
              transporte=None) -> Respuesta:
    """Intenta en cascada. `transporte(url, clave, cuerpo)` permite testear sin red."""
    transporte = transporte or _post
    est = cargar_cupo()
    resp = Respuesta(texto=PLANTILLA)

    for p in proveedores():
        if not p.clave:
            continue
        if restante(p, est) < p.coste:
            resp.intentos.append(f"{p.nombre}:sin cupo")
            resp.degradado = True
            continue
        try:
            datos = transporte(p.url, p.clave,
                               {"model": p.modelo, "messages": mensajes,
                                "temperature": temperatura, "max_tokens": 600})
            texto = datos["choices"][0]["message"]["content"].strip()
            est["uso"][p.nombre] = est["uso"].get(p.nombre, 0) + p.coste
            guardar_cupo(est)
            resp.texto, resp.proveedor = texto, p.nombre
            resp.intentos.append(f"{p.nombre}:ok")
            return resp
        except urllib.error.HTTPError as e:
            resp.intentos.append(f"{p.nombre}:http{e.code}")
            resp.degradado = True
            if e.code == 429:            # cupo agotado: se marca y se sigue
                est["uso"][p.nombre] = p.cupo_dia or 10 ** 9
                guardar_cupo(est)
                continue
            if e.code in (401, 403):
                continue
        except Exception as e:            # red, timeout, JSON raro
            resp.intentos.append(f"{p.nombre}:{type(e).__name__}")
            resp.degradado = True

    resp.intentos.append("plantilla:ok")
    return resp


def presupuesto() -> dict:
    est = cargar_cupo()
    return {p.nombre: {"usado": est["uso"].get(p.nombre, 0), "cupo": p.cupo_dia or "sin tope",
                       "unidad": p.unidad} for p in proveedores()}
