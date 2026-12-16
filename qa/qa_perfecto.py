#!/usr/bin/env python3
"""
QA "cuadro perfecto" — mide, no opina.

Tres bloques, todos con números:

① CUADROS   nitidez (varianza del laplaciano), bloqueo de compresión 8×8, fotogramas
            duplicados, saltos de luma, negros/blancos recortados. Marca los peores
            cuadros y arma una tira visual para revisarlos a ojo.
② BOCA      aquí está lo que faltaba: medir QUÉ dice la boca. Con FaceLandmarker
            (malla facial de 478 puntos) se extrae por fotograma la apertura de boca
            MAR = |labio sup-inf| / ancho de boca, la apertura de mandíbula y las
            formas de blendshape (funnel/pucker/close/stretch). Con eso:
              · clases de visema por fotograma (silencio, bilabial, vocal abierta,
                media, estrecha, fricativa) — es decir vocales y consonantes,
              · núcleos silábicos detectados en el audio (picos de envolvente) y
                comprobación de que cada sílaba tenga una apertura de boca a tiempo,
              · desfase audio↔boca por correlación cruzada ±10 fotogramas.
            Donde el detector de caras no llega (el barman maquillado) se avisa y se
            usa una medida de píxeles (energía de movimiento en la caja de boca), que
            NO cuenta como veredicto de fonemas.
③ IMAGEN    negro/blanco recortado, saturación, contraste p5-p95, banding.

Uso:  python3 qa/qa_perfecto.py [video.mp4]
Salidas: salidas/QA_PERFECTO.md, .json, QA_peores_cuadros.jpg, QA_boca_<plano>.png
"""
from __future__ import annotations

import json
import os
import sys
import wave

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO = sys.argv[1] if len(sys.argv) > 1 else f"{RAIZ}/salidas/ULTIMA_RONDA_v5_16x9.mp4"
SAL = f"{RAIZ}/salidas"
FPS = 24.0

# (t_ini, t_fin, caja_boca(x,y,w,h), nombre_plano, wav_de_la_réplica, recorte_cara)
DIALOGOS = [
    (8.90, 11.40, (654 - 37, 270 - 29, 74, 58), "mara_medio", "/tmp/kassets/l0.wav", (540, 140, 780, 420)),
    (20.80, 25.40, (775 - 75, 458 - 48, 150, 95), "barman", "/tmp/kassets/l1.wav", (600, 80, 1080, 640)),
    (44.80, 47.30, (690 - 75, 462 - 50, 150, 100), "mara_final", "/tmp/kassets/l2.wav", (400, 40, 1000, 700)),
]

# umbrales de las clases de visema sobre MAR relativo (0 = cerrado, 1 = máxima apertura)
U_SIL, U_ESTRECHA, U_MEDIA = 0.12, 0.32, 0.62


