#!/usr/bin/env python3
"""
2.5D POR PROFUNDIDAD — sustituye el recorte GrabCut por un mapa de profundidad real.

El paralaje anterior movía DOS capas (sujeto recortado + fondo rellenado) con zooms
distintos. Eso obliga a que exista un borde de recorte, y ese borde se desliza sobre el
fondo: se ve como un cartón pegado y "tiembla" porque la cámara de mano se simulaba con
dos senos de periodo 5–17 fotogramas.

Aquí se deforma la imagen ENTERA con un campo de desplazamiento proporcional a la
profundidad (Depth Anything V2 Small, ONNX en CPU, 27 MB, ~1,5 s por placa). No hay capas,
no hay recorte, no hay borde: la parallax sale continua, como un dolly de verdad.

Medido contra el método anterior en `qa/cerebro.py` (tira de 48 cuadros, mara_medio).
"""
from __future__ import annotations

import os

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 27 MB: vive en /tmp y se re-descarga solo, para no gastar el presupuesto del workspace
MODELO = os.environ.get("PROFUNDIDAD_ONNX", "/tmp/modelos/depth_v2_small.onnx")
URL_MODELO = ("https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/"
              "onnx/model_quantized.onnx")
_CACHE: dict[str, np.ndarray] = {}
_SESION = None


def _sesion():
    global _SESION
    if _SESION is None:
        import onnxruntime as ort
        if not os.path.exists(MODELO):
            import urllib.request
            print("    · bajando Depth Anything V2 Small (27 MB)…")
            os.makedirs(os.path.dirname(MODELO), exist_ok=True)
            with urllib.request.urlopen(URL_MODELO, timeout=600) as r, open(MODELO, "wb") as f:
                f.write(r.read())
        so = ort.SessionOptions()
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        _SESION = ort.InferenceSession(MODELO, sess_options=so, providers=["CPUExecutionProvider"])
    return _SESION


