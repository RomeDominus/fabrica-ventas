#!/usr/bin/env python3
"""
CEREBRO — el que investiga, propone y aprende. Sin GPU, sin tarjeta, sin humo.

Qué hace en cada pasada:
1. **Busca** en GitHub y en Hugging Face sobre los temas que de verdad mueven la aguja
   del proyecto (lip-sync, 2.5D/paralaje, reenactment facial, superresolución, voz).
2. **Puntúa** cada candidato con criterios que importan aquí: ¿tiene ONNX?, ¿corre en
   CPU?, ¿está vivo?, ¿lo usa alguien?, ¿qué licencia tiene?, ¿pesa demasiado para
   nuestro presupuesto de disco?
3. **Escribe** `cerebro/informe_<fecha>.md` con el ranking y el siguiente paso concreto.
4. **Aprende**: anexa a `cerebro/registro.jsonl` todo lo visto (para no repetir la
   búsqueda) y actualiza `cerebro/MEMORIA.md` con lo que ya se probó y funcionó o falló.

La memoria es lo que hace que esto sea un cerebro y no un buscador: cada iteración
hereda las conclusiones de la anterior (`LECCIONES` + lo que haya en MEMORIA.md).

Uso:
    python3 cerebro/cerebro.py                # una pasada
    python3 cerebro/cerebro.py --bucle 3600   # pasa cada hora, solo (proceso vivo)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
ARENA = os.path.dirname(BASE)
REGISTRO = os.path.join(BASE, "registro.jsonl")
MEMORIA = os.path.join(BASE, "MEMORIA.md")

# Temas con peso: lo que más puede mejorar el corto y la fábrica ahora mismo.
TEMAS = [
    ("wav2lip", 3),
    ("lip sync", 3),
    ("talking head onnx", 3),
    ("liveportrait", 2),
    ("musetalk", 2),
    ("sadtalker", 2),
    ("face reenactment onnx", 2),
    ("monocular depth onnx", 2),
    ("super resolution onnx", 2),
    ("voice cloning onnx", 1),
    ("frame interpolation onnx", 1),
]

# --- lo ya probado en este proyecto (se hereda entre iteraciones) -------------
LECCIONES = [
    ("wav2lip onnx 256 (instant-high/wav2lip-onnx-256)", "FUNCIONA",
     "0,28 s/fotograma en 2 núcleos sin GPU. Mel recalculado en numpy (corr 0,9975 con librosa). "
     "Se pega solo boca+barbilla para no perder el grano de la placa."),
    ("LivePortrait (KlingTeam/LivePortrait)", "PENDIENTE",
     "Los pesos base son .pth (PyTorch): haría falta torch CPU (≈900 MB) fuera del workspace. "
     "Hay puertos ONNX de la comunidad (hpc203/liveportrait-onnxrun). Es reenactment por vídeo, "
     "no por audio: necesitaría un vídeo conductor propio."),
    ("generar boca con modelo de imagen (variantes 'abre')", "FALLA",
     "Rehace el grano de toda la imagen y a veces no abre la boca. Descartado."),
    ("Real-ESRGAN ONNX (x4v3 2,4 MB y x4plus 32 MB)", "MEDIDO Y RECHAZADO para el look final",
     "0,65 s y 9,0 s por cara en CPU. Sube nitidez pero BORRA EL GRANO: la placa parece de "
     "plástico y se pierde la textura de película. Sirve para material de baja resolución, "
     "no para este corto. Si algún día hace falta, va a la GPU (placa completa, no cara a cara)."),
    ("GPU de Kaggle (T4, 30 GB RAM)", "DISPONIBLE Y EN USO",
     "Regla: todo lo pesado va a la GPU. SadTalker / LivePortrait / LatentSync / Real-ESRGAN "
     "a placa completa se lanzan desde kaggle/fabrica_gpu.py. Falta solo el token kaggle.json."),
    ("librosa / torch / transformers", "NO INSTALADOS de serie",
     "librosa y onnxruntime sí se instalan con pip. torch no está y no hace falta para ONNX."),
]


def _token_github() -> str:
    """Token del remoto del repo o de la variable de entorno. Sin token, GitHub corta a
    10 búsquedas por minuto y el informe sale vacío: eso no es 'no hay nada', es 'no
    pudimos preguntar'."""
    vid = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if vid:
        return vid
    cfg = os.path.join(ARENA, "fabrica_ventas", ".git", "config")
    try:
        import re
        with open(cfg, encoding="utf-8") as f:
            m = re.search(r"(github_pat_[A-Za-z0-9_]+)", f.read())
        if m:
            return m.group(1)
    except Exception:
        pass
    return ""