# ─────────────────────────────────────────────────────────── ① cuadros
def medir_cuadros(ruta: str) -> dict:
    cap = cv2.VideoCapture(ruta)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    alto = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    nit, luma, difs, bloques, negros, blancos, sat = [], [], [], [], [], [], []
    prev_gris = None
    for k in range(n):
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        gs = cv2.resize(g, (ancho // 2, alto // 2), interpolation=cv2.INTER_AREA)
        nit.append(float(cv2.Laplacian(gs, cv2.CV_64F).var()))
        luma.append(float(g.mean()))
        if prev_gris is not None:
            difs.append(float(np.abs(gs.astype(np.int16) - prev_gris.astype(np.int16)).mean()))
        prev_gris = gs
        # bloqueo 8×8: energía en las fronteras de macrobloque / energía interior
        gg = g.astype(np.float32)
        filas = np.abs(np.diff(gg, axis=0))
        borde_f = filas[7::8].mean() if filas[7::8].size else 0.0
        resto_f = np.delete(filas, np.s_[7::8], axis=0).mean()
        bloques.append(float(borde_f / max(resto_f, 1e-6)))
        negros.append(float((g < 8).mean()))
        blancos.append(float((g > 247).mean()))
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        sat.append(float(hsv[..., 1].mean()))
    cap.release()
    difs = np.array(difs)
    nit = np.array(nit)
    peores = np.argsort(nit)[:12].tolist()
    # --- tira de los peores cuadros ---
    cap = cv2.VideoCapture(ruta)
    tiras = []
    for k in peores[:8]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, f = cap.read()
        if not ok:
            continue
        m = cv2.resize(f, (320, 180))
        cv2.putText(m, f"#{k} nit {nit[k]:.0f}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        tiras.append(m)
    cap.release()
    if tiras:
        while len(tiras) % 4:
            tiras.append(np.zeros_like(tiras[0]))
        cv2.imwrite(f"{SAL}/QA_peores_cuadros.jpg", np.vstack([np.hstack(tiras[i:i + 4]) for i in range(0, len(tiras), 4)]),
                    [cv2.IMWRITE_JPEG_QUALITY, 90])
    return dict(fotogramas=n, nitidez_mediana=float(np.median(nit)), nitidez_p5=float(np.percentile(nit, 5)),
                bloqueo=float(np.mean(bloques)), duplicados=int((difs < 0.05).sum()),
                movimiento_minimo=float(np.percentile(difs, 5)) if len(difs) else 0.0,
                saltos_luma=int((np.abs(np.diff(np.array(luma))) > 12).sum()),
                negros=float(np.mean(negros) * 100), blancos=float(np.mean(blancos) * 100),
                saturacion=float(np.mean(sat)), peores=peores,
                luma_arr=np.array(luma), nit_arr=nit)


# ─────────────────────────────────────────────────────────── audio
def _pcm(ruta: str) -> tuple[np.ndarray, int]:
    with wave.open(ruta, "rb") as f:
        sr, can = f.getframerate(), f.getnchannels()
        x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768.0
    if can > 1:
        x = x.reshape(-1, can).mean(1)
    return x, sr


def rasgos_audio(ruta: str, fps: float = FPS) -> dict:
    """Envolvente RMS y centroide por fotograma + núcleos silábicos + ataques de consonante."""
    x, sr = _pcm(ruta)
    salto = max(1, int(sr / fps))
    n = len(x) // salto
    rms, cent, flujo = [], [], []
    vent = np.hanning(512)
    prev_esp = None
    for k in range(n):
        t = x[k * salto:(k + 1) * salto]
        rms.append(float(np.sqrt(np.mean(t ** 2) + 1e-12)))
        m = t[:512] if len(t) >= 512 else np.pad(t, (0, 512 - len(t)))
        esp = np.abs(np.fft.rfft(m * vent))
        f = np.fft.rfftfreq(512, 1 / sr)
        cent.append(float((esp * f).sum() / max(esp.sum(), 1e-9)))
        if prev_esp is not None:
            flujo.append(float(np.maximum(esp - prev_esp, 0).sum() / max(esp.sum(), 1e-9)))
        prev_esp = esp
    flujo = [flujo[0]] + flujo if flujo else [0.0] * n
    rms = np.array(rms)
    # núcleos silábicos: picos de la envolvente suavizada, al menos 3 fotogramas aparte
    k = np.hanning(5); k /= k.sum()
    suave = np.convolve(rms, k, mode="same")
    umbral = 0.25 * suave.max()
    nucleos = []
    for i in range(1, len(suave) - 1):
        if suave[i] >= suave[i - 1] and suave[i] > suave[i + 1] and suave[i] > umbral:
            if not nucleos or i - nucleos[-1] >= 3:
                nucleos.append(i)
    return dict(rms=rms, centroide=np.array(cent), flujo=np.array(flujo), nucleos=nucleos,
                rms_max=float(rms.max()), cent_med=float(np.median(cent)))


# ─────────────────────────────────────────────────────────── ② boca / fonemas
def _landmarker():
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplc")
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    modelo = f"{RAIZ}/modelos/face_landmarker.task"
    if not os.path.exists(modelo):
        raise FileNotFoundError(f"falta {modelo} (face_landmarker de MediaPipe, 3,7 MB)")
    fl = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=modelo), num_faces=1,
        output_face_blendshapes=True, min_face_detection_confidence=0.2,
        min_face_presence_confidence=0.2, min_tracking_confidence=0.2))
    return mp, fl


