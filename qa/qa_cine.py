#!/usr/bin/env python3
"""
QA DE CINE — las dos cosas que el QA anterior no medía.

① PARALAJE (el "efecto 3D cinematográfico irregular")
   · temblor: segunda diferencia del movimiento global entre cuadros (px). Un dolly de
     verdad acelera poco; una cámara simulada con senos de 5-17 fotogramas acelera mucho.
   · deriva de bordes: cuánto cambia el mapa de bordes entre cuadros (cartón pegado).
   · parpadeo local: desviación temporal media por píxel (textura que hierve).
   · continuidad de foco: variación de nitidez a lo largo del plano (si "respira" el foco).

② REALISMO DE BOCA (el "los labios se ven falsos")
   Compara la zona del parche de labios contra una zona de control de la MISMA cara
   (mejilla/frente). Si el parche tiene menos textura que la piel de al lado, el ojo lo
   lee como plástico, aunque la boca abra bien.
   · textura_boca = energía de alta frecuencia boca / control  (1,0 = igual que la piel)
   · contraste_boca = (p95-p5) boca / control
   · costura = salto de gradiente en el borde de la caja de boca
   · nervios = segunda diferencia temporal boca / control (parche que vibra solo)

Uso: python3 qa/qa_cine.py [video] [--json]
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO = next((a for a in sys.argv[1:] if a.endswith(".mp4")), f"{RAIZ}/salidas/ULTIMA_RONDA_v6_16x9.mp4")
SAL = f"{RAIZ}/salidas"
FPS = 24.0

# (t_ini, t_fin, caja_boca, caja_control_piel)
ZONAS = [
    (8.90, 11.40, (617, 241, 74, 58), (600, 160, 90, 50), "mara_medio"),
    (20.80, 25.40, (700, 410, 150, 95), (640, 300, 140, 70), "barman"),
    (44.80, 47.30, (615, 412, 150, 100), (600, 300, 130, 70), "mara_final"),
]


def _gris(f):
    return cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)


def _hf(parche):
    """energía de alta frecuencia: diferencia con una versión suavizada."""
    return float(np.abs(parche - cv2.GaussianBlur(parche, (0, 0), 1.6)).mean())


def medir_paralaje(video: str) -> dict:
    cap = cv2.VideoCapture(video)
    prev = None
    prev_borde = None
    mov, nit = [], []
    est_acum, est_n = 0.0, 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        g = _gris(f)
        gs = cv2.resize(g, (640, 360), interpolation=cv2.INTER_AREA)
        nit.append(float(cv2.Laplacian(gs.astype(np.uint8), cv2.CV_32F).var()))
        borde = cv2.Laplacian(gs, cv2.CV_32F)
        if prev_borde is not None:                 # se acumula: sin guardar 1440 mapas
            est_acum += float(np.abs(borde - prev_borde).mean()); est_n += 1
        prev_borde = borde
        if prev is not None:
            (dx, dy), _ = cv2.phaseCorrelate(prev, gs)
            mov.append((dx, dy))
        prev = gs
    cap.release()
    mov = np.array(mov) if mov else np.zeros((1, 2))
    acc = np.sqrt((np.diff(mov, axis=0) ** 2).sum(1)) if len(mov) > 2 else np.zeros(1)
    est = (est_acum / max(est_n, 1)) / 255.0
    nit = np.array(nit)
    # continuidad de foco: cuánto oscila la nitidez suavizada a lo largo del plano
    k = np.ones(25) / 25.0
    nit_suave = np.convolve(nit, k, mode="same")
    foco = float(np.std(nit_suave[25:-25]) / max(np.mean(nit_suave[25:-25]), 1e-6))
    return dict(temblor_px=float(acc.mean()), temblor_p95=float(np.percentile(acc, 95)),
                deriva_bordes=float(est), foco_inestable=foco,
                nitidez_mediana=float(np.median(nit)), mov_medio_px=float(np.abs(mov).mean()))


def medir_boca(video: str) -> dict:
    """Realismo del parche de labios contra la piel de la misma cara."""
    out = {}
    cap = cv2.VideoCapture(video)
    for ini, fin, (bx, by, bw, bh), (cx, cy, cw, ch), nombre in ZONAS:
        hf_b, hf_c, con_b, con_c, costura, nervios, prev = [], [], [], [], [], [], {}
        vals = {"b": [], "c": []}
        for k in range(int(ini * FPS), int(fin * FPS)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, k)
            ok, f = cap.read()
            if not ok:
                break
            g = _gris(f)
            b = g[by:by + bh, bx:bx + bw]
            c = g[cy:cy + ch, cx:cx + cw]
            if b.size == 0 or c.size == 0:
                continue
            hf_b.append(_hf(b)); hf_c.append(_hf(c))
            con_b.append(float(np.percentile(b, 95) - np.percentile(b, 5)))
            con_c.append(float(np.percentile(c, 95) - np.percentile(c, 5)))
            # costura: |gradiente| en el borde de la caja contra el interior cercano
            anillo_x = [bx - 3, bx + bw + 2]
            gx = np.abs(np.diff(g[max(0, by):by + bh, min(anillo_x[0], g.shape[1] - 1):max(anillo_x[1], 2)], axis=1))
            costura.append(float(gx.mean()))
            vals["b"].append(b.astype(np.float32)); vals["c"].append(c.astype(np.float32))
        if len(hf_b) < 5:
            out[nombre] = dict(medible=False)
            continue
        # nervios: segunda diferencia temporal (aceleración) boca vs control
        def nerv(serie):
            a = np.stack(serie)
            if len(a) < 3:
                return 0.0
            return float(np.abs(a[2:] - 2 * a[1:-1] + a[:-2]).mean())
        out[nombre] = dict(
            medible=True,
            textura_boca=float(np.mean(hf_b) / max(np.mean(hf_c), 1e-6)),
            contraste_boca=float(np.mean(con_b) / max(np.mean(con_c), 1e-6)),
            costura=float(np.mean(costura)),
            nervios=float(nerv(nervios["b"]) / max(nerv(nervios["c"]), 1e-6)) if False else
            float(nerv(vals["b"]) / max(nerv(vals["c"]), 1e-6)),
        )
    cap.release()
    return out


def main() -> None:
    if not os.path.exists(VIDEO):
        raise SystemExit(f"no existe {VIDEO}")
    print(f"QA de cine sobre {os.path.basename(VIDEO)}")
    par = medir_paralaje(VIDEO)
    print(f"  paralaje: temblor {par['temblor_px']:.3f} px (p95 {par['temblor_p95']:.3f}) · "
          f"deriva de bordes {par['deriva_bordes']:.3f} · foco inestable {par['foco_inestable'] * 100:.1f}% · "
          f"nitidez {par['nitidez_mediana']:.0f}")
    boca = medir_boca(VIDEO)
    for n, v in boca.items():
        if v.get("medible"):
            print(f"  boca {n}: textura {v['textura_boca']:.2f}× la piel · "
                  f"contraste {v['contraste_boca']:.2f}× · costura {v['costura']:.1f} · nervios {v['nervios']:.2f}×")
        else:
            print(f"  boca {n}: sin datos")
    d = dict(video=os.path.basename(VIDEO), paralaje=par, boca=boca)
    with open(f"{SAL}/QA_CINE.json", "w") as f:
        json.dump(d, f, indent=1)


if __name__ == "__main__":
    main()
