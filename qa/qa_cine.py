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
def _master_actual() -> str:
    """El máster vigente: el TANDA más nuevo de salidas (antes estaba fijo a v6 y, cuando
    se borró ese archivo, el QA del taller medía «sin vídeo» para siempre)."""
    import glob
    cand = sorted(glob.glob(f"{RAIZ}/salidas/TANDA*_v*.mp4")
                  + glob.glob(f"{RAIZ}/salidas/ULTIMA_RONDA_v*.mp4"),
                  key=os.path.getmtime)
    return cand[-1] if cand else f"{RAIZ}/salidas/TANDA1_v11.mp4"


VIDEO = next((a for a in sys.argv[1:] if a.endswith(".mp4")), _master_actual())
SAL = f"{RAIZ}/salidas"
FPS = 24.0

# (t_ini, t_fin, caja_boca, caja_control_piel, placa) — derivadas del rodaje, no a mano.
# Antes estaban tecleadas con los tiempos del montaje v6: al añadir la placa de apertura
# (5 s) el QA medía la pared en vez de la boca.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zonas as _zonas  # noqa: E402

_solo = None
for _a in list(sys.argv[1:]):
    if _a.startswith("--planos="):
        _r = _a.split("=")[1]
        if "-" in _r:
            _x, _y = _r.split("-")
            _solo = list(range(int(_x), int(_y) + 1))
        else:
            _solo = [int(v) for v in _r.split(",")]
ZONAS, DUR_ESCALETA = _zonas.zonas(_solo)
CORTES = _zonas.cortes(_solo)


def _gris(f):
    return cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)


def _hf(parche):
    """energía de alta frecuencia: diferencia con una versión suavizada."""
    return float(np.abs(parche - cv2.GaussianBlur(parche, (0, 0), 1.6)).mean())


def medir_paralaje(video: str, cortes: list[float] | None = None) -> dict:
    """Temblor y continuidad de foco, medidas DENTRO de cada plano.

    Antes se medía el vídeo entero: los 7 cortes del montaje entraban como "aceleración de
    cámara" de miles de píxeles y la nitidez daba un salto en cada corte, así que el
    temblor salía 1,47 px (parecía que la cámara temblaba) y el foco "inestable" al 82 %.
    Un corte no es ni temblor ni desenfoque: se excluyen 2 fotogramas a cada lado del
    corte y el foco se mide por plano.
    """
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
        # nitidez normalizada por el contraste del cuadro: el parpadeo de lámpara y el
        # arañazo vertical (textura de película buscada) cambian el brillo y la varianza
        # cruda, y eso se leía como "foco inestable" sin serlo.
        nit.append(float(cv2.Laplacian(gs.astype(np.uint8), cv2.CV_32F).var() /
                         max(float(gs.var()), 1e-6)))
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
    # máscara de fotogramas válidos: fuera de los cortes
    valido = np.ones(len(acc), bool)
    if cortes:
        for c in cortes:
            f = int(c * FPS)
            valido[max(0, f - 2):f + 3] = False
    acc_v = acc[valido] if valido.any() else acc
    # continuidad de foco: oscilación de la nitidez suavizada, por plano
    k = np.ones(25) / 25.0
    nit_suave = np.convolve(nit, k, mode="same")
    cortes_f = sorted(int(c * FPS) for c in (cortes or [0]))
    bordes = [0] + cortes_f + [len(nit_suave)]
    # el parpadeo de lámpara y el arañazo de película son TEXTURA BUSCADA (drawbox en
    # grado_ffmpeg: 0,35 s cada 6,1 s y 25 ms cada 0,41 s). Miden como salto de nitidez sin
    # serlo: se excluyen sus fotogramas al juzgar el foco.
    t = np.arange(len(nit)) / FPS
    gate = (np.mod(t, 6.1) < 0.40) | (np.mod(t, 0.41) < 0.05)
    focos = []
    for a, b in zip(bordes[:-1], bordes[1:]):
        seg = nit_suave[a + 13:b - 13]
        m = ~gate[a + 13:b - 13]
        seg = seg[m] if m.sum() > 30 else seg
        if len(seg) > 30:
            focos.append(float(np.std(seg) / max(np.mean(seg), 1e-6)))
    foco = float(np.median(focos)) if focos else 0.0
    return dict(temblor_px=float(acc_v.mean()), temblor_p95=float(np.percentile(acc_v, 95)),
                deriva_bordes=float(est), foco_inestable=foco, foco_peor=float(max(focos) if focos else 0),
                nitidez_mediana=float(np.median(nit)), mov_medio_px=float(np.abs(mov).mean()))