def boca_por_cuadro(video: str, ini: float, fin: float, recorte, fl, mp) -> tuple[np.ndarray, np.ndarray, dict]:
    """Devuelve (MAR, ancho de boca en px, blendshapes por fotograma). NaN si no hay cara."""
    cap = cv2.VideoCapture(video)
    x0, y0, x1, y1 = recorte
    esc = float(np.clip(280.0 / max(1, min(x1 - x0, y1 - y0)), 1.0, 3.0))
    mars, anchos, bs = [], [], {}
    for k in range(int(ini * FPS), int(fin * FPS)):
        cap.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, f = cap.read()
        if not ok:
            break
        c = f[y0:y1, x0:x1]
        g = cv2.resize(c, None, fx=esc, fy=esc, interpolation=cv2.INTER_CUBIC)
        r = fl.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(g, cv2.COLOR_BGR2RGB)))
        if not r.face_landmarks:
            mars.append(np.nan); anchos.append(np.nan); continue
        L = r.face_landmarks[0]; H, W = g.shape[:2]
        P = lambda i: np.array([L[i].x * W, L[i].y * H]) / esc   # de vuelta a px del vídeo
        a = np.linalg.norm(P(13) - P(14)); b = np.linalg.norm(P(61) - P(291))
        mars.append(a / max(b, 1e-6)); anchos.append(b)
        for c2 in (r.face_blendshapes[0] if r.face_blendshapes else []):
            bs.setdefault(c2.category_name, []).append(c2.score)
    cap.release()
    return np.array(mars), np.array(anchos), bs


