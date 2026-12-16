#!/usr/bin/env python3
"""
CALIBRACIÓN AUTOMÁTICA DE PLACAS — cajas de cara, boca y ojos sin adivinar.

Antes cada placa se calibraba a ojo con una rejilla y quedaba escrita a mano en `PLACAS`
(«caja en el centro del cuadro: la boca se abría EN EL DELANTAL», decía el comentario del
rodaje anterior). Aquí se mide: FaceLandmarker encuentra la cara en la placa, y de la malla
de 478 puntos salen la caja de cara, la de boca y las dos de ojos. Si no hay cara, lo dice
y no inventa nada.

Uso:  python3 cortometraje/calibrar.py cortometraje/plates3/puerta.jpg
Salida: cajas en JSON por stdout y guardadas en cortometraje/calibracion.json
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# índices de la malla (MediaPipe FaceMesh / FaceLandmarker)
BOCA_EXTERIOR = [61, 291, 0, 17, 199, 405]      # comisuras, centro labio sup/inf
LABIO_SUP, LABIO_INF = 13, 14
OJO_IZQ = [33, 133, 159, 145]
OJO_DER = [362, 263, 386, 374]
MENTON, FRENTE = 152, 10


def _landmarker():
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplc")
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    modelo = f"{RAIZ}/modelos/face_landmarker.task"
    return mp, vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=modelo), num_faces=1,
        output_face_blendshapes=False, min_face_detection_confidence=0.15,
        min_face_presence_confidence=0.15, min_tracking_confidence=0.15))


def calibrar(ruta: str, W: int = 1280, H: int = 720) -> dict | None:
    img = cv2.imread(ruta)
    if img is None:
        raise SystemExit(f"no se puede leer {ruta}")
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
    mp, fl = _landmarker()
    # Búsqueda multi-escala: el detector falla con caras pequeñas en un plano general.
    # Se prueban ventanas solapadas a varias ampliaciones y se queda la cara más grande
    # (en proporción) que el detector acepte. MediaPipe necesita la cara con contexto.
    candidatos = []
    for frac in (1.0, 0.62, 0.42, 0.30):
        ww, hh = int(W * frac), int(H * frac)
        for fy in (0.0, 0.5, 1.0) if frac < 1 else (0.0,):
            for fx in (0.0, 0.5, 1.0) if frac < 1 else (0.0,):
                x0 = int((W - ww) * fx)
                y0 = int((H - hh) * fy)
                for escala in (1.0, 1.6, 2.4):
                    g = cv2.resize(img[y0:y0 + hh, x0:x0 + ww], None, fx=escala, fy=escala,
                                   interpolation=cv2.INTER_CUBIC)
                    if max(g.shape[:2]) > 1600:
                        continue
                    r = fl.detect(mp.Image(image_format=mp.ImageFormat.SRGB,
                                           data=cv2.cvtColor(g, cv2.COLOR_BGR2RGB)))
                    if not r.face_landmarks:
                        continue
                    L0 = r.face_landmarks[0]
                    p0 = np.array([[p.x * g.shape[1], p.y * g.shape[0]] for p in L0]) / escala
                    lado = float(max(p0[:, 0].max() - p0[:, 0].min(),
                                     p0[:, 1].max() - p0[:, 1].min()))
                    candidatos.append((lado, escala, (x0, y0, ww, hh)))
    if not candidatos:
        return None
    _, escala, (x0, y0, ww, hh) = max(candidatos, key=lambda c: c[0])
    if True:
        g = cv2.resize(img[y0:y0 + hh, x0:x0 + ww], None, fx=escala, fy=escala,
                       interpolation=cv2.INTER_CUBIC)
        r = fl.detect(mp.Image(image_format=mp.ImageFormat.SRGB,
                               data=cv2.cvtColor(g, cv2.COLOR_BGR2RGB)))
        L = r.face_landmarks[0]
        pts = np.array([[p.x * g.shape[1], p.y * g.shape[0]] for p in L]) / escala
        pts[:, 0] += x0
        pts[:, 1] += y0
        # caja de cara: entre los extremos de la malla, con margen para pelo/barbilla
        x1, y1 = pts.min(0)
        x2, y2 = pts.max(0)
        lado = max(x2 - x1, y2 - y1) * 1.12
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        cara = (int(cx - lado / 2), int(cy - lado / 2), int(lado), int(lado))
        # boca: envolvente de los puntos de boca
        b = pts[BOCA_EXTERIOR + [LABIO_SUP, LABIO_INF]]
        bx1, by1 = b.min(0)
        bx2, by2 = b.max(0)
        # la envolvente de la malla se estira con la barbilla/el flequillo: se acota a
        # proporciones anatómicas (boca ≈ 22 % del alto de cara, 45 % del ancho)
        bw_ = min(bx2 - bx1, int(0.45 * (cara[2])))
        bh_ = min(by2 - by1, int(0.22 * (cara[3])))
        boca = (int((bx1 + bx2) / 2), int((by1 + by2) / 2),
                int(bw_ * 1.25), int(bh_ * 1.6))
        # ojos: envolvente de los cuatro puntos de cada ojo
        def caja(puntos):
            p = pts[puntos]
            a1, b1 = p.min(0)
            a2, b2 = p.max(0)
            return [int(a1), int(b1), int((a2 - a1) * 1.25), int((b2 - b1) * 1.6)]
        ojos = [caja(OJO_IZQ), caja(OJO_DER)]
        return dict(placa=os.path.basename(ruta), cara=cara, boca=boca, ojos=ojos,
                    escala=escala, puntos=int(len(pts)))
    return None


def main() -> None:
    rutas = [a for a in sys.argv[1:] if a.endswith((".jpg", ".png"))]
    if not rutas:
        sys.exit("uso: calibrar.py placa1.jpg [placa2.jpg ...]")
    salida = f"{RAIZ}/cortometraje/calibracion.json"
    try:
        with open(salida) as f:
            base = json.load(f)
    except Exception:                                              # noqa: BLE001
        base = {}
    for r in rutas:
        res = calibrar(r)
        if res is None:
            print(f"  ✗ {os.path.basename(r)}: no encuentro cara (no se calibra a ojo)")
            continue
        base[os.path.basename(r)] = res
        print(f"  ✓ {res['placa']}: cara={tuple(res['cara'])} boca={tuple(res['boca'])} "
              f"ojos={res['ojos']} (escala {res['escala']}×, {res['puntos']} puntos)")
    with open(salida, "w") as f:
        json.dump(base, f, indent=1)


if __name__ == "__main__":
    main()
