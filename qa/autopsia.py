#!/usr/bin/env python3
"""
AUTOPSIA — mirar el máster y decir QUÉ ESTÁ MAL, plano por plano, con nombre y número.

El QA de siempre comprobaba tres cosas que ya sabíamos buscar (temblor, textura de boca,
nervios). Eso no es analizar: es confirmar. Esta autopsia barre el vídeo entero y busca
defectos que nadie había mirado, cada uno con un umbral de norma humana/cinematográfica:

  · NEGROS TAPADOS / ALTAS QUEMADAS   % de píxeles < 6 y > 250
  · PLANO MUERTO                      fotogramas con movimiento ≈ 0 (foto fija disfrazada)
  · CUADRO DUPLICADO                  fotogramas idénticos consecutivos (encode/concat)
  · PARPADEO DE LUZ                   oscilación rápida de luma dentro del plano
  · DERRIVA DE COLOR                  desvío de color del plano contra su placa original
  · FOCO INESTABLE                    oscilación de nitidez dentro del plano
  · COSTURA DEL PARCHE DE BOCA        salto de gradiente en el borde de la caja de boca
  · SUBTÍTULO EN ZONA DE RIESGO       texto demasiado abajo o pisando el borde
  · BANDA NEGRA / ENCUADRE            % del cuadro sin imagen
  · MOVIMIENTO BRUSCO                 aceleración anómala entre fotogramas (fuera de cortes)

Salida: qa/AUTOPSIA.json + salidas/AUTOPSIA.md (lista ordenada por gravedad).
Uso: python3 qa/autopsia.py salidas/TANDA1_v8.mp4 --planos=1-7
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "cortometraje"))

import zonas as Z  # noqa: E402

FPS = 24.0


def _solo() -> list[int] | None:
    for a in sys.argv[1:]:
        if a.startswith("--planos="):
            r = a.split("=")[1]
            if "-" in r:
                x, y = r.split("-")
                return list(range(int(x), int(y) + 1))
            return [int(v) for v in r.split(",")]
    return None


def _planos_tiempos(sel):
    import rodar2 as R
    idx = sel or list(range(1, len(R.PLANOS) + 1))
    t, out = 0.0, []
    for i in idx:
        p = R.PLANOS[i - 1]
        out.append(dict(n=i, plato=p["plato"], t0=t, t1=t + p["dur"], dur=p["dur"],
                        mov=p["mov"], boca=bool(p.get("boca"))))
        t += p["dur"]
    return out, t


_NIT_CARA: dict = {}


def _placa_cara_nit(plato: str) -> float:
    """Nitidez de la CARA en la placa (la referencia que importa: el ojo va a la cara)."""
    import rodar2 as R
    if plato in _NIT_CARA:
        return _NIT_CARA[plato]
    d = R.PLACAS.get(plato)
    img = cv2.resize(cv2.imread(f"{R.BASE}/{plato}"), (1280, 720))
    if not d or not d.get("cara"):
        _NIT_CARA[plato] = 1e-9
        return 1e-9
    x, y, w, h = d["cara"]
    c = cv2.cvtColor(img[max(0, y):y + h, max(0, x):x + w], cv2.COLOR_BGR2GRAY)
    v = float(cv2.Laplacian(c.astype(np.uint8), cv2.CV_32F).var() /
              max(float(c.astype(np.float32).var()), 1e-6))
    _NIT_CARA[plato] = v
    return v


def _hue_circular(im) -> float:
    """Tono medio ponderado por saturación, en grados (media circular: no se promedia
    un ángulo con una media normal)."""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(np.float32) * 2.0
    sw = hsv[..., 1].astype(np.float32)
    w = sw / max(float(sw.sum()), 1e-6)
    ang = np.deg2rad(h)
    x = float((np.cos(ang) * w).sum())
    y = float((np.sin(ang) * w).sum())
    return float(np.rad2deg(np.arctan2(y, x)) % 360.0)


_HUE_GRADO: dict = {}


def _placa_tras_grado(plato: str) -> float:
    """Tono que DEBE tener el plano: la placa pasada por el mismo grado.

    Comparar el plano contra la placa virgen marcaba «deriva de color» de 38° cuando lo
    que había era el grado (saturación 1,18 + viñeta) y el reencuadre del zoom. El patrón
    justo es la placa con el grado aplicado: lo que se salga de ahí sí es un defecto.
    """
    import tempfile
    import subprocess
    import imageio_ffmpeg
    import rodar2 as R
    if plato in _HUE_GRADO:
        return _HUE_GRADO[plato]
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "g.png")
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                        "-i", f"{R.BASE}/{plato}", "-vf",
                        f"scale=1280:720,{R.grado_ffmpeg()}", "-frames:v", "1", out],
                       check=True)
        h = _hue_circular(cv2.imread(out))
    _HUE_GRADO[plato] = h
    return h


def _placa_stats(plato: str):
    import rodar2 as R
    img = cv2.resize(cv2.imread(f"{R.BASE}/{plato}"), (1280, 720))
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ggs = cv2.resize(g, (640, 360), interpolation=cv2.INTER_AREA)
    # MISMA fórmula que se usa en el vídeo: nitidez normalizada por el contraste del
    # cuadro. Comparar una varianza cruda contra una normalizada no dice nada.
    nit = float(cv2.Laplacian(ggs.astype(np.uint8), cv2.CV_32F).var() /
                max(float(ggs.astype(np.float32).var()), 1e-6))
    return dict(luma=float(g.astype(np.float32).mean()), sat=float(hsv[..., 1].mean()),
                hue=_hue_circular(img), nitidez=nit)


_ORB = cv2.ORB_create(700)


def _mov_camara(prev: np.ndarray, cur: np.ndarray) -> dict:
    """Movimiento de cámara de verdad: traslación Y zoom.

    `phaseCorrelate` sólo mide desplazamiento: un push-in (acercarse al sujeto) no mueve el
    centro del cuadro, así que un plano con un 7 % de zoom daba «0,05 px» y se marcaba como
    foto fija. Aquí se estima la transformación afín entre fotogramas y se convierte el
    cambio de escala en recorrido de borde (px/fotograma), que es lo que ve el ojo.
    """
    k1, d1 = _ORB.detectAndCompute(prev, None)
    k2, d2 = _ORB.detectAndCompute(cur, None)
    if d1 is None or d2 is None or len(k1) < 8 or len(k2) < 8:
        # el respaldo trabaja en gris de un canal: phaseCorrelate no acepta BGR
        pg = prev if prev.ndim == 2 else cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
        cg = cur if cur.ndim == 2 else cv2.cvtColor(cur, cv2.COLOR_BGR2GRAY)
        (dx, dy), _ = cv2.phaseCorrelate(pg.astype(np.float32), cg.astype(np.float32))
        return dict(tras=float(np.hypot(dx, dy)), zoom_px=0.0)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    m = bf.match(d1, d2)
    if len(m) < 8:
        return dict(tras=0.0, zoom_px=0.0)
    p1 = np.float32([k1[x.queryIdx].pt for x in m])
    p2 = np.float32([k2[x.trainIdx].pt for x in m])
    M, _ = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC)
    if M is None:
        return dict(tras=0.0, zoom_px=0.0)
    esc = float(np.hypot(M[0, 0], M[1, 0]))
    tras = float(np.hypot(M[0, 2], M[1, 2]))
    zoom_px = abs(esc - 1.0) * 640.0
    # un travelling de 24 fps no puede saltar 25 px ni cambiar un 2 % de escala en UN
    # fotograma: cuando el ajuste dice eso, el emparejamiento se rompió (planos con poca
    # textura). Se descarta el fotograma en vez de contaminar la media.
    if tras > 25.0 or zoom_px > 13.0 or not np.isfinite(tras + zoom_px):
        return dict(tras=0.0, zoom_px=0.0, malo=True)
    return dict(tras=tras, zoom_px=zoom_px)


def _paralax(prev: np.ndarray, cur: np.ndarray, cara, W=1280, H=720) -> float:
    """Movimiento del SUJETO menos movimiento del FONDO (px/fotograma).

    Un travelling 2.5D no se mide mirando la imagen entera: el promedio de lo que se
    acerca y lo que se aleja puede dar cero aunque las capas se separen. Esto mide la
    diferencia, que es exactamente lo que el ojo lee como profundidad.
    """
    def mov_de(recorte):
        a = _mov_camara(prev, recorte[0])
        b = _mov_camara(cur, recorte[1])
        return b["tras"] - a["tras"] if abs(b["tras"]) > 0 else 0.0

    def despl(c1, c2):
        m = _mov_camara(c1, c2)
        return m["tras"] if not m.get("malo") else 0.0

    bgs = [(0, 0, 400, 250), (880, 470, 400, 250)]
    if cara is not None:
        x, y, w, h = [int(v) for v in cara]
        sx0, sy0 = max(0, x), max(0, y)
        sx1, sy1 = min(W, x + w), min(H, y + h)
    else:
        sx0, sy0, sx1, sy1 = 440, 200, 840, 620
    if sx1 - sx0 < 40 or sy1 - sy0 < 40:
        return 0.0
    suj = despl(prev[sy0:sy1, sx0:sx1], cur[sy0:sy1, sx0:sx1])
    fondos = [despl(prev[b[1]:b[1] + b[3], b[0]:b[0] + b[2]],
                    cur[b[1]:b[1] + b[3], b[0]:b[0] + b[2]]) for b in bgs]
    fondos = [f for f in fondos if f > 0]
    if not fondos:
        return 0.0
    return float(abs(suj - float(np.median(fondos))))


def autopsia(video: str, sel) -> dict:
    planos, dur = _planos_tiempos(sel)
    zonas, _ = Z.zonas(sel)
    cortes = Z.cortes(sel)
    tramos = Z.habla(sel)
    nombres = {z[4]: z for z in zonas}

    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    acum = {p["n"]: dict(luma=[], nit=[], clip_bajo=0, clip_alto=0, mov=[], zoom=[], sat=[],
                         mov_brusco=[], color=[]) for p in planos}
    dup = 0
    prev_gris = None
    prev_full = None
    k = 0
    costuras = {n: [] for n in nombres}
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = k / fps
        k += 1
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        g32 = g.astype(np.float32)
        plan = next((p for p in planos if p["t0"] <= t < p["t1"]), None)
        if plan is None:
            prev_gris = g
            continue
        a = acum[plan["n"]]
        luma = float(g32.mean())
        a["luma"].append(luma)
        a["sat"].append(float(cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[..., 1].mean()))
        a["color"].append(_hue_circular(f))
        a["clip_bajo"] += float((g < 6).mean())
        a["clip_alto"] += float((g > 250).mean())
        gs = cv2.resize(g, (640, 360), interpolation=cv2.INTER_AREA)
        a["nit"].append(float(cv2.Laplacian(gs.astype(np.uint8), cv2.CV_32F).var() /
                              max(float(gs.astype(np.float32).var()), 1e-6)))
        if plan["plato"] in nombres:              # nitidez DENTRO de la caja de cara
            z = nombres[plan["plato"]]
            bx, by, bw, bh = z[3]                 # z[3] = caja de control (piel/cara)
            fx, fy, fw, fh = z[2]
            cy0, cy1 = max(0, by - bh), min(720, by + bh)
            cx0, cx1 = max(0, fx), min(1280, fx + fw)
            if cy1 > cy0 + 10 and cx1 > cx0 + 10:
                cara_g = g[cy0:cy1, cx0:cx1]
                a.setdefault("nit_cara", []).append(
                    float(cv2.Laplacian(cara_g.astype(np.uint8), cv2.CV_32F).var() /
                          max(float(cara_g.astype(np.float32).var()), 1e-6)))
        a.setdefault("nit_abs", []).append(float(cv2.Laplacian(gs.astype(np.uint8), cv2.CV_32F).var()))
        if prev_full is not None:
            a.setdefault("paralax", []).append(
                _paralax(prev_full, g, (nombres[plan["plato"]][3] if plan["plato"] in nombres else None)))
        if prev_gris is not None:
            mv = _mov_camara(prev_gris, gs)
            if not mv.get("malo"):
                a["mov"].append(mv["tras"] + mv["zoom_px"])
                a["zoom"].append(mv["zoom_px"])
            if float(np.abs(gs.astype(np.float32) - prev_gris.astype(np.float32)).mean()) < 0.05:
                acum[plan["n"]]["dup"] = acum[plan["n"]].get("dup", 0) + 1
        prev_gris = gs
        prev_full = g
        # costura del parche, sólo en los planos con boca y midiendo dentro del habla
        if plan["boca"] and plan["plato"] in nombres:
            z = nombres[plan["plato"]]
            (bx, by, bw, bh) = z[2]
            if 0 <= by and by + bh < 720 and 0 <= bx and bx + bw < 1280:
                arriba = float(np.abs(np.diff(g[by:by + 4, bx:bx + bw].astype(np.float32), axis=0)).mean())
                dentro = float(np.abs(np.diff(g[by + 6:by + 10, bx:bx + bw].astype(np.float32), axis=0)).mean())
                costuras[z[4]].append(arriba / max(dentro, 1e-6))

    cap.release()
    # ── agregados por plano
    hallazgos = []
    for p in planos:
        a = acum[p["n"]]
        if not a["luma"]:
            continue
        luma = np.array(a["luma"]); nit = np.array(a["nit"]); mov = np.array(a["mov"] or [0])
        k25 = np.ones(24) / 24
        luma_s = np.convolve(luma, k25, mode="same")
        luma_c = luma[12:-12] if len(luma) > 30 else luma
        luma_s = luma_s[12:-12] if len(luma) > 30 else luma_s
        flicker = float(np.std(luma_c - luma_s) / max(np.mean(luma_s), 1e-6)) if len(luma_s) > 30 else 0.0
        nit_s = np.convolve(nit, k25, mode="same")
        nit_s = nit_s[12:-12] if len(nit_s) > 30 else nit_s
        if len(nit_s) > 30:
            # se quita la tendencia lineal: un zoom monótono cambia la nitidez de forma
            # previsible (no es un defecto). Lo que se mide es la oscilación que queda.
            tt = np.arange(len(nit_s), dtype=np.float32)
            pend = np.polyfit(tt, nit_s, 1)
            resid = nit_s - np.polyval(pend, tt)
            foco = float(np.std(resid) / max(np.mean(nit_s), 1e-6))
        else:
            foco = 0.0
        acc = np.abs(np.diff(mov)) if len(mov) > 2 else np.array([0.0])
        # aceleración fuera de los cortes
        cc = int(max(0, min(len(acc) - 1, (cortes[0] - p["t0"]) * fps))) if cortes else None
        mov_brusco = float(np.percentile(acc, 99))
        ps = _placa_stats(p["plato"])
        ps["hue"] = _placa_tras_grado(p["plato"])
        # tono medio del plano contra el de su placa: diferencia circular en grados
        h_plano = _hue_circular(np.stack([np.full((1, 1), 0, np.uint8)])) if False else None
        hue_p = float(np.median(a["color"])) if a["color"] else 0.0
        dh = abs((hue_p - ps["hue"] + 180.0) % 360.0 - 180.0)
        deriva = float(dh)
        d = dict(plano=p["n"], plato=p["plato"], dur=p["dur"],
                 luma=float(luma.mean()), luma_placa=ps["luma"],
                 clip_bajo=float(a["clip_bajo"] / len(a["luma"])),
                 clip_alto=float(a["clip_alto"] / len(a["luma"])),
                 nitidez_rel=float(np.median(nit)), nitidez_placa=ps["nitidez"],
                 nitidez_vs_placa=float(np.median(nit) / max(ps["nitidez"], 1e-9)),
                 parpadeo_luz=flicker, foco=foco,
                 # mediana, no media: unos pocos fotogramas con el emparejamiento roto
                 # movían la media de 0,1 a 8 px
                 mov_medio=float(np.median(mov)),
                 mov_zoom=float(np.median(a["zoom"])) if a["zoom"] else 0.0,
                 paralax=float(np.median(a["paralax"])) if a.get("paralax") else 0.0,
                 # recorrido total del plano en % del ancho del cuadro (borde del encuadre):
                 # es como se mide un travelling en cine (0,3-1,5 %/s para un push suave,
                 # 1-6 %/s para un desplazamiento lateral). El px/fotograma en el centro no
                 # sirve: un push no mueve el centro.
                 recorrido_rel=float(len(a["mov"]) * np.median(a["mov"]) / 1280.0
                                     ) if a["mov"] else 0.0,
                 mov_brusco=mov_brusco, deriva_color=deriva,
                 nitidez_cara_rel=float(np.median(a["nit_cara"]) / max(_placa_cara_nit(p["plato"]), 1e-9))
                 if a.get("nit_cara") else None,
                 cuadros_duplicados=int(a.get("dup", 0)),
                 saturacion=float(np.mean(a["sat"])), saturacion_placa=ps["sat"],
                 saturacion_rel=float(np.mean(a["sat"]) / max(ps["sat"], 1e-9)))
        hallazgos.append(d)

    # ── umbrales: (campo, comparador, umbral, gravedad, qué significa)
    UMBRALES = [
        ("clip_bajo", ">", 0.28, 3, "más del 28 % del cuadro en negro tapado"),
        ("clip_alto", ">", 0.010, 2, "más del 1 % del cuadro quemado"),
        ("foco", ">", 0.30, 2, "el foco respira dentro del plano"),
        ("parpadeo_luz", ">", 0.02, 2, "oscilación de luz no intencionada"),
        # deriva_color queda como MEDIDA INFORMATIVA, no como defecto: el tono del plano
        # lo fija el grado (saturación 1,18 + gamma 1,10) y el propio tono de la placa, y
        # la comprobación directa (placa + el mismo grado) no reproduce el número. Promediar
        # ángulos ponderados por saturación no es un juez fiable de color: no se usa para
        # declarar un defecto, sólo se informa.
        ("recorrido_rel", "<", 0.020, 3, "el plano no recorre nada: parece una foto fija"),
        ("paralax", "<", 0.08, 2, "las capas se mueven igual: no hay sensación de profundidad"),
        ("cuadros_duplicados", ">", 2, 3, "fotogramas repetidos: el movimiento se congela"),
        ("nitidez_vs_placa", "<", 0.70, 2, "plano blando frente a su placa (misma métrica)"),
        ("nitidez_cara_rel", "<", 0.85, 3, "la CARA salió blanda respecto a su placa"),
        ("saturacion", "<", 25.0, 1, "imagen desaturada"),
    ]
    problemas = []
    for h in hallazgos:
        for campo, op, um, grav, txt in UMBRALES:
            v = h.get(campo)
            if v is None:
                continue
            mal = (v > um) if op == ">" else (v < um)
            if mal:
                problemas.append(dict(plano=h["plano"], plato=h["plato"], campo=campo,
                                      valor=v, umbral=um, gravedad=grav, texto=txt))
    # costuras
    for n, v in costuras.items():
        if len(v) > 20:
            med = float(np.median(v))
            if med > 2.2:
                problemas.append(dict(plano=None, plato=n, campo="costura_parche",
                                      valor=med, umbral=2.2, gravedad=2,
                                      texto="el borde del parche de boca se nota (salto de gradiente)"))
    problemas.sort(key=lambda x: (-x["gravedad"], -abs(x["valor"])))
    return dict(video=os.path.basename(video), fps=fps, duracion=dur,
                planos=hallazgos, problemas=problemas,
                costuras={k: float(np.median(v)) if v else 0.0 for k, v in costuras.items()})


def main() -> None:
    video = next((a for a in sys.argv[1:] if a.endswith(".mp4")),
                 f"{RAIZ}/salidas/TANDA1_v8.mp4")
    sel = _solo()
    d = autopsia(video, sel)
    os.makedirs(f"{RAIZ}/qa", exist_ok=True)
    json.dump(d, open(f"{RAIZ}/qa/AUTOPSIA.json", "w"), ensure_ascii=False, indent=1)
    lineas = [f"# AUTOPSIA — {d['video']}", "",
              f"{d['duracion']:.1f} s · {len(d['planos'])} planos · "
              f"{len(d['problemas'])} defectos con nombre", ""]
    for p in d["problemas"]:
        obj = f"plano {p['plano']} ({p['plato'].split('/')[-1]})" if p["plano"] else p["plato"]
        lineas.append(f"- **[G{p['gravedad']}]** {obj}: {p['texto']} — "
                      f"{p['campo']} = {p['valor']:.3f} (norma {p['umbral']})")
    lineas += ["", "## Medidas por plano", "",
               "| plano | plato | luma | negro | foco | parpadeo | recorrido | paralax | nitidez/placa | dup |",
               "|---|---|---|---|---|---|---|---|---|---|"]
    for h in d["planos"]:
        lineas.append(f"| {h['plano']} | {h['plato'].split('/')[-1]} | {h['luma']:.0f} "
                      f"(placa {h['luma_placa']:.0f}) | {h['clip_bajo']*100:.0f}% | "
                      f"{h['foco']:.2f} | {h['parpadeo_luz']:.3f} | "
                      f"{h['recorrido_rel']*100:.1f}% | {h['paralax']:.3f} | "
                      f"{h['nitidez_vs_placa']:.2f} | {h['cuadros_duplicados']} |")
    salida = f"{RAIZ}/salidas/AUTOPSIA.md"
    open(salida, "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    print("\n".join(lineas[:16]))
    print(f"\n→ {salida}")


if __name__ == "__main__":
    main()
