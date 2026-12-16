#!/usr/bin/env python3
"""ZONAS DE MEDIDA DERIVADAS DEL RODAJE — se acabaron las cajas escritas a mano.

`qa_cine.py` medía la boca con tres cajas tecleadas a ojo y tiempos absolutos del montaje
v6. Al meter la placa nueva (5 s al principio) todas las ventanas se corrieron y el QA
medía la pared. Aquí las zonas salen de la propia escaleta (`rodar2.PLANOS`) y de las
cajas calibradas (`rodar2.PLACAS`, medidas con FaceLandmarker), así que cualquier cambio
de montaje recalcula solo.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cortometraje"))


def zonas(solo=None):
    import rodar2 as R
    planos = R.PLANOS if not solo else [R.PLANOS[i - 1] for i in solo]
    t, out = 0.0, []
    for p in planos:
        d = R.PLACAS.get(p["plato"], {})
        if d.get("boca") and p.get("boca"):
            bx, by, bw, bh = d["boca"]
            cx, cy, cw, ch = d.get("cara", (bx - 90, by - 140, 180, 180))
            # control de piel: mejilla izquierda, misma distancia al eje de la cara
            # mejilla: dentro de la caja de cara, a media altura entre ojo y boca
            ctrl = (cx + int(cw * 0.10), cy + int(ch * 0.30), int(cw * 0.30), int(ch * 0.18))
            # ventana = el plano entero; el habla se descuenta aparte con `habla()`
            out.append((round(t, 2), round(t + p["dur"], 2),
                        (bx - bw // 2, by - bh // 2, bw, bh), ctrl,
                        os.path.basename(p["plato"]).replace(".jpg", ""), p["plato"]))
        t += p["dur"]
    return out, t


def habla(solo=None):
    """Tramos con voz (absolutos), leídos de los wav reales del build.

    Sin esto, «nervios» medía la ARTICULACIÓN de la boca (que se mueva al hablar es lo
    correcto) y salía 2,4× la piel. El temblor del parche solo se puede juzgar cuando el
    personaje calla.
    """
    import glob
    import wave
    import rodar2 as R
    idx = solo if solo else list(range(1, len(R.PLANOS) + 1))
    # duración real de cada réplica: linea_<plano-1>_<t*10>.wav
    dur = {}
    for f in glob.glob(f"{R.BASE}/build2_t*/linea_*.wav"):
        base = os.path.basename(f)[:-4]
        try:
            _, pi, tt = base.split("_")
            with wave.open(f, "rb") as w:
                dur[(int(pi), int(tt))] = w.getnframes() / float(w.getframerate())
        except Exception:
            continue
    t, out = 0.0, []
    for i in idx:
        p = R.PLANOS[i - 1]
        for (quien, texto, tt, _propia) in p["lineas"]:
            d = dur.get((i - 1, int(round(tt * 10))), 0.075 * len(texto) + 0.8)
            out.append((round(t + tt - 0.15, 2), round(t + tt + d + 0.15, 2)))
        t += p["dur"]
    return out


def en_habla(t: float, tramos) -> bool:
    return any(a <= t <= b for a, b in tramos)


def cortes(solo=None):
    """Instantes de corte del montaje (sin el 0): lo que NO es temblor ni desenfoque."""
    z, _ = zonas(solo)
    import rodar2 as R
    ps = R.PLANOS if not solo else [R.PLANOS[i - 1] for i in solo]
    t, out = 0.0, []
    for p in ps[:-1]:
        t += p["dur"]
        out.append(round(t, 3))
    return out


if __name__ == "__main__":
    sel = None
    if len(sys.argv) > 1:
        a = sys.argv[1]
        sel = list(range(*[int(v) for v in a.split("-")])) if "-" in a else [int(v) for v in a.split(",")]
        if "-" in a:
            x, y = [int(v) for v in a.split("-")]
            sel = list(range(x, y + 1))
    z, dur = zonas(sel)
    for v in z:
        print(v)
    print(f"duración total {dur:.1f} s")