def profundidad(placa: np.ndarray, clave: str = "", guardar: bool = True) -> np.ndarray:
    """Devuelve un mapa (H, W) float32 con 0 = fondo, 1 = lo más cercano a cámara."""
    if clave and clave in _CACHE:
        return _CACHE[clave]
    npy = f"{RAIZ}/cortometraje/profundidad/{os.path.basename(clave)}.npy" if clave else ""
    if clave and os.path.exists(npy):
        D = np.load(npy)
        if D.shape == placa.shape[:2]:
            _CACHE[clave] = D
            return D
    s = _sesion()
    H, W = placa.shape[:2]
    x = cv2.resize(placa, (518, 518), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    x = (x - np.array([0.485, 0.456, 0.406])) / np.array([0.229, 0.224, 0.225])
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    d = s.run(None, {s.get_inputs()[0].name: x})[0]
    d = np.squeeze(d)
    d = (d - d.min()) / max(float(np.ptp(d)), 1e-6)
    d = cv2.resize(d, (W, H), interpolation=cv2.INTER_CUBIC)
    d = np.clip(cv2.GaussianBlur(d, (0, 0), 2.0), 0, 1)   # se suaviza: la profundidad no
    D = d.astype(np.float32)                              # tiene bordes duros
    if clave:
        _CACHE[clave] = D
        if guardar:
            os.makedirs(os.path.dirname(npy), exist_ok=True)
            np.save(npy, D)
    return D


def _campo(W: int, H: int, D: np.ndarray, zoom: float, pan_x: float, pan_y: float,
           foco: float = 0.55, fuerza: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Campo de desplazamiento (backward warping) con la profundidad como factor.

    `foco` es el plano que no se mueve (0 = fondo, 1 = primer plano). Lo que está más
    cerca que el foco se desplaza hacia un lado y lo que está más lejos hacia el otro:
    eso es lo que el ojo lee como parallax y no como cartón.
    """
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W / 2.0, H / 2.0
    w = (D - foco) * fuerza                     # >0 cerca, <0 lejos
    # desplazamiento lateral por profundidad
    map_x = xx - pan_x * w
    map_y = yy - pan_y * w
    # zoom radial, también graduado por profundidad (lo cercano crece más)
    s = 1.0 + (zoom - 1.0) * (0.35 + 1.30 * D)
    map_x = cx + (map_x - cx) / s
    map_y = cy + (map_y - cy) / s
    return map_x.astype(np.float32), map_y.astype(np.float32)


def movimiento_suave(i: int, n: int, amplitud_px: float = 9.0, deriva_px: float = 1.0,
                     respirar: bool = True) -> dict:
    """Movimiento de cámara CONTINUO y de baja frecuencia.

    El anterior usaba sin(i*0.37) + sin(i*1.13): periodos de 17 y 5,5 fotogramas, o sea
    un temblor de 4 Hz que ningún operador de cámara produce. Aquí la deriva es de ~2,5 s
    y la respiración de ~4 s, con la componente rápida por debajo de 0,25 px.
    """
    t = i / 24.0
    dur = max(n / 24.0, 1e-3)
    prog = i / max(n - 1, 1)
    pan = amplitud_px * float(np.sin(np.pi * prog))            # entra y sale suave
    dx = pan + deriva_px * float(np.sin(2 * np.pi * t / 2.5)) + 0.25 * deriva_px * float(
        np.sin(2 * np.pi * t / 1.1))
    dy = 0.35 * pan + deriva_px * float(np.cos(2 * np.pi * t / 3.1))
    if respirar:
        dy -= 1.1 * float(np.sin(2 * np.pi * t / 4.2))
    return dict(zoom=1.0 + 0.045 * float(np.sin(np.pi * prog)) + 0.012 * prog,
                pan_x=dx, pan_y=dy, prog=prog, duracion=dur)


# compatibilidad con los nombres del rodaje anterior
MOVIMIENTOS = {"in": 1.0, "out": -1.0, "der": 1.0, "izq": -1.0, "sube": 1.0, "fijo": 0.35}


def cuadro(placa: np.ndarray, D: np.ndarray, mov: str, i: int, n: int,
           intensidad: float = 1.0) -> np.ndarray:
    m = movimiento_suave(i, n, amplitud_px=9.0 * intensidad, deriva_px=1.0 * intensidad,
                         respirar=True)
    signo = MOVIMIENTOS.get(mov, 1.0)
    zoom = 1.0 + (m["zoom"] - 1.0) * intensidad
    if mov in ("in", "fijo"):
        pan_x = m["pan_x"] * 0.25 * signo
    elif mov == "out":
        pan_x = -m["pan_x"] * 0.25
        zoom = 1.0 + (1.05 - m["zoom"]) * intensidad
    else:
        pan_x = m["pan_x"] * signo
    mx, my = _campo(placa.shape[1], placa.shape[0], D, zoom, pan_x, m["pan_y"] * 0.6,
                    foco=0.55, fuerza=1.0)
    salida = cv2.remap(placa, mx, my, interpolation=cv2.INTER_LANCZOS4,
                       borderMode=cv2.BORDER_REFLECT)
    return salida


def desenfocar_por_profundidad(img: np.ndarray, D: np.ndarray, sigma_fondo: float = 3.0,
                               cara: tuple | None = None) -> np.ndarray:
    """Foco graduado por profundidad, con la cara protegida.

    Antes el plano de foco era fijo (D > 0.7 nítido) y en `puerta.jpg` el sujeto está a
    media distancia: **la cara salía borrosa** mientras el fondo del diner quedaba nítido
    (el peor error posible: el ojo va al fondo). Ahora el plano de foco se mide en la cara
    (mediana de D dentro de la caja calibrada) y se deja nítido todo lo que esté a esa
    distancia o más cerca, con una banda de transición de 0,22 de profundidad.
    """
    suave = cv2.GaussianBlur(img, (0, 0), sigma_fondo)
    if cara is not None:
        x, y, w, h = [int(v) for v in cara]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(D.shape[1], x + w), min(D.shape[0], y + h)
        zona = D[y0:y1, x0:x1]
        prof = float(np.median(zona)) if zona.size else 0.62
    else:
        prof = float(np.percentile(D, 85))
    a = np.clip((D - (prof - 0.10)) / 0.22, 0, 1)[..., None]   # 1 = a foco o por delante
    if cara is not None:
        # la cara, nítida sí o sí: elíptica con borde suave para no recortar el pelo
        m = np.zeros(D.shape, np.float32)
        cx, cy = int(cara[0] + cara[2] / 2), int(cara[1] + cara[3] / 2)
        cv2.ellipse(m, (cx, cy), (int(cara[2] * 0.85), int(cara[3] * 1.05)), 0, 0, 360, 1, -1)
        m = cv2.GaussianBlur(m, (0, 0), max(cara[2] * 0.12, 3))[..., None]
        a = np.maximum(a, m)
    return (img * a + suave * (1 - a)).astype(np.uint8)
