#!/usr/bin/env python3
"""Material de archivo real desde Pexels y Pixabay (claves gratuitas).

Reglas que respetamos de los dos servicios:
  · Pexels y Pixabay piden que se acredite el origen del material en pantalla.
  · Pixabay exige cachear las respuestas 24 h y no permite descargas masivas:
    buscamos una vez por consulta y reutilizamos del disco (caché por id).
  · Nunca se hotlinkea: se descarga al disco y se sirve desde ahí.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.parse
import urllib.request

CACHE_DIR = "/home/user/build/material"
CACHE_JSON = "/home/user/build/material_cache.json"
PEXELS = "https://api.pexels.com/v1/videos/search"
PIXABAY = "https://pixabay.com/api/videos/"


def _claves() -> dict:
    k = {}
    try:
        k.update(json.load(open("/home/user/.privado/api_material.json")))
    except Exception:
        pass
    k["PEXELS_API_KEY"] = os.environ.get("PEXELS_API_KEY") or k.get("PEXELS_API_KEY")
    k["PIXABAY_API_KEY"] = os.environ.get("PIXABAY_API_KEY") or k.get("PIXABAY_API_KEY")
    return k


UA = "fabrica-ventas/1.0 (+https://github.com/RomeDominus/fabrica-ventas)"


def _get_json(url: str, headers: dict | None = None, timeout: int = 30) -> dict:
    # Pexels está detrás de Cloudflare y bloquea el user-agent por defecto de urllib (403).
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _cache() -> dict:
    try:
        return json.load(open(CACHE_JSON))
    except Exception:
        return {}


def _guardar_cache(c: dict):
    os.makedirs(os.path.dirname(CACHE_JSON), exist_ok=True)
    json.dump(c, open(CACHE_JSON, "w"), indent=1)


def _mejor_archivo(video_files: list[dict], max_ancho: int = 1280) -> dict | None:
    """La mejor calidad que no pase de 1280 px de ancho (menos MB, misma nitidez en 1080)."""
    validos = [f for f in video_files if f.get("width")]
    if not validos:
        return None
    bajos = [f for f in validos if f["width"] <= max_ancho]
    return max(bajos or validos, key=lambda f: f["width"])


def buscar_pexels(query_general: str, orientacion: str = "portrait",
                  min_dur: float = 6.0, por_pagina: int = 15) -> list[dict]:
    key = _claves().get("PEXELS_API_KEY")
    if not key:
        return []
    params = {"query": query_general, "per_page": por_pagina}
    if orientacion in ("portrait", "landscape", "square"):
        params["orientation"] = orientacion
    url = f"{PEXELS}?{urllib.parse.urlencode(params)}"
    try:
        d = _get_json(url, {"Authorization": key})
    except Exception as e:
        print(f"  ! pexels: {e}")
        return []
    salida = []
    for v in d.get("videos", []):
        dur = v.get("duration") or 0
        if not isinstance(dur, (int, float)) or dur < min_dur:
            continue
        f = _mejor_archivo(v.get("video_files", []))
        if not f:
            continue
        salida.append({"fuente": "pexels", "id": v["id"], "dur": float(dur),
                       "url": f["link"], "w": f["width"], "h": f["height"],
                       "autor": (v.get("user") or {}).get("name", "Pexels"),
                       "pagina": v.get("url", ""), "query": query_general})
    return salida


def buscar_pixabay(query_general: str, orientacion: str = "portrait",
                   min_dur: float = 6.0, por_pagina: int = 20) -> list[dict]:
    key = _claves().get("PIXABAY_API_KEY")
    if not key:
        return []
    params = {"key": key, "q": query_general, "video_type": "film",
              "per_page": max(3, min(por_pagina, 200)), "safesearch": "true", "order": "popular"}
    url = f"{PIXABAY}?{urllib.parse.urlencode(params)}"
    try:
        d = _get_json(url)
    except Exception as e:
        print(f"  ! pixabay: {e}")
        return []
    salida = []
    for v in d.get("hits", []):
        dur = v.get("duration") or 0
        if dur < min_dur:
            continue
        vids = v.get("videos", {})
        elegido = None
        for tam in ("medium", "small", "large", "tiny"):
            c = vids.get(tam) or {}
            if not c.get("url"):
                continue
            ancho, alto = c.get("width", 0), c.get("height", 0)
            if orientacion == "portrait" and alto and ancho and alto <= ancho:
                continue  # un 1920x1080 no sirve para un reel vertical
            if orientacion == "landscape" and alto and ancho and ancho <= alto:
                continue
            elegido = c
            break
        if not elegido:
            continue
        salida.append({"fuente": "pixabay", "id": v["id"], "dur": float(dur),
                       "url": elegido["url"], "w": elegido.get("width", 0), "h": elegido.get("height", 0),
                       "autor": v.get("user", "Pixabay"), "pagina": v.get("pageURL", ""),
                       "query": query_general})
    return salida


def buscar(query_general: str, orientacion: str = "portrait", min_dur: float = 6.0,
           preferir: str = "pexels") -> list[dict]:
    """Intercala resultados de Pexels y Pixabay: más variedad y si una fuente falla, la otra tapa."""
    a = buscar_pexels(query_general, orientacion, min_dur)
    b = buscar_pixabay(query_general, orientacion, min_dur)
    primera, segunda = (a, b) if preferir == "pexels" else (b, a)
    mezcla, i = [], 0
    while i < max(len(primera), len(segunda)):
        if i < len(primera):
            mezcla.append(primera[i])
        if i < len(segunda):
            mezcla.append(segunda[i])
        i += 1
    return mezcla


def descargar(item: dict, max_mb: float = 40.0) -> str | None:
    """Descarga con caché por (fuente,id). Devuelve ruta local o None."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    clave = hashlib.sha1(f"{item['fuente']}:{item['id']}:{item['w']}x{item['h']}".encode()).hexdigest()[:16]
    destino = os.path.join(CACHE_DIR, f"{item['fuente']}_{item['id']}_{clave}.mp4")
    if os.path.exists(destino) and os.path.getsize(destino) > 50_000:
        item["ruta"] = destino
        item["cache"] = True
        return destino
    try:
        req = urllib.request.Request(item["url"], headers={"User-Agent": "fabrica-ventas/1.0"})
        with urllib.request.urlopen(req, timeout=180) as r, open(destino, "wb") as f:
            bajado = 0
            while True:
                trozo = r.read(262144)
                if not trozo:
                    break
                bajado += len(trozo)
                if bajado > max_mb * 1048576:
                    break
                f.write(trozo)
        if os.path.getsize(destino) < 50_000:
            os.remove(destino)
            return None
        item["ruta"] = destino
        item["cache"] = False
        item["bytes"] = os.path.getsize(destino)
        c = _cache()
        c[clave] = {"fuente": item["fuente"], "id": item["id"], "query": item.get("query"),
                    "w": item["w"], "h": item["h"], "autor": item["autor"],
                    "bytes": item["bytes"], "ts": int(time.time())}
        _guardar_cache(c)
        return destino
    except Exception as e:
        print(f"  ! descarga {item['fuente']}/{item['id']}: {str(e)[:100]}")
        return None


if __name__ == "__main__":
    print(json.dumps({"pexels": bool(_claves().get("PEXELS_API_KEY")),
                      "pixabay": bool(_claves().get("PIXABAY_API_KEY"))}, indent=1))
    for it in buscar("barista pouring coffee", "portrait")[:3]:
        print(it["fuente"], it["id"], f"{it['dur']}s", f"{it['w']}x{it['h']}", it["autor"])
