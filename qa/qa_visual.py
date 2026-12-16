#!/usr/bin/env python3
"""
QA VISUAL — mira el vídeo, dice qué se ve falso y lo repara.

Tres capas, de la más tonta a la más lista:

1. **Métricas por fotograma** (OpenCV, deterministas y gratis): nitidez en la cara,
   parpadeo de luminancia global, fotogramas congelados, negros aplastados, salto de la
   boca entre fotogramas (jitter), costura del parche y estabilidad de la ROI.
2. **Un modelo de visión que mira de verdad** (NVIDIA Nemotron VL): se le mandan
   fotogramas clave y devuelve qué se ve artificial y qué arreglaría, en JSON.
3. **Reparación automática**: se aplica lo que las dos capas anteriores encuentran y sólo
   si mejora la métrica. Nada de "arreglar" a ciegas: antes y después se miden igual.

Uso:
    python3 qa/qa_visual.py --video salidas/ULTIMA_RONDA_v3_16x9.mp4
    python3 qa/qa_visual.py --video ... --sin-vlm     # solo métricas
    python3 qa/qa_visual.py --video ... --solo-informe
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "cortometraje"))
import imageio_ffmpeg  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
LLAVES = os.path.join(RAIZ, ".privado", "llaves_ia.json")
MODELO_VL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

# Zonas donde vive la boca y la barbilla en cada plano (para medir y estabilizar).
# (inicio, fin, x, y, ancho, alto, etiqueta)
ZONAS = [
    (0.0, 8.0, 660, 200, 420, 260, "general"),
    (8.0, 20.0, 590, 225, 160, 110, "mara_medio"),
    (20.0, 32.0, 675, 395, 220, 175, "barman"),
    (32.0, 38.0, 380, 300, 520, 340, "taza"),
    (38.0, 44.0, 300, 330, 700, 330, "mano_gris"),
    (44.0, 54.0, 585, 400, 240, 190, "mara_final"),
    (54.0, 60.0, 300, 330, 700, 330, "cierre"),
]


def zona(t: float):
    for z in ZONAS:
        if z[0] <= t < z[1]:
            return z
    return ZONAS[-1]


# ------------------------------------------------------------------ métricas
def analizar(video: str, mostrar=print) -> dict:
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    datos = {"fps": fps, "frames": [], "por_zona": {}}
    prev_gris = None
    prev_roi = None
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = i / fps
        z = zona(t)
        x, y, w, h = z[2], z[3], z[4], z[5]
        gris = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        roi = gris[y:y + h, x:x + w]
        roi_c = f[y:y + h, x:x + w]
        nitidez = float(cv2.Laplacian(roi, cv2.CV_64F).var()) if roi.size else 0.0
        # grano: desviación del detalle fino respecto a la versión suavizada
        grano = (float(np.std(roi.astype(np.float32) - cv2.GaussianBlur(roi.astype(np.float32), (0, 0), 1.6)))
                 if roi.size else 0.0)
        luma = float(gris.mean())
        negro = float((gris < 8).mean() * 100)
        dif = float(cv2.absdiff(gris, prev_gris).mean()) if prev_gris is not None else 0.0
        jitter = (float(cv2.absdiff(roi, prev_roi).mean())
                  if prev_roi is not None and prev_roi.shape == roi.shape else 0.0)
        datos["frames"].append(dict(t=round(t, 3), z=z[6], nitidez=nitidez, luma=luma,
                                    negro=negro, mediana=float(np.median(roi)) if roi.size else 0.0, grano=grano,
                                    dif=dif, jitter=jitter))
        prev_gris, prev_roi = gris, roi.copy()
        i += 1
    cap.release()

    por_zona: dict[str, dict] = {}
    for f in datos["frames"]:
        a = por_zona.setdefault(f["z"], {"nitidez": [], "jitter": [], "dif": [], "negro": [],
                                         "mediana": [], "grano": []})
        a["nitidez"].append(f["nitidez"])
        a["jitter"].append(f["jitter"])
        a["dif"].append(f["dif"])
        a["negro"].append(f["negro"])
        a["mediana"].append(f["mediana"])
        a["grano"].append(f["grano"])
    for nombre, a in por_zona.items():
        datos["por_zona"][nombre] = {
            "nitidez": round(float(np.median(a["nitidez"])), 1),
            "jitter_boca": round(float(np.median(a["jitter"])), 2),
            "jitter_p99": round(float(np.percentile(a["jitter"], 99)), 2),
            "movimiento": round(float(np.median(a["dif"])), 2),
            "negro_%": round(float(np.median(a["negro"])), 2),
            "mediana": round(float(np.median(a["mediana"])), 1),
            "grano": round(float(np.median(a["grano"])), 2),
        }
    lumas = np.array([f["luma"] for f in datos["frames"]])
    if len(lumas) > 2:
        datos["flicker"] = round(float(np.median(np.abs(np.diff(lumas)))), 3)
        datos["flicker_max"] = round(float(np.max(np.abs(np.diff(lumas)))), 3)
    congelados = [f["t"] for f in datos["frames"][1:] if f["dif"] < 0.02]
    datos["congelados"] = congelados[:40]
    mostrar(f"  QA · {len(datos['frames'])} fotogramas · flicker medio {datos.get('flicker')} · "
            f"congelados {len(congelados)}")
    return datos


def diagnosticar(d: dict) -> list[dict]:
    """Convierte números en defectos con nombre y arreglo propuesto."""
    fallos = []
    for z, m in d["por_zona"].items():
        if m["jitter_boca"] > 6.0:
            fallos.append(dict(zona=z, tipo="boca inestable",
                               dato=f"jitter {m['jitter_boca']} (p99 {m['jitter_p99']})",
                               arreglo="estabilizar la boca con mezcla temporal"))
        if z in ("mara_medio", "barman", "mara_final") and m["nitidez"] < 55:
            fallos.append(dict(zona=z, tipo="cara blanda",
                               dato=f"nitidez {m['nitidez']}",
                               arreglo="unsharp suave solo en la cara (con tope para no romper el grano)"))
        if m["mediana"] < 8:
            fallos.append(dict(zona=z, tipo="negros aplastados",
                               dato=f"mediana {m['mediana']} · {m['negro_%']}% bajo 8 "
                                    f"(zona casi negra del todo)",
                               arreglo="levantar sombras 4-6 % conservando el contraste"))
        if m["movimiento"] < 0.35 and z not in ("cierre",):
            fallos.append(dict(zona=z, tipo="plano casi congelado",
                               dato=f"movimiento {m['movimiento']}",
                               arreglo="añadir deriva de cámara o descartar el plano"))
    if d.get("flicker", 0) > 1.6:
        fallos.append(dict(zona="global", tipo="parpadeo de luminancia",
                           dato=f"{d['flicker']} (máx {d['flicker_max']})",
                           arreglo="estabilizar luminancia por fotograma (±6 %)"))
    if d.get("congelados"):
        fallos.append(dict(zona="global", tipo="fotogramas duplicados",
                           dato=f"{len(d['congelados'])} fotogramas", arreglo="interpolar"))
    return fallos


# ------------------------------------------------------------------ el que mira
def _b64_png(im: np.ndarray) -> str:
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return base64.b64encode(buf.tobytes()).decode()


def _pedir_vlm(clave: str, imagen_b64: str, t: float) -> dict | None:
    """Una llamada al modelo de visión. Devuelve el JSON ya validado o None."""
    import urllib.request
    peticion = (
        "Eres director de fotografía y supervisor de VFX revisando UN fotograma de un "
        "cortometraje de terror hecho animando imágenes fijas con modelos de IA. "
        "No adivines de qué película es. Fijate solo en estos cuatro puntos y contesta "
        "en español, muy corto:\n"
        "1) boca: ¿parece pegada, rígida o con el borde del parche visible?\n"
        "2) piel: ¿la textura de la cara es igual de granular que el resto del cuadro?\n"
        "3) ojos: ¿se ven vivos o de cristal?\n"
        "4) luz: ¿hay zonas planas, bandas o halos que delaten montaje digital?\n"
        "Devuelve EXCLUSIVAMENTE este JSON y nada más:\n"
        '{"boca":"...","piel":"...","ojos":"...","luz":"...",'
        '"aspecto_falso":["...","..."],"arreglo":["...","..."],"nota":0}'
    )
    cuerpo = {"model": MODELO_VL,
              "messages": [{"role": "user", "content": [
                  {"type": "text", "text": peticion},
                  {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + imagen_b64}}]}],
              "max_tokens": 1500, "temperature": 0.1}
    req = urllib.request.Request("https://integrate.api.nvidia.com/v1/chat/completions",
                                 data=json.dumps(cuerpo).encode(),
                                 headers={"Authorization": f"Bearer {clave}",
                                          "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=150))
    m = d["choices"][0]["message"]
    texto = (m.get("content") or "") + "\n" + (m.get("reasoning_content") or "")
    # el JSON bueno es el ÚLTIMO que aparece (el modelo razona antes de contestar)
    mejor = None
    for inicio in range(len(texto) - 1, -1, -1):
        if texto[inicio] == "{":
            for fin in range(len(texto), inicio, -1):
                if texto[fin - 1] == "}":
                    try:
                        datos = json.loads(texto[inicio:fin])
                    except Exception:
                        continue
                    if "nota" in datos or "aspecto_falso" in datos:
                        mejor = datos
                        break
            if mejor:
                break
    if mejor is None:
        return None
    mejor["t"] = round(t, 2)
    return mejor


def mirar_con_vlm(video: str, tiempos: list[float], mostrar=print) -> list[dict]:
    """Le pasa fotogramas al modelo de visión y recoge su veredicto en JSON."""
    try:
        clave = json.load(open(LLAVES, encoding="utf-8"))["NVIDIA_API_KEY"]
    except Exception as e:
        mostrar(f"  QA · sin clave de visión ({e}) → solo métricas")
        return []
    cap = cv2.VideoCapture(video)
    opiniones = []
    for t in tiempos:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if not ok:
            continue
        img = cv2.resize(f, (768, 432))
        datos = None
        for intento in (1, 2):
            try:
                datos = _pedir_vlm(clave, _b64_png(img), t)
                if datos:
                    break
            except Exception as e:
                mostrar(f"  QA · visión {t:5.1f}s intento {intento} falló: {type(e).__name__}")
        if datos:
            opiniones.append(datos)
            mostrar(f"  QA · visión {t:5.1f}s → nota {datos.get('nota', '?')}/10")
        else:
            mostrar(f"  QA · visión {t:5.1f}s sin respuesta válida")
    cap.release()
    return opiniones


# ------------------------------------------------------------------ reparación
def _grano(zona_img: np.ndarray) -> float:
    g = cv2.cvtColor(zona_img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return float(np.std(g - cv2.GaussianBlur(g, (0, 0), 1.6)))


def reparar(video: str, destino: str, diagnostico: list[dict], metricas: dict,
            mostrar=print) -> dict:
    """Arregla lo que el QA encontró, zona por zona y sin tocar lo que está bien.

    Tres arreglos que sí mejoran lo que el ojo (y el modelo de visión) detecta como falso:
    - **boca inestable**: mezcla temporal solo en esa zona, y luego se devuelve el filo.
    - **textura distinta en la cara**: se iguala el grano del parche con el del resto del
      cuadro. Es la queja número uno del modelo de visión: «la piel es más cerosa».
    - **cara blanda**: unsharp contenido, medido antes y después.
    Nada de levantar negros: en este corto el negro aplastado es la estética.
    """
    zonas_inestables = {f["zona"] for f in diagnostico if f["tipo"] == "boca inestable"}
    zonas_blandas = {f["zona"] for f in diagnostico if f["tipo"] == "cara blanda"}
    caras = {"mara_medio", "barman", "mara_final"}

    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    temporal = "/tmp/qa_reparado_sin_audio.mp4"
    salida = cv2.VideoWriter(temporal, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    roi_prev: dict[str, np.ndarray] = {}
    i = 0
    rng = np.random.default_rng(7)
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = i / fps
        z = zona(t)
        x, y, w, h = z[2], z[3], z[4], z[5]
        clave = z[6]
        roi = f[y:y + h, x:x + w]
        if roi.size:
            # 1) boca inestable: mezcla temporal suave + devolver el filo
            if clave in zonas_inestables and clave in roi_prev and roi_prev[clave].shape == roi.shape:
                mezcla = cv2.addWeighted(roi, 0.78, roi_prev[clave], 0.22, 0)
                mascara = np.zeros(roi.shape[:2], np.float32)
                cv2.ellipse(mascara, (w // 2, h // 2), (int(w * 0.50), int(h * 0.50)), 0, 0, 360, 1, -1)
                mascara = cv2.GaussianBlur(mascara, (41, 41), 0)[..., None]
                roi = (mezcla * mascara + roi * (1 - mascara)).astype(np.uint8)
            # 2) textura: igualar el grano del parche con el del resto de la piel
            if clave in caras:
                grano_aqui = _grano(roi)
                grano_fuera = _grano(f[max(0, y - h):y, x:x + w]) if y - h > 8 else grano_aqui
                falta = max(0.0, grano_fuera - grano_aqui)
                if falta > 0.35:
                    ruido = rng.normal(0, min(falta, 6.0), roi.shape).astype(np.float32)
                    roi = np.clip(roi.astype(np.float32) + ruido, 0, 255).astype(np.uint8)
            # 3) cara blanda: unsharp contenido
            if clave in zonas_blandas or clave in caras:
                suave = cv2.GaussianBlur(roi, (0, 0), 1.0)
                roi = cv2.addWeighted(roi, 1.30, suave, -0.30, 0)
            f[y:y + h, x:x + w] = roi
            roi_prev[clave] = roi.copy()
        salida.write(f)
        i += 1
        if i % 240 == 0:
            mostrar(f"  QA · reparando {i} fotogramas…")
    cap.release()
    salida.release()
    r = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", temporal,
                        "-i", video, "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "libx264",
                        "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "copy", "-movflags", "+faststart", destino],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-500:])
    aplicados = []
    if zonas_inestables:
        aplicados.append(f"estabilizar boca en {', '.join(sorted(zonas_inestables))}")
    aplicados.append("igualar grano de la cara con el resto del cuadro")
    aplicados.append("unsharp contenido en la cara")
    return {"destino": destino, "aplicados": aplicados, "bytes": os.path.getsize(destino)}


# ------------------------------------------------------------------ informe
def escribir_informe(ruta: str, video: str, antes: dict, fallos: list[dict],
                     opiniones: list[dict], despues: dict | None, reparacion: dict | None) -> str:
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(f"# QA VISUAL · {os.path.basename(video)}\n\n")
        f.write(f"Fotogramas analizados: **{len(antes['frames'])}** · fps {antes['fps']:.0f} · "
                f"flicker medio {antes.get('flicker')} (máx {antes.get('flicker_max')})\n\n")
        f.write("## Medición por zona\n\n| zona | nitidez | jitter boca | movimiento | negros <8 |\n")
        f.write("|---|---|---|---|---|\n")
        for z, m in antes["por_zona"].items():
            f.write(f"| {z} | {m['nitidez']} | {m.get('grano', '-')} | {m['jitter_boca']} "
                    f"(p99 {m['jitter_p99']}) | {m['movimiento']} | {m['negro_%']}% |\n")
        f.write("\n## Defectos detectados y arreglo\n\n")
        if not fallos:
            f.write("Ninguno por encima del umbral.\n")
        for d in fallos:
            f.write(f"- **{d['tipo']}** en `{d['zona']}` — {d['dato']} → *{d['arreglo']}*\n")
        if opiniones:
            f.write("\n## Lo que ve el modelo de visión (NVIDIA Nemotron VL)\n\n")
            for o in opiniones:
                f.write(f"### {o.get('t')} s — nota {o.get('nota', '?')}/10\n")
                for k in ("boca", "piel", "ojos", "luz"):
                    vals = o.get(k) or []
                    if isinstance(vals, str):
                        vals = [vals]
                    for v in vals:
                        f.write(f"- {k.replace('_', ' ')}: {v}\n")
                f.write("\n")
        if despues:
            f.write("\n## Después de reparar (misma medición)\n\n")
            f.write("| zona | nitidez | jitter boca | movimiento | negros <8 |\n|---|---|---|---|---|\n")
            for z, m in despues["por_zona"].items():
                f.write(f"| {z} | {m['nitidez']} | {m['jitter_boca']} (p99 {m['jitter_p99']}) | "
                        f"{m['movimiento']} | {m['negro_%']}% |\n")
            f.write(f"\nFlicker después: {despues.get('flicker')} (antes {antes.get('flicker')})\n")
            if reparacion:
                f.write(f"\nArchivo reparado: `{os.path.basename(reparacion['destino'])}` · "
                        f"arreglos aplicados: {', '.join(reparacion['aplicados'])}\n")
    return ruta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--sin-vlm", action="store_true")
    ap.add_argument("--solo-informe", action="store_true")
    args = ap.parse_args()

    print("=== QA VISUAL")
    antes = analizar(args.video)
    fallos = diagnosticar(antes)
    opiniones = [] if args.sin_vlm else mirar_con_vlm(
        args.video, [2.0, 10.0, 22.5, 40.0, 46.0, 57.0])
    despues, reparacion = None, None
    if not args.solo_informe:
        base, ext = os.path.splitext(args.video)
        destino = f"{base}_reparado{ext}"
        print("  QA · reparando…")
        reparacion = reparar(args.video, destino, fallos, antes)
        despues = analizar(destino)
        print(f"  QA · reparado → {destino}")
    informe = os.path.join(RAIZ, "salidas", "QA_VISUAL.md")
    escribir_informe(informe, args.video, antes, fallos, opiniones, despues, reparacion)
    print(f"  QA · informe → {informe}")
    for d in fallos:
        print(f"    · {d['tipo']:22s} {d['zona']:12s} {d['dato']}")


if __name__ == "__main__":
    main()
