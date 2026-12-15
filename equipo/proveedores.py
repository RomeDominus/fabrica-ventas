"""Router de modelos gratuitos.

Cadena de proveedores, en orden de preferencia. Todos verificados el 14-dic-2026:
  github      → models.github.ai (Azure AI, GPT-4o-mini y otros) con el token de GitHub
  cloudflare  → Workers AI (llama-3.1-8b), 10.000 neuronas/día
  nvidia      → NIM (build.nvidia.com) si hay clave
  groq        → Groq (llama-3.3-70b), 100 peticiones/día
  plantilla   → sin red: el rol devuelve su texto de reserva

Si un proveedor falla por cuota, red o formato, se pasa al siguiente sin romper el pipeline.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

PRIVADO = "/home/user/.privado"
CFG_CF = "/home/user/factibilidad-cine-cpu/.privado/cloudflare_credenciales.txt"
TOK_GH = "/home/user/factibilidad-cine-cpu/.privado/github_token.txt"


def _leer_json(path, clave):
    try:
        return json.load(open(path)).get(clave)
    except Exception:
        return None


def _leer_txt_regex(path, patron):
    import re
    try:
        return re.search(patron, open(path).read()).group(1)
    except Exception:
        return None


def credenciales() -> dict:
    return {
        "GH_TOKEN": os.environ.get("GH_TOKEN") or (
            open(TOK_GH).read().strip() if os.path.exists(TOK_GH) else None),
        "CF_ACCOUNT_ID": os.environ.get("CF_ACCOUNT_ID") or _leer_txt_regex(CFG_CF, r"ACCOUNT_ID\s*=\s*(\S+)"),
        "CF_API_TOKEN": os.environ.get("CF_API_TOKEN") or _leer_txt_regex(CFG_CF, r"API_TOKEN\s*=\s*(\S+)"),
        # Clave real de NIM: .privado/llaves_ia.json (empieza por nvapi-). El ID suelto
        # que se ve en la web de build.nvidia.com NO autoriza chat (401 JWT).
        "NVIDIA_API_KEY": (os.environ.get("NVIDIA_API_KEY")
                           or _leer_json(f"{PRIVADO}/llaves_ia.json", "NVIDIA_API_KEY")),
        "GROQ_API_KEY": os.environ.get("GROQ_API_KEY") or _leer_json(f"{PRIVADO}/secretos_edge.json", "GROQ_API_KEY"),
    }


def _post(url: str, payload: dict, headers: dict, timeout: int = 60) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _chat_github(creds, mensajes, modelo, temperatura, max_tokens):
    j = _post("https://models.github.ai/inference/chat/completions",
              {"model": modelo or "openai/gpt-4o-mini", "messages": mensajes,
               "temperature": temperatura, "max_tokens": max_tokens},
              {"Authorization": f"Bearer {creds['GH_TOKEN']}"})
    return j["choices"][0]["message"]["content"]


def _chat_cloudflare(creds, mensajes, modelo, temperatura, max_tokens):
    if not (creds["CF_ACCOUNT_ID"] and creds["CF_API_TOKEN"]):
        raise RuntimeError("sin credenciales de Cloudflare")
    j = _post(f"https://api.cloudflare.com/client/v4/accounts/{creds['CF_ACCOUNT_ID']}"
              f"/ai/run/{modelo or '@cf/meta/llama-3.1-8b-instruct'}",
              {"messages": mensajes, "temperature": temperatura, "max_tokens": max_tokens},
              {"Authorization": f"Bearer {creds['CF_API_TOKEN']}"})
    if not j.get("success", True):
        raise RuntimeError(f"cloudflare: {str(j.get('errors'))[:200]}")
    # Workers AI devuelve dos formas según el modelo: {"result":{"response":str}}
    # o formato OpenAI {"result":{"choices":[{"message":{"content":str}}]}}.
    res = j.get("result")
    if isinstance(res, str):
        return res
    if isinstance(res, dict):
        if isinstance(res.get("response"), str):
            return res["response"]
        choices = res.get("choices")
        if choices:
            c = choices[0]
            if isinstance(c.get("message"), dict) and isinstance(c["message"].get("content"), str):
                return c["message"]["content"]
            if isinstance(c.get("text"), str):
                return c["text"]
    raise RuntimeError(f"cloudflare: forma de respuesta no reconocida: {str(j)[:200]}")


def _chat_nvidia(creds, mensajes, modelo, temperatura, max_tokens):
    clave = creds["NVIDIA_API_KEY"] or ""
    if not clave:
        raise RuntimeError("sin NVIDIA_API_KEY")
    if not clave.startswith("nvapi-"):
        # build.nvidia.com muestra un ID (ID43808a10-…) que NO autoriza chat:
        # devuelve 401 «Invalid JWT serialization». La clave real empieza por nvapi-.
        raise RuntimeError("la clave de NVIDIA no empieza por 'nvapi-': es el ID, no la clave")
    # Los modelos vivos de NIM son de razonamiento: sin apagarlo, se gastan TODO el
    # presupuesto de tokens pensando y devuelven content vacío (medido: 900 y 2000 tokens
    # íntegros en reasoning_tokens). `enable_thinking: false` lo resuelve: JSON en 0,6 s.
    j = _post("https://integrate.api.nvidia.com/v1/chat/completions",
              {"model": modelo or "nvidia/nemotron-3.5-lightning-30b-a3b", "messages": mensajes,
               "temperature": temperatura, "max_tokens": max(max_tokens, 320),
               "chat_template_kwargs": {"enable_thinking": False}},
              {"Authorization": f"Bearer {creds['NVIDIA_API_KEY']}"})
    msg = (j.get("choices") or [{}])[0].get("message") or {}
    texto = msg.get("content")
    if not texto:
        razonamiento = msg.get("reasoning_content") or ""
        ini = razonamiento.find("{")
        texto = razonamiento[ini:] if ini >= 0 else ""
    if not texto:
        raise RuntimeError(f"nvidia: respuesta sin contenido ({str(j)[:150]})")
    return texto


def _chat_groq(creds, mensajes, modelo, temperatura, max_tokens):
    if not creds["GROQ_API_KEY"]:
        raise RuntimeError("sin GROQ_API_KEY")
    j = _post("https://api.groq.com/openai/v1/chat/completions",
              {"model": modelo or "llama-3.3-70b-versatile", "messages": mensajes,
               "temperature": temperatura, "max_tokens": max_tokens},
              {"Authorization": f"Bearer {creds['GROQ_API_KEY']}"})
    return j["choices"][0]["message"]["content"]


# Modelo por proveedor: el nombre de OpenAI no existe en Cloudflare (daba HTTP 400).
MODELOS = {
    "cloudflare": "@cf/meta/llama-3.1-8b-instruct",
    "groq": "llama-3.3-70b-versatile",
    "nvidia": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "github": None,  # respeta el nombre pedido (familia OpenAI)
}

# Cloudflare va primero: es el único verificado hoy con este token.
# GitHub Models se deja al final y sin expectativas: GitHub lo RETIRÓ el 30-jul-2026
# (changelog oficial «GitHub Models is now retired»), por eso models.github.ai
# contesta 200 con `text/plain "OK"`. No es un problema de permisos: no hay servicio.
CADENA = [("cloudflare", _chat_cloudflare), ("groq", _chat_groq),
          ("nvidia", _chat_nvidia), ("github", _chat_github)]


def charla(mensajes: list[dict], *, modelo: str | None = None, temperatura: float = 0.6,
           max_tokens: int = 900, preferido: str | None = None,
           validador=None) -> dict:
    """Devuelve {texto, proveedor, modelo, ms}. Nunca lanza: si todo falla, texto=''."""
    creds = credenciales()
    orden = CADENA
    if preferido:
        orden = sorted(CADENA, key=lambda p: p[0] != preferido)
    errores = []
    for nombre, fn in orden:
        t0 = time.time()
        modelo_prov = MODELOS.get(nombre, modelo) or modelo
        for intento in range(2):  # un reintento: Cloudflare devuelve 400/429 esporádicos
            try:
                texto = fn(creds, mensajes, modelo_prov, temperatura, max_tokens)
                if texto and texto.strip():
                    # Un modelo de razonamiento puede devolver prosa: si no hay JSON
                    # parseable, esto no es un éxito y se pasa al siguiente proveedor.
                    if validador is not None and validador(texto) is None:
                        errores.append(f"{nombre}: respuesta sin JSON válido (intento {intento + 1})")
                        continue
                    return {"texto": texto.strip(), "proveedor": nombre,
                            "modelo": modelo_prov or "(defecto)",
                            "ms": int((time.time() - t0) * 1000), "errores": errores}
                errores.append(f"{nombre}: respuesta vacía (intento {intento + 1})")
            except urllib.error.HTTPError as e:
                errores.append(f"{nombre}: HTTP {e.code} (intento {intento + 1})")
            except Exception as e:
                detalle = str(e)[:120]
                if nombre == "github" and "Expecting value" in detalle:
                    detalle = ("GitHub Models está RETIRADO desde el 30-jul-2026 "
                               "(models.github.ai responde text/plain, no JSON)")
                errores.append(f"{nombre}: {detalle}")
            time.sleep(0.4)
    return {"texto": "", "proveedor": "ninguno", "modelo": None, "ms": 0, "errores": errores}


def extraer_json(texto: str) -> dict | None:
    """Saca el primer objeto JSON del texto del modelo (tolera ```json ... ``` y prosa)."""
    if not texto:
        return None
    limpio = texto.replace("```json", "").replace("```", "")
    ini = limpio.find("{")
    if ini < 0:
        return None
    prof = 0
    for i in range(ini, len(limpio)):
        if limpio[i] == "{":
            prof += 1
        elif limpio[i] == "}":
            prof -= 1
            if prof == 0:
                try:
                    return json.loads(limpio[ini:i + 1])
                except Exception:
                    return None
    return None