def _hf_placa(placa: str, caja, cara) -> float:
    """Alta frecuencia de una zona en la PLACA original (referencia de textura real)."""
    import rodar2 as R
    img = cv2.resize(cv2.imread(f"{R.BASE}/{placa}"), (1280, 720))
    x, y, w, h = [int(v) for v in caja]
    x, y = max(0, x), max(0, y)
    return _hf(cv2.cvtColor(img[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY).astype(np.float32))


def _un_frame(a: dict, f, z, t: float, tramos_habla) -> None:
    """Acumula las medidas de un fotograma en la zona z (ver medir_boca)."""
    ini, fin, (bx, by, bw, bh), (cx, cy, cw, ch), nombre, plato = z
    g = _gris(f)
    b = g[by:by + bh, bx:bx + bw]
    c = g[cy:cy + ch, cx:cx + cw]
    if b.size == 0 or c.size == 0:
        return
    a["hf_b"].append(_hf(b)); a["hf_c"].append(_hf(c))
    a["con_b"].append(float(np.percentile(b, 95) - np.percentile(b, 5)))
    a["con_c"].append(float(np.percentile(c, 95) - np.percentile(c, 5)))
    gx = np.abs(np.diff(g[max(0, by):by + bh, max(0, bx - 3):max(bx + bw + 2, 2)], axis=1))
    a["costura"].append(float(gx.mean()))
    if not _zonas.en_habla(t, tramos_habla):
        # .copy() imprescindible: los recortes son VISTAS del cuadro completo y guardarlos
        # así mantenía 1416 fotogramas de 1280×720 en memoria (833 MB y muere por OOM).
        a["sil_b"].append(b.copy()); a["sil_c"].append(c.copy())


def medir_boca(video: str, tramos_habla=None) -> dict:
    """Realismo del parche de labios contra la piel de la misma cara.

    · textura / textura_vs_placa: ¿el parche conserva la alta frecuencia de la placa?
    · nervios: temblor del parche medido SOLO cuando el personaje calla. Con voz, la
      segunda diferencia temporal de la boca es articulación, no defecto: así se
      reportaba 2,4× la piel con la boca simplemente hablando.
    """
    tramos_habla = tramos_habla or []
    out = {}
    cap = cv2.VideoCapture(video)
    # una sola pasada por el vídeo (con cap.set() por fotograma tardaba 9,5 min)
    acum = {z[4]: dict(hf_b=[], hf_c=[], con_b=[], con_c=[], costura=[], sil_b=[], sil_c=[])
            for z in ZONAS}
    k = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = k / FPS
        k += 1
        for z in ZONAS:
            if z[0] <= t < z[1]:
                _un_frame(acum[z[4]], f, z, t, tramos_habla)
    for ini, fin, (bx, by, bw, bh), (cx, cy, cw, ch), nombre, plato in ZONAS:
        a = acum[nombre]
        hf_b, hf_c, con_b, con_c, costura = (a["hf_b"], a["hf_c"], a["con_b"],
                                             a["con_c"], a["costura"])
        sil_b, sil_c = a["sil_b"], a["sil_c"]
        if len(hf_b) < 5:
            out[nombre] = dict(medible=False)
            continue

        def nerv(serie):
            if len(serie) < 4:
                return float("nan")
            a = np.stack(serie)
            return float(np.abs(a[2:] - 2 * a[1:-1] + a[:-2]).mean())

        try:
            hf_b_p = _hf_placa(plato, (bx, by, bw, bh), None)
            hf_c_p = _hf_placa(plato, (cx, cy, cw, ch), None)
            rel = (np.mean(hf_b) / max(hf_b_p, 1e-6)) / (np.mean(hf_c) / max(hf_c_p, 1e-6))
        except Exception:
            rel = float("nan")
        out[nombre] = dict(
            medible=True,
            textura_vs_placa=float(rel),
            textura_boca=float(np.mean(hf_b) / max(np.mean(hf_c), 1e-6)),
            contraste_boca=float(np.mean(con_b) / max(np.mean(con_c), 1e-6)),
            costura=float(np.mean(costura)),
            nervios=float(nerv(sil_b) / max(nerv(sil_c), 1e-6)),
            fotogramas_silencio=len(sil_b),
        )
    cap.release()
    return out


def main() -> None:
    if not os.path.exists(VIDEO):
        raise SystemExit(f"no existe {VIDEO}")
    print(f"QA de cine sobre {os.path.basename(VIDEO)}")
    par = medir_paralaje(VIDEO, CORTES)
    print(f"  paralaje: temblor {par['temblor_px']:.3f} px (p95 {par['temblor_p95']:.3f}) · "
          f"deriva de bordes {par['deriva_bordes']:.3f} · foco inestable {par['foco_inestable'] * 100:.1f}% · "
          f"nitidez {par['nitidez_mediana'] * 1000:.0f} (×1000, normalizada)")
    boca = medir_boca(VIDEO, _zonas.habla(_solo))
    for n, v in boca.items():
        if v.get("medible"):
            print(f"  boca {n}: textura {v['textura_boca']:.2f}× la piel · "
                  f"vs placa {v.get('textura_vs_placa', float('nan')):.2f}× · "
                  f"contraste {v['contraste_boca']:.2f}× · costura {v['costura']:.1f} · "
                  f"nervios {v['nervios']:.2f}× (en {v['fotogramas_silencio']} f de silencio)")
        else:
            print(f"  boca {n}: sin datos")
    d = dict(video=os.path.basename(VIDEO), paralaje=par, boca=boca)
    with open(f"{SAL}/QA_CINE.json", "w") as f:
        json.dump(d, f, indent=1)


if __name__ == "__main__":
    main()