def visemas(mar: np.ndarray, anchos: np.ndarray, aud: dict, ini: float) -> dict:
    """Clasifica cada fotograma en una clase de visema y comprueba la sílaba a sílaba."""
    val = ~np.isnan(mar)
    cobertura = float(val.mean()) if len(mar) else 0.0
    if len(mar) < 8 or val.sum() < 3 or cobertura < 0.3:
        # el detector no ve la cara (o el plano se salió del vídeo): no se inventan fonemas
        return dict(cobertura=cobertura, medible=False)
    mi = np.interp(np.arange(len(mar)), np.where(val)[0], mar[val])
    p5, p95 = np.percentile(mi, 5), np.percentile(mi, 95)
    rel = (mi - p5) / max(p95 - p5, 1e-6)
    # el wav de la réplica empieza en el primer fotograma medido: base de tiempo 0
    k0, k1 = 0, len(mi)
    rms = aud["rms"][k0:k1]
    if not len(rms):
        return dict(cobertura=cobertura, medible=False)
    rms = np.pad(rms, (0, max(0, len(mi) - len(rms))), mode="edge")[:len(mi)]
    rmax = max(rms.max(), 1e-9)
    silencio = rms < 0.06 * rmax
    # --- desfase: correlación cruzada de la apertura con la envolvente ---
    mejor = (-2.0, 0, [])
    curva = []
    for lag in range(-10, 11):
        a = mi[max(0, lag):len(mi) + min(0, lag)]
        b = rms[max(0, -lag):len(rms) - max(0, lag)]
        m = min(len(a), len(b))
        if m < 12:
            continue
        c = float(np.corrcoef(a[:m], b[:m])[0, 1])
        curva.append((lag, round(c, 3)))
        if c > mejor[0]:
            mejor = (c, lag, curva)
    corr, lag = mejor[0], mejor[1]
    # --- clases por fotograma ---
    clases = []
    for i in range(len(mi)):
        if silencio[i] and rel[i] < U_SIL:
            clases.append("silencio")
        elif rel[i] < U_SIL:
            clases.append("bilabial/cerrada")
        elif rel[i] < U_ESTRECHA:
            clases.append("estrecha i/u")
        elif rel[i] < U_MEDIA:
            clases.append("media e/o")
        else:
            clases.append("abierta a")
    clases = np.array(clases)
    # --- sílaba a sílaba: ¿hubo apertura de boca a tiempo? ---
    nucleos = [n for n in aud["nucleos"] if 0 <= n < len(mi)]
    pares, fuera, retrasos = 0, [], []
    for n in nucleos:
        j = n
        v = slice(max(0, j - 2), min(len(rel), j + 3))
        pico = float(rel[v].max()) if len(rel[v]) else 0.0
        jmax = int(np.argmax(rel[v])) + v.start
        retraso = (jmax - j) / FPS * 1000
        if pico >= U_ESTRECHA:
            retrasos.append(retraso)
        if pico >= U_ESTRECHA and abs(retraso) <= 100:
            pares += 1
        else:
            fuera.append((round(n / FPS, 2), round(pico, 2), round(retraso)))
    pct_clases = {c: float((clases == c).mean() * 100) for c in
                  ("silencio", "bilabial/cerrada", "estrecha i/u", "media e/o", "abierta a")}
    # la correlación global se va a lóbulos falsos en réplicas cortas: se mide su dominio
    cs = sorted((c for _, c in curva), reverse=True)
    dominio = float(cs[0] - cs[1]) if len(cs) > 1 else 1.0
    return dict(cobertura=cobertura, medible=True, mar_med=float(np.median(mi)),
                mar_p90=float(np.percentile(mi, 90)), mar_max=float(mi.max()),
                ancho_px=float(np.nanmedian(anchos)), rel=rel, clases=pct_clases,
                corr=corr, lag_f=lag, lag_ms=lag / FPS * 1000, curva=curva, dominio=dominio,
                silabas_retraso_ms=float(np.median(retrasos)) if retrasos else None,
                silabas_retraso_disp=float(np.ptp(retrasos)) if len(retrasos) > 1 else 0.0,
                silabas=len(nucleos), silabas_ok=pares,
                silabas_pct=100.0 * pares / max(1, len(nucleos)), silabas_fuera=fuera[:12])