def _get_json(url: str, cabeceras: dict | None = None, timeout: int = 25):
    req = urllib.request.Request(url, headers={"User-Agent": "fabrica-cerebro",
                                               "Accept": "application/json",
                                               **(cabeceras or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def buscar_github(consulta: str, n: int = 10) -> list[dict]:
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
        {"q": consulta, "sort": "stars", "order": "desc", "per_page": n})
    tok = _token_github()
    cab = {"Accept": "application/vnd.github+json"}
    if tok:
        cab["Authorization"] = f"Bearer {tok}"
    try:
        datos = _get_json(url, cab)
    except Exception as e:
        return [{"error": f"{type(e).__name__}: {str(e)[:80]}", "consulta": consulta}]
    salida = []
    for r in datos.get("items", []):
        salida.append(dict(
            fuente="github", id=r["full_name"], estrellas=r["stargazers_count"],
            empujado=r.get("pushed_at", "")[:10], licencia=(r.get("license") or {}).get("spdx_id"),
            desc=(r.get("description") or "")[:160], url=r["html_url"], consulta=consulta))
    return salida


def buscar_hf(consulta: str, n: int = 10) -> list[dict]:
    url = "https://huggingface.co/api/models?" + urllib.parse.urlencode(
        {"search": consulta, "limit": n})
    try:
        datos = _get_json(url)
    except Exception as e:
        return [{"error": f"{type(e).__name__}: {str(e)[:80]}", "consulta": consulta}]
    salida = []
    for m in datos:
        etiquetas = m.get("tags") or []
        salida.append(dict(
            fuente="hf", id=m["modelId"], estrellas=m.get("likes", 0),
            descargas=m.get("downloads", 0), onnx=("onnx" in etiquetas),
            empujado=(m.get("lastModified") or "")[:10],
            licencia=next((t.split(":", 1)[1] for t in etiquetas if t.startswith("license:")), None),
            url="https://huggingface.co/" + m["modelId"], consulta=consulta))
    return salida


def puntuar(c: dict, peso_tema: int) -> float:
    """Puntuación pensada para un entorno sin GPU y con 128 MB de workspace."""
    if "error" in c:
        return -99
    p = 0.0
    texto = (c.get("desc", "") + " " + c.get("id", "")).lower()
    if c["fuente"] == "hf":
        if c.get("onnx"):
            p += 6                                  # ONNX = corre en CPU hoy mismo
        p += min(3.0, (c.get("estrellas") or 0) / 40.0)
        p += min(2.0, (c.get("descargas") or 0) / 5000.0)
    else:
        p += min(4.0, (c.get("estrellas") or 0) / 250.0)
    if "onnx" in texto:
        p += 3
    if "cpu" in texto:
        p += 2
    if "cuda" in texto and "cpu" not in texto:
        p -= 1
    anio = (c.get("empujado") or "")[:4]
    if anio.isdigit() and int(anio) >= 2025:
        p += 1.5
    elif anio.isdigit() and int(anio) <= 2023:
        p -= 1
    lic = (c.get("licencia") or "").lower()
    if lic in ("mit", "apache-2.0", "bsd-3-clause"):
        p += 1
    if lic in ("gpl-3.0", "agpl-3.0"):
        p -= 0.5            # sirve para uso propio, complica venderlo
    return round(p * peso_tema, 2)


def ya_conocido(c: dict) -> bool:
    clave = c.get("id", "")
    if not os.path.exists(REGISTRO):
        return False
    with open(REGISTRO, encoding="utf-8") as f:
        for linea in f:
            try:
                if json.loads(linea).get("id") == clave:
                    return True
            except Exception:
                continue
    return False


def pasada(verbose: bool = True) -> dict:
    ahora = dt.datetime.now()
    candidatos: list[dict] = []
    errores = []
    for consulta, peso in TEMAS:
        for c in buscar_github(consulta) + buscar_hf(consulta):
            if "error" in c:
                errores.append(c["error"])
                continue
            c["puntuacion"] = puntuar(c, peso)
            c["conocido"] = ya_conocido(c)
            candidatos.append(c)
        time.sleep(2.5)          # cortesía con las APIs (GitHub limita búsquedas/min)

    candidatos.sort(key=lambda c: -c["puntuacion"])
    vistos, unicos = set(), []
    for c in candidatos:
        if c["id"] in vistos:
            continue
        vistos.add(c["id"])
        unicos.append(c)
    top = unicos[:20]

    marca = ahora.strftime("%Y%m%d_%H%M")
    ruta = os.path.join(BASE, f"informe_{marca}.md")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(f"# CEREBRO · informe {ahora:%Y-%m-%d %H:%M}\n\n")
        f.write(f"Consultas: {len(TEMAS)} · candidatos únicos: {len(unicos)} · "
                f"errores de API: {len(errores)}\n\n")
        f.write("## Ranking (pensado para CPU, sin GPU y con 128 MB de disco)\n\n")
        f.write("| # | p | fuente | repo/modelo | señales | licencia | actualizado |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for i, c in enumerate(top, 1):
            señales = []
            if c.get("onnx"):
                señales.append("ONNX")
            if c["fuente"] == "hf":
                señales.append(f"{c.get('descargas', 0)} descargas")
            señales.append(f"{c.get('estrellas', 0)}★")
            if c.get("conocido"):
                señales.append("ya visto")
            f.write(f"| {i} | {c['puntuacion']} | {c['fuente']} | [{c['id']}]({c['url']}) | "
                    f"{', '.join(señales)} | {c.get('licencia') or '—'} | {c.get('empujado') or '—'} |\n")
        f.write("\n## Lecciones heredadas\n\n")
        for nombre, estado, texto in LECCIONES:
            f.write(f"- **{nombre}** · {estado} — {texto}\n")
        f.write("\n## Siguiente paso concreto\n\n")
        f.write(_siguiente_paso(top))
        if errores:
            f.write("\n## Errores de API (no bloquean)\n\n")
            for e in errores[:6]:
                f.write(f"- {e}\n")

    with open(REGISTRO, "a", encoding="utf-8") as f:
        for c in unicos:
            f.write(json.dumps({**c, "cuando": ahora.isoformat(timespec="seconds")},
                               ensure_ascii=False) + "\n")
    _anexar_memoria(ahora, unicos, ruta)
    if verbose:
        print(f"  cerebro · {len(unicos)} candidatos · top: " +
              ", ".join(c["id"] for c in top[:3]))
        print(f"  informe → {ruta}")
    return {"candidatos": len(unicos), "informe": ruta, "top": [c["id"] for c in top[:5]]}


def _siguiente_paso(top: list[dict]) -> str:
    lineas = []
    onnx = [c for c in top if c.get("onnx") or "onnx" in c["id"].lower()]
    if onnx:
        c = onnx[0]
        lineas.append(f"1. Probar **{c['id']}** ({c['fuente']}, {c.get('licencia') or 'licencia ?'}): "
                      f"descargar el ONNX, medir segundos/fotograma en CPU y compararlo con Wav2Lip "
                      f"antes de tocar el corto.")
    lineas.append("2. Medir siempre en el mismo plano de prueba (plates2/mara_medio.jpg, "
                  "audio de 2,5 s) para que la comparación sea honesta.")
    lineas.append("3. Si el modelo pesa más de 300 MB, dejarlo en /tmp: el workspace tiene "
                  "128 MB y el respaldo va a Dropbox, no al repo.")
    lineas.append("4. Lo que no corra en CPU sin GPU se anota como PENDIENTE, no se promete.")
    return "\n".join(lineas) + "\n"


def _anexar_memoria(ahora: dt.datetime, unicos: list[dict], informe: str) -> None:
    if not os.path.exists(MEMORIA):
        with open(MEMORIA, "w", encoding="utf-8") as f:
            f.write("# MEMORIA DEL CEREBRO\n\n"
                    "Lo que ya se probó, lo que funcionó y lo que no. Cada iteración lee esto "
                    "antes de investigar, para no repetir errores ni descartes.\n\n")
    n = 0
    if os.path.exists(MEMORIA):
        with open(MEMORIA, encoding="utf-8") as f:
            n = f.read().count("## Iteración")
    with open(MEMORIA, "a", encoding="utf-8") as f:
        f.write(f"\n## Iteración {n + 1} · {ahora:%Y-%m-%d %H:%M}\n\n")
        f.write(f"- Explorados {len(unicos)} candidatos · informe: `{os.path.basename(informe)}`\n")
        nuevos = [c for c in unicos if not c.get("conocido")][:5]
        for c in nuevos:
            f.write(f"- nuevo: **{c['id']}** ({c['fuente']}, p={c['puntuacion']}, "
                    f"{(c.get('licencia') or 'licencia ?')})\n")
        f.write("- recordatorio: nada se da por bueno sin medirlo en el plano de prueba.\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucle", type=int, default=0, help="segundos entre pasadas (0 = una sola)")
    args = ap.parse_args()
    while True:
        try:
            pasada()
        except Exception as e:
            print("cerebro · error:", type(e).__name__, e)
        if not args.bucle:
            break
        time.sleep(args.bucle)


if __name__ == "__main__":
    main()
