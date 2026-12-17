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
    # la caché de mapas va a /tmp, NO al taller: 3,7 MB por placa y el presupuesto son
    # 128 MB. Esta carpeta llegó a 25 MB sin que nadie la viera (lección 11).
    npy = (f"/tmp/fresas_profundidad/{os.path.basename(clave)}.npy" if clave else "")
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
    """Movimiento de cámara REAL: un travelling con recorrido, no un latido.

    Lo que había no era un movimiento de cámara, era una respiración: el zoom apenas
    cambiaba un 4-6 % y el desplazamiento lateral quedaba en 2 px porque además se
    multiplicaba por 0,25 al aplicarlo. La autopsia lo midió: los planos 1 y 3 se movían
    **0,064 y 0,170 px por fotograma** — indistinguible de una foto con un zoom lento.
    Un operador no mueve la cámara así: hace un recorrido con arranque y frenada.

    Aquí el recorrido es explícito y se reparte con una curva de suavizado (arranca
    despacio, acelera, frena): el desplazamiento total se ve, y la aceleración sigue siendo
    baja (nada de temblor). `amplitud_px` es el recorrido lateral TOTAL en píxeles.
    """
    prog = i / max(n - 1, 1)
    e = prog * prog * (3 - 2 * prog)            # smoothstep: arranque y frenada suaves
    t = i / 24.0
    # recorrido lateral: de -A/2 a +A/2, más una deriva lenta (respiración del operador)
    dx = amplitud_px * (e - 0.5) + deriva_px * float(np.sin(2 * np.pi * t / 3.7))
    dy = 0.30 * amplitud_px * (e - 0.5) + (1.1 * float(np.sin(2 * np.pi * t / 4.2))
                                           if respirar else 0.0)
    return dict(zoom=1.0 + 0.115 * e, pan_x=dx, pan_y=dy, prog=prog, ease=e)


# compatibilidad con los nombres del rodaje anterior
MOVIMIENTOS = {"in": 1.0, "out": -1.0, "der": 1.0, "izq": -1.0, "sube": 1.0, "fijo": 0.35}


def cuadro(placa: np.ndarray, D: np.ndarray, mov: str, i: int, n: int,
           intensidad: float = 1.0) -> np.ndarray:
    """Travelling 2.5D: recorrido real + parallax por profundidad.

    `mov` decide el gesto: «in» empuja hacia el sujeto, «der/izq» desplaza la cámara de
    lado (el fondo se mueve menos que el sujeto: eso es lo que se lee como profundidad),
    «out» abre el plano y «fijo» se queda en una deriva de operador.
    """
    # Recorridos subidos tras medir: con 6/26 px el máster se movía 0,06-0,22 px por
    # fotograma (la autopsia lo marcaba «plano casi muerto»). Un travelling que se ve
    # ronda 0,4-0,8 px/fotograma en el borde del cuadro.
    RECORRIDO = {"in": 14.0, "out": 14.0, "der": 44.0, "izq": 44.0, "sube": 20.0, "fijo": 7.0}
    amp = RECORRIDO.get(mov, 8.0) * intensidad
    m = movimiento_suave(i, n, amplitud_px=amp, deriva_px=1.2 * intensidad, respirar=True)
    if mov == "out":
        # abrir: el recorrido va al revés y el zoom decrece
        m["pan_x"] = -m["pan_x"]
        m["zoom"] = 2.0 - m["zoom"]
    if mov == "izq":
        m["pan_x"] = -m["pan_x"]
    if mov in ("in", "fijo", "out"):
        # el empuje no necesita tanto lateral: parte del recorrido se va en el zoom
        m["pan_x"] *= 0.35
    mx, my = _campo(placa.shape[1], placa.shape[0], D, m["zoom"], m["pan_x"], m["pan_y"],
                    foco=0.52, fuerza=1.0)
    salida = cv2.remap(placa, mx, my, interpolation=cv2.INTER_LANCZOS4,
                       borderMode=cv2.BORDER_REFLECT)
    return salida


def desenfocar_por_profundidad(img: np.ndarray, D: np.ndarray, sigma_fondo: float = 1.4,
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
        # sin cara calibrada, el plano de foco es el CENTRO del cuadro (donde el director
        # pone el sujeto: la taza, la mano), no el percentil 85 de todo el fotograma —
        # con eso el 80 % de un plano de detalle quedaba desenfocado.
        h, w = D.shape
        centro = D[int(h * 0.28):int(h * 0.78), int(w * 0.30):int(w * 0.70)]
        prof = float(np.median(centro)) if centro.size else float(np.percentile(D, 85))
    # Banda de foco ancha: con 0,22 el 80 % del cuadro quedaba desenfocado y la autopsia
    # midió el plano a 0,13-0,22 de la nitidez de su placa (imagen blanda). Las placas ya
    # traen bokeh: el desenfoque extra sólo tiene que separar el fondo lejano.
    a = np.clip((D - (prof - 0.16)) / 0.32, 0, 1)[..., None]   # 1 = a foco o por delante
    if cara is not None:
        # la cara, nítida sí o sí: elíptica con borde suave para no recortar el pelo
        m = np.zeros(D.shape, np.float32)
        cx, cy = int(cara[0] + cara[2] / 2), int(cara[1] + cara[3] / 2)
        cv2.ellipse(m, (cx, cy), (int(cara[2] * 0.85), int(cara[3] * 1.05)), 0, 0, 360, 1, -1)
        m = cv2.GaussianBlur(m, (0, 0), max(cara[2] * 0.12, 3))[..., None]
        a = np.maximum(a, m)
    return (img * a + suave * (1 - a)).astype(np.uint8)