def boca_pixeles(video: str, ini: float, fin: float, caja, aud: dict, ini_audio: float) -> dict:
    """Medida aproximada cuando no hay malla facial: energía de movimiento en la caja de
    boca contra la envolvente del audio. Sirve para detectar 'boca muerta', no fonemas."""
    cap = cv2.VideoCapture(video)
    x, y, w, h = caja
    ener = []
    prev = None
    for k in range(int(ini * FPS), int(fin * FPS)):
        cap.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(f[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None:
            ener.append(float(np.abs(g - prev).mean()))
        prev = g
    cap.release()
    ener = np.array(ener)
    rms = aud["rms"][:len(ener)]
    m = min(len(ener), len(rms))
    m = min(len(ener), len(rms))
    corr, lag = 0.0, 0
    for L in range(-10, 11):
        a = ener[max(0, L):m + min(0, L)]; b = rms[max(0, -L):m - max(0, L)]
        nn = min(len(a), len(b))
        if nn < 12:
            continue
        c = float(np.corrcoef(a[:nn], b[:nn])[0, 1])
        if c > corr:
            corr, lag = c, L
    return dict(cobertura=1.0, medible=False, metodo="pixeles", energia=float(ener.mean()),
                corr=corr, lag_f=lag, lag_ms=lag / FPS * 1000)


# ─────────────────────────────────────────────────────────── ③ imagen
def ingenieria(ruta: str) -> dict:
    cap = cv2.VideoCapture(ruta)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    idx = np.linspace(0, n - 1, min(200, n)).astype(int)
    negros, blancos, sats, contraste, bandas = [], [], [], [], []
    for k in idx:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        negros.append(float((g < 4).mean() * 100)); blancos.append(float((g > 250).mean() * 100))
        sats.append(float(cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[..., 1].mean()))
        contraste.append(float(np.percentile(g, 95) - np.percentile(g, 5)))
        filas = g.mean(axis=1)
        bandas.append(float(np.abs(np.diff(np.fft.rfft(filas - filas.mean())))[3:40].max()))
    cap.release()
    return dict(negro_recortado=float(np.mean(negros)), blanco_recortado=float(np.mean(blancos)),
                saturacion=float(np.mean(sats)), contraste=float(np.mean(contraste)),
                banding=float(np.mean(bandas)))


# ─────────────────────────────────────────────────────────── informe
def grafica(nombre: str, rel: np.ndarray, aud: dict, ini: float, res: dict) -> str:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rms = aud["rms"][:len(rel)]
    rms = rms / max(rms.max(), 1e-9)
    t = np.arange(len(rel)) / FPS
    fig, ax = plt.subplots(figsize=(9, 2.6), dpi=110)
    ax.plot(t, rel, lw=1.4, color="#c1121f", label="apertura de boca (MAR normalizado)")
    ax.plot(t[:len(rms)], rms, lw=1.0, color="#003049", alpha=0.85, label="audio (RMS)")
    for n in aud["nucleos"]:
        if 0 <= n < len(rel):
            ax.axvline(n / FPS, color="#2a9d8f", lw=0.6, alpha=0.6)
    ax.set_title(f"{nombre} · corr {res.get('corr', 0):+.2f} · desfase {res.get('lag_ms', 0):+.0f} ms · "
                 f"sílabas con boca {res.get('silabas_pct', 0):.0f}%", fontsize=9)
    ax.set_xlabel("segundos dentro del plano", fontsize=8); ax.tick_params(labelsize=7)
    ax.legend(fontsize=7, loc="upper right"); ax.set_ylim(-0.05, 1.35)
    fig.tight_layout()
    p = f"{SAL}/QA_boca_{nombre}.png"
    fig.savefig(p); plt.close(fig)
    return p


def main() -> None:
    print(f"QA perfecto sobre {VIDEO}")
    q = medir_cuadros(VIDEO)
    print(f"  cuadros: {q['fotogramas']} · nitidez mediana {q['nitidez_mediana']:.1f} · "
          f"bloqueo {q['bloqueo']:.3f} · duplicados {q['duplicados']} · saltos {q['saltos_luma']}")
    ing = ingenieria(VIDEO)
    print(f"  imagen: negro recortado {ing['negro_recortado']:.1f}% · contraste {ing['contraste']:.0f}")

    mp, fl = _landmarker()
    labios = {}
    for ini, fin, caja, nombre, wav, recorte in DIALOGOS:
        if not os.path.exists(wav):
            print(f"  {nombre}: falta {wav} → se salta"); continue
        aud = rasgos_audio(wav)
        mar, anchos, bs = boca_por_cuadro(VIDEO, ini, fin, recorte, fl, mp)
        r = visemas(mar, anchos, aud, ini)
        if not r.get("medible"):
            r = boca_pixeles(VIDEO, ini, fin, caja, aud, 0.0)
            r["nota"] = (f"malla facial en {r['cobertura'] * 100:.0f}% de los cuadros → "
                         "no se puede afirmar qué fonema dice")
            print(f"  {nombre}: SIN MADRE — {r['nota']} (corr píxeles {r['corr']:+.2f})")
        else:
            r["png"] = grafica(nombre, r.pop("rel"), aud, ini, r)
            print(f"  {nombre}: MAR med {r['mar_med']:.3f} p90 {r['mar_p90']:.3f} · "
                  f"corr {r['corr']:+.2f}@{r['lag_ms']:+.0f} ms · "
                  f"sílabas con boca {r['silabas_ok']}/{r['silabas']} ({r['silabas_pct']:.0f}%)")
        labios[nombre] = r

    salida = dict(video=os.path.basename(VIDEO), cuadros={k: v for k, v in q.items()
                                                          if not k.endswith("_arr")},
                  imagen=ing, labios=labios)
    with open(f"{SAL}/QA_PERFECTO.json", "w") as f:
        json.dump(salida, f, indent=1, default=float)

    L = [f"# QA perfecto — {os.path.basename(VIDEO)}", ""]
    L += ["## ① Cuadro a cuadro", "", "| métrica | valor | umbral sano |", "|---|---|---|",
          f"| fotogramas | {q['fotogramas']} | — |",
          f"| nitidez mediana (var. laplaciano) | {q['nitidez_mediana']:.1f} | > 80 |",
          f"| nitidez p5 | {q['nitidez_p5']:.1f} | > 40 |",
          f"| bloqueo de compresión 8×8 | {q['bloqueo']:.3f} | < 1,10 |",
          f"| cuadros duplicados (diferencia < 0,05 niveles) | {q['duplicados']} | 0 |",
          f"| movimiento mínimo (p5 de la diferencia entre cuadros) | {q['movimiento_minimo']:.2f} niveles | > 0,3 |",
          f"| saltos de luma > 12 | {q['saltos_luma']} | 0 (fuera de transiciones) |",
          f"| píxeles negros < 8 | {q['negros']:.1f}% | estética, no defecto |",
          f"| píxeles quemados > 247 | {q['blancos']:.2f}% | < 0,5% |", ""]
    L += ["## ② Boca: qué fonema dice", "",
          "`MAR` = apertura de labios / ancho de boca. Placa quieta ≈ 0,03; vocal abierta ≈ 0,25-0,60.", "",
          "| plano | MAR med | MAR p90 | desfase por sílabas (mediana) | dispersión | corr global | sílabas con boca a tiempo | clases de visema |",
          "|---|---|---|---|---|---|---|---|"]
    for nombre, r in labios.items():
        if r.get("medible"):
            cl = " · ".join(f"{k} {v:.0f}%" for k, v in r["clases"].items() if v >= 3)
            dsf = (f"{r['silabas_retraso_ms']:+.0f} ms" if r.get("silabas_retraso_ms") is not None else "—")
            dsp = (f"±{r['silabas_retraso_disp'] / 2:.0f} ms" if r.get("silabas_retraso_disp") else "—")
            amb = "" if r.get("dominio", 1) >= 0.05 else " (ambiguo)"
            L.append(f"| {nombre} | {r['mar_med']:.3f} | {r['mar_p90']:.3f} | {dsf} | {dsp} | "
                     f"{r['corr']:+.2f}{amb} | {r['silabas_ok']}/{r['silabas']} ({r['silabas_pct']:.0f}%) | {cl} |")
        else:
            L.append(f"| {nombre} | sin malla facial | — | — | — | {r['corr']:+.2f} (píxeles) | — | — |")
    L += ["", "### Sílabas que no tuvieron boca (0,00 s = su sílaba; pico = apertura hallada)", ""]
    for nombre, r in labios.items():
        if not r.get("medible"):
            continue
        if not r["silabas_fuera"]:
            L.append(f"- **{nombre}**: todas las sílabas con apertura a tiempo.")
        else:
            det = ", ".join(f"{t}s (pico {p}, {d:+.0f} ms)" for t, p, d in r["silabas_fuera"])
            L.append(f"- **{nombre}**: {len(r['silabas_fuera'])} fallos → {det}")
    L += ["", "## ③ Ingeniería de imagen", "",
          f"- negro recortado (<4): **{ing['negro_recortado']:.1f}%**",
          f"- blanco recortado (>250): **{ing['blanco_recortado']:.2f}%**",
          f"- saturación media: **{ing['saturacion']:.0f}**",
          f"- contraste p5-p95: **{ing['contraste']:.0f}**",
          f"- índice de banding: **{ing['banding']:.1f}**", "",
          f"Peores cuadros marcados en `salidas/QA_peores_cuadros.jpg`: {q['peores'][:6]}"]
    with open(f"{SAL}/QA_PERFECTO.md", "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"  → {SAL}/QA_PERFECTO.md")


if __name__ == "__main__":
    main()
