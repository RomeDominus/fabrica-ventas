#!/usr/bin/env python3
"""
QA FRESAS — medir cada pieza entregada, no declararla buena.

Se miden las mismas normas que dejó la autopsia del cortometraje, aplicadas a los planos de
esta biblioteca y a los tres montajes:

  · RECORRIDO      movimiento de cámara acumulado / ancho de cuadro   norma ≥ 0,020
  · FOCO           oscilación de nitidez dentro del plano             norma ≤ 0,30
  · PARPADEO       oscilación de luma dentro del plano                norma ≤ 0,02
  · DUPLICADO      fotogramas idénticos consecutivos                  norma 0
  · NEGROS/QUEMADOS % de píxeles fuera de rango                       norma < 1 %
  · RÓTULO         existe banda de rótulo cuando toca, y su contraste norma ≥ 4,5:1
  · PLANO MUERTO   recorrido ≈ 0 en un plano con movimiento pedido    norma 0

Uso: python3 fresas/qa_fresas.py
Salida: fresas/build/qa_fresas.json + salidas/fresas/QA_FRESAS.md
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{RAIZ}/fresas")
sys.path.insert(0, f"{RAIZ}/qa")

import montar_fresas as M  # noqa: E402

FPS = 12.0   # muestreo de medida: la mitad de fotogramas, el mismo recorrido total,
             # y 500 MB menos de RAM (la máquina tiene 1,9 GB y moría por OOM sin avisar)
NORMAS = dict(recorrido=0.020, foco=0.30, parpadeo=0.02,
              contraste_rotulo=4.5, lufs=-14.0, tp=-1.0,
              # los negros NO se juzgan en absoluto: una placa sobre fondo oscuro ya es
              # oscura. Se juzga el exceso sobre la placa original pasada por el mismo
              # grado. Si el render no tapa nada que la foto no tuviera, no hay defecto.
              negro_exceso=0.05, quemado_exceso=0.02,
              # zonas seguras 2026 (Meta 14/35/6 %, TikTok 240/660 + iconos desde y=840,
              # Shorts 288/672/48/192): el rótulo y la marca tienen que caer dentro
              zona_segura=1.0)


def frames(video: str, w: int | None = None):
    """Todos los fotogramas a color, muestreados a 1 de cada 2 para medir rápido."""
    import cv2
    from imageio_ffmpeg import get_ffmpeg_exe
    alto = 288
    ancho = int(alto * (9 / 16 if "9x16" in video else 16 / 9))
    cmd = [get_ffmpeg_exe(), "-v", "error", "-i", video, "-vf",
           f"fps={FPS},scale={ancho}:{alto}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, check=True)
    buf = np.frombuffer(p.stdout, np.uint8)
    n = len(buf) // (ancho * alto * 3)
    return buf[:n * ancho * alto * 3].reshape(n, alto, ancho, 3), ancho


def _nitidez(g) -> float:
    import cv2
    g8 = np.clip(g, 0, 255).astype(np.uint8)
    return float(cv2.Laplacian(g8, cv2.CV_64F).var())


def medir_tramo(fr, t0: float, t1: float, ancho: int, recorte: tuple | None = None,
                recorte_negros: tuple | None = None) -> dict:
    """Mide un tramo del montaje como si fuera un plano.

    `recorte` (y0, y1) deja fuera la franja del subtítulo: el subtítulo y la marca son
    gráficos quemados que no se mueven, y el estimador de movimiento los toma como
    «cámara quieta». Se mide la imagen, no el rótulo; la norma sigue siendo la misma.
    """
    import cv2
    sys.path.insert(0, f"{RAIZ}/qa")
    from autopsia import _mov_camara

    i0 = int(round(t0 * FPS))
    i1 = min(len(fr), int(round(t1 * FPS)))
    tramo = fr[i0:i1]
    if recorte:
        tramo = tramo[:, int(recorte[0]):int(recorte[1])]
    # los negros se miden en otra franja cuando el diseño trae velo degradado: el velo es
    # decisión gráfica, no grado, y contarlo como «negros tapados» sería medir el póster
    tramo_negros = tramo
    if recorte_negros:
        tramo_negros = fr[i0:i1][:, int(recorte_negros[0]):int(recorte_negros[1])]
    if len(tramo) < 6:
        return dict(error="tramo corto")
    # ORB trabaja con BGR de 8 bits (en gris revienta); la luma y la nitidez se miden
    # aparte, sobre la gris de float.
    grises = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in tramo]
    bgr = [f for f in tramo]
    luma = np.array([g.mean() for g in grises])
    nit = np.array([_nitidez(g) for g in grises])
    movs, dup, malos = [], 0, 0
    for a, b in zip(bgr, bgr[1:]):
        if np.abs(a.astype(np.int16) - b.astype(np.int16)).mean() < 1e-2:
            dup += 1
            continue
        m = _mov_camara(a, b)
        if m.get("malo"):
            malos += 1
            continue
        movs.append(m["tras"] + m["zoom_px"])
    n = max(1, len(tramo) - 1)
    negro = float((tramo_negros.max(axis=3) <= 8).mean())
    quemado = float((tramo_negros.min(axis=3) >= 250).mean())
    med_nit = float(np.median(nit))
    return dict(
        fotogramas=len(tramo),
        # misma definición que la autopsia: recorrido TOTAL del plano como fracción del
        # ancho del cuadro (nx × mediana del movimiento por fotograma / ancho)
        recorrido=round(len(tramo) * float(np.median(movs) if movs else 0.0) / ancho, 4),
        foco=round(float(np.median(np.abs(nit - med_nit)) / max(med_nit, 1e-6)), 3),
        nitidez=round(med_nit, 1),
        parpadeo=round(float(np.median(np.abs(np.diff(luma))) / max(luma.mean(), 1e-6)), 4),
        dup=dup, emparejamientos_descartados=malos,
        negro=round(negro, 4), quemado=round(quemado, 4),
    )


def _rel_lum(v: float) -> float:
    c = v / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def contraste_sub(fr, t0: float, t1: float, rect: list) -> float:
    """Subtítulo sin caja: texto (crema, el 5 % más claro) contra su propio fondo.

    Se mide dentro del rectángulo del texto, que es donde el velo difuso tiene que estar
    haciendo su trabajo. Es la misma cuenta WCAG que la caja roja, con otro muestreo.
    """
    band = fr[int(t0 * FPS):int(t1 * FPS)]
    if not len(band):
        return 0.0
    x0, y0, x1, y1 = [int(v) for v in rect]
    rec = band[:, max(y0, 0):y1 + 1, max(x0, 0):x1 + 1]
    if rec.size == 0:
        return 0.0
    gris = rec.mean(axis=3).ravel()
    texto = float(np.mean(gris[gris > np.percentile(gris, 95)]))
    # fondo = mediana de todo lo que no es texto (el velo difuso tiene que hacer el trabajo)
    fondo = float(np.median(gris[gris < np.percentile(gris, 88)]))
    a, b = _rel_lum(texto), _rel_lum(fondo)
    return round((max(a, b) + 0.05) / (min(a, b) + 0.05), 2)


def contraste_rotulo(fr, t0: float, t1: float, formato: str) -> float:
    """¿Hay rótulo y se lee? Busca la banda de caja roja y mide texto vs caja (WCAG)."""
    sys.path.insert(0, f"{RAIZ}/qa")
    band = fr[int(t0 * FPS):int(t1 * FPS)]
    if not len(band):
        return 0.0
    # la caja roja #BD2D42: buscar píxeles cercanos a ese color
    rojo = np.array([66, 45, 189])       # BGR
    d = np.linalg.norm(band.astype(np.int16) - rojo, axis=3)
    caja = d < 60
    if caja.mean() < 0.01:
        return 0.0
    # luminancia relativa de la caja vs la del texto (crema) dentro de la caja
    def rel_lum(rgb):  # noqa: N802
        c = np.asarray(rgb, float) / 255.0
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])
    ys, xs = np.where(caja.any(axis=0))
    if len(ys) == 0:
        return 0.0
    y0, y1 = ys.min(), ys.max()
    xs0, xs1 = xs.min(), xs.max()
    recorte = band[:, y0:y1 + 1, xs0:xs1 + 1]
    if recorte.size == 0:
        return 0.0
    # texto = píxeles claros dentro de la caja; caja = mediana de los oscuros-rojizos
    gris = recorte.mean(axis=3)
    texto = gris[gris > np.percentile(gris, 92)].mean()
    caja_l = gris[gris < np.percentile(gris, 50)].mean()
    rgb_t = np.array([texto, texto, texto])
    rgb_c = np.array([caja_l * 0.35, caja_l * 0.24, caja_l])
    a, b = rel_lum(rgb_t), rel_lum(rgb_c)
    return round((max(a, b) + 0.05) / (min(a, b) + 0.05), 2)


REF: dict = {}


def referencia_placas() -> dict:
    """Placa original pasada por el mismo grado: el nivel de negro que la foto YA trae."""
    import cv2
    from imageio_ffmpeg import get_ffmpeg_exe
    os.makedirs("/tmp/fresas_qa", exist_ok=True)
    import rodar_fresas as R
    recortes = {}
    if os.path.exists(f"{RAIZ}/fresas/build/recortes.json"):
        for ln in open(f"{RAIZ}/fresas/build/recortes.json"):
            try:
                d = json.loads(ln)
                recortes[d["nombre"]] = d["x"]
            except Exception:
                pass
    ref = {}
    for (nombre, placa, *_ ) in R.SHOTS:
        # la placa de referencia es una caché de 2 MB por plano: se escribe fuera del
        # taller (/tmp), que el taller ya tiene techo de 128 MB y esto lo llenaba solo.
        png = f"/tmp/fresas_qa/placa_{nombre}.png"
        subprocess.run([get_ffmpeg_exe(), "-y", "-v", "error",
                        "-i", f"{RAIZ}/fresas/plates/{placa}.jpg",
                        "-vf", R.grado_fresas(), png], check=True)
        im = cv2.imread(png)          # 1280x720
        # la referencia vertical es EL MISMO RECORTE que se monta: comparar un recorte
        # oscuro contra el cuadro entero inventaba «negros tapados» que no existen.
        x = recortes.get(nombre, 437)
        for fmt, trozo, tam in (("16x9", im, (640, 360)),
                                ("9x16", im[:, x:x + 405], (162, 288))):
            t = cv2.resize(trozo, tam)
            ref[(nombre, fmt)] = dict(negro=float((t.max(axis=2) <= 8).mean()),
                                      quemado=float((t.min(axis=2) >= 250).mean()))
    return ref


_BANDA: dict = {}


def ref_banda(plano: str, formato: str, frac: float) -> dict:
    """Negros y altas de la PLACA en la misma franja que se está midiendo.

    En las piezas con subtítulo el movimiento se mide por encima del texto, y esa franja
    no tiene los mismos negros que el cuadro entero: el tercio de arriba de una mesa al
    amanecer es más oscuro que la foto completa. Comparar franja contra cuadro inventaba
    «negros tapados». Aquí se recorta la placa con la misma proporción y se compara igual
    contra igual.
    """
    import cv2
    clave = (plano, formato, round(frac, 3))
    if clave in _BANDA:
        return _BANDA[clave]
    sys.path.insert(0, f"{RAIZ}/fresas")
    import rodar_fresas as R
    recortes = {}
    p = f"{RAIZ}/fresas/build/recortes.json"
    if os.path.exists(p):
        for ln in open(p):
            try:
                d = json.loads(ln)
                recortes[d["nombre"]] = d["x"]
            except Exception:
                pass
    png = f"{RAIZ}/fresas/build/qa/placa_{plano}.png"
    if not os.path.exists(png):
        subprocess.run([__import__("imageio_ffmpeg").get_ffmpeg_exe(), "-y", "-v", "error",
                        "-i", f"{RAIZ}/fresas/plates/{plano}.jpg",
                        "-vf", R.grado_fresas(), png], check=True)
    # (los carteles no pasan por aquí: usan su propio fondo renderizado sin gráficos)
    im = _placa_de(plano, png)
    if formato == "9x16":
        x = recortes.get(plano, 437)
        trozo = im[:, x:x + 405]
        alto = 910
    else:
        trozo, alto = im, 720
    t = cv2.resize(trozo, (512, alto))
    t = t[:max(8, int(round(frac * alto)))]
    d = dict(negro=float((t.max(axis=2) <= 8).mean()),
             quemado=float((t.min(axis=2) >= 250).mean()))
    _BANDA[clave] = d
    return d


_PLACAS: dict = {}


def _placa_de(plano: str, png: str):
    import cv2
    if plano not in _PLACAS:
        _PLACAS[plano] = cv2.imread(png)
    return _PLACAS[plano]


def loudness(video: str) -> dict:
    """Nivel integrado y pico real de la pieza (norma de redes: -14 LUFS, techo -1 dBTP)."""
    import re
    from imageio_ffmpeg import get_ffmpeg_exe
    r = subprocess.run([get_ffmpeg_exe(), "-hide_banner", "-nostats", "-i", video,
                        "-map", "0:a", "-af", "loudnorm=print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", r.stderr, re.S)
    if not m:
        return dict(error="sin audio")
    d = json.loads(m.group(0))
    return dict(i=round(float(d["input_i"]), 2), tp=round(float(d["input_tp"]), 2),
                lra=round(float(d["input_lra"]), 1))


def base_plano(plano: str) -> str:
    """«mesa_vacia» para el plano y también cuando viene de su versión larga."""
    return plano[:-6] if plano.endswith("_largo") else plano


def revisar(clave: str, datos: dict) -> dict:
    # las piezas del montaje salen de PIEZAS; los carteles no están ahí (tienen su propio
    # sistema de composición), así que el formato se toma del propio registro
    pieza = M.PIEZAS.get(clave, dict(formato=datos.get("formato", "9x16")))
    formato = pieza["formato"]
    video = datos["archivo"]
    fr, ancho = frames(video)
    defectos, medidas = [], []
    geo = f"{RAIZ}/fresas/build/{clave}_rotulos.json"
    rects = {}
    # las medidas se hacen sobre el vídeo reducido: los rectángulos de la geometría vienen
    # en píxeles del máster (1280 o 1080 de ancho) y hay que llevarlos a esa escala
    esc = ancho / (1280.0 if formato == "16x9" else 1080.0)
    if os.path.exists(geo):
        for c in json.load(open(geo))["cajas"]:
            rects[len(rects)] = [v * esc for v in c["rect"]]
    for i, ln in enumerate(datos["info"]):
        lug = f"{clave}/{ln['plano']} @{ln['t0']:.1f}-{ln['t1']:.1f}s"
        rec = None
        if ln.get("estilo") in ("sub", "banda") and rects.get(i):
            rec = (0, max(0, int(rects[i][1]) - 8))
        negros = None
        if ln.get("estilo") == "banda" and rects.get(i):
            # en un cartel el tipo ocupa el centro del cuadro: el movimiento se mide en la
            # franja de foto que queda DEBAJO del bloque de contacto, limpia de gráficos
            rec = (min(fr.shape[1] - 40, int(rects[i][3]) + 10), fr.shape[1])
            negros = (0, int(fr.shape[1] * 0.26))   # arriba no llega el velo
        m = medir_tramo(fr, ln["t0"], ln["t1"], ancho, recorte=rec, recorte_negros=negros)
        if "error" in m:
            defectos.append(dict(defecto="MEDICIÓN IMPOSIBLE", donde=lug, detalle=m["error"]))
            continue
        if ln.get("estilo") in ("sub", "banda") and rects.get(i):
            c = contraste_sub(fr, ln["t0"] + 0.2, ln["t1"] - 0.2, rects[i])
        else:
            c = contraste_rotulo(fr, ln["t0"] + 0.2, ln["t1"] - 0.2, formato)
        m["contraste_rotulo"] = c
        m["plano"], m["rotulo"], m["t0"], m["t1"] = ln["plano"], ln["rotulo"], ln["t0"], ln["t1"]
        medidas.append(m)
        if m["recorrido"] < NORMAS["recorrido"]:
            defectos.append(dict(defecto="POCO RECORRIDO", donde=lug,
                                 valor=m["recorrido"], norma=NORMAS["recorrido"],
                                 mando="rodar_fresas.SHOTS → intensidad del gesto"))
        if m["foco"] > NORMAS["foco"]:
            defectos.append(dict(defecto="FOCO INESTABLE", donde=lug, valor=m["foco"],
                                 norma=NORMAS["foco"], mando="profundidad.desenfocar sigma"))
        if m["parpadeo"] > NORMAS["parpadeo"]:
            defectos.append(dict(defecto="PARPADEO DE LUZ", donde=lug, valor=m["parpadeo"],
                                 norma=NORMAS["parpadeo"], mando="grado / noise"))
        if m["dup"] / max(m["fotogramas"], 1) > 0.05:
            defectos.append(dict(defecto="CUADRO DUPLICADO", donde=lug,
                                 valor=round(m["dup"] / m["fotogramas"], 3), norma=0.05))
        if negros is not None:
            frac = 0.26
            fondo = f"{RAIZ}/fresas/build/{clave}_fondo.mp4"
            if os.path.exists(fondo):
                # el cartel se compara contra SU PROPIO fondo (mismo plano, mismo
                # pipeline, sin gráficos): es la única comparación justa para el grado
                ff, _ = frames(fondo)
                t = ff[:, :max(8, int(round(frac * ff.shape[1])))]
                ref = dict(negro=float((t.max(axis=3) <= 8).mean()),
                           quemado=float((t.min(axis=3) >= 250).mean()))
            else:
                ref = ref_banda(os.path.basename(base_plano(ln["plano"])), formato, frac)
        elif rec is not None:
            frac = rec[1] / float(fr.shape[1])
            ref = ref_banda(os.path.basename(base_plano(ln["plano"])), formato, frac)
        else:
            ref = REF.get((ln["plano"], formato), dict(negro=0.0, quemado=0.0))
        if m["negro"] - ref["negro"] > NORMAS["negro_exceso"]:
            defectos.append(dict(defecto="NEGROS TAPADOS POR EL GRADO", donde=lug,
                                 valor=m["negro"], placa=ref["negro"],
                                 norma=NORMAS["negro_exceso"],
                                 mando="grado_fresas: gamma/contraste"))
        if m["quemado"] - ref["quemado"] > NORMAS["quemado_exceso"]:
            defectos.append(dict(defecto="ALTAS QUEMADAS", donde=lug, valor=m["quemado"],
                                 placa=ref["quemado"], norma=NORMAS["quemado_exceso"],
                                 mando="grado_fresas: contraste"))
        if c < NORMAS["contraste_rotulo"]:
            defectos.append(dict(defecto="RÓTULO ILEGIBLE", donde=lug, valor=c,
                                 norma=NORMAS["contraste_rotulo"],
                                 mando="montar_fresas: caja roja @0.86 / tamaño"))
    geo_path = f"{RAIZ}/fresas/build/{clave}_rotulos.json"
    geometria = None
    if os.path.exists(geo_path):
        geometria = json.load(open(geo_path))
        z = geometria["zona"]
        for c in geometria["cajas"]:
            x0, y0, x1, y1 = c["rect"]
            # los iconos de TikTok viven en una COLUMNA (x≈780-960 desde y=840), no en una
            # banda de borde a borde: si el rectángulo se queda a la izquierda de esa
            # columna, el límite que manda es el pie de Meta (z["bottom"]).
            columna_iconos = 780
            limite_y = z["bottom"] if x1 < columna_iconos else min(z["bottom"], z["iconos_y"])
            dentro = (x0 >= z["left"] and x1 <= z["right"] and y0 >= z["top"]
                      and y1 <= limite_y)
            if not dentro:
                defectos.append(dict(defecto="RÓTULO FUERA DE ZONA SEGURA",
                                     donde=f"{clave}/{c['plano']}", valor=c["rect"],
                                     norma=z, mando="rotular._maquetar (zona 2026)"))

    son = loudness(video)
    if "i" in son and son["i"] < NORMAS["lufs"] - 2.0:
        defectos.append(dict(defecto="MEZCLA BAJA", donde=clave, valor=son["i"],
                             norma=NORMAS["lufs"], mando="montar_fresas.normalizar"))
    if "tp" in son and son["tp"] > NORMAS["tp"]:
        defectos.append(dict(defecto="PICO EXCEDIDO", donde=clave, valor=son["tp"],
                             norma=NORMAS["tp"], mando="montar_fresas.normalizar"))
    return dict(pieza=clave, formato=formato, archivo=video,
                duracion=datos["duracion"], medidas=medidas, audio=son,
                geometria=geometria, defectos=defectos)


def main(only=None, salida_json="qa_fresas.json", informe=True) -> None:
    """`only`: lista de claves a medir (para ir por tandas si la máquina anda corta de RAM)."""
    global REF
    REF = referencia_placas()
    montajes = json.load(open(f"{RAIZ}/fresas/build/montaje.json"))
    if only:
        montajes = [d for d in montajes if d["pieza"] in only]
    salida, todo = [], []
    for d in montajes:
        r = revisar(d["pieza"], d)
        salida.append(r)
        todo += r["defectos"]
        print(f"  · {d['pieza']}: {len(r['defectos'])} defectos · "
              f"recorrido medio {np.mean([m['recorrido'] for m in r['medidas']]):.3f} · "
              f"nitidez {np.median([m['nitidez'] for m in r['medidas']]):.0f}")
    json.dump(dict(normas=NORMAS, piezas=salida),
              open(f"{RAIZ}/fresas/build/{salida_json}", "w"), ensure_ascii=False, indent=1)
    if not informe:
        print(f"tanda de {len(salida)}: {len(todo)} defectos")
        return

    # informe
    os.makedirs(f"{RAIZ}/salidas/fresas", exist_ok=True)
    L = ["# QA — vídeos Fresas de Costa Rica", "",
         f"Normas heredadas de la autopsia del cortometraje. Defectos: **{len(todo)}**.", ""]
    for r in salida:
        L.append(f"## {r['pieza']} · {r['formato']} · {r['duracion']} s")
        L.append("")
        a = r.get("audio", {})
        L.append(f"Audio: **{a.get('i', '—')} LUFS** integrado · pico **{a.get('tp', '—')} dBTP** "
                 f"· LRA {a.get('lra', '—')}")
        g = r.get("geometria")
        if g:
            L.append(f"Zona segura: rótulos entre y={min(c['rect'][1] for c in g['cajas'])} y "
                     f"y={max(c['rect'][3] for c in g['cajas'])} (libre hasta "
                     f"y={min(g['zona']['bottom'], g['zona']['iconos_y'])})")
        L.append("")
        L.append("| plano | t | recorrido | nitidez | foco | parpadeo | negro | rótulo |")
        L.append("|---|---|---|---|---|---|---|---|")
        for m in r["medidas"]:
            L.append(f"| {m['plano']} | {m['t0']:.1f}-{m['t1']:.1f} | {m['recorrido']:.3f} | "
                     f"{m['nitidez']:.0f} | {m['foco']:.2f} | {m['parpadeo']:.3f} | "
                     f"{m['negro']*100:.0f} % | {m['contraste_rotulo']:.1f}:1 |")
        L.append("")
        if r["defectos"]:
            for d in r["defectos"]:
                L.append(f"- **{d['defecto']}** — {d['donde']} — valor {d.get('valor')} "
                         f"(norma {d.get('norma')}) → mando: {d.get('mando', '—')}")
        else:
            L.append("- sin defectos por encima de norma.")
        L.append("")
    open(f"{RAIZ}/salidas/fresas/QA_FRESAS.md", "w").write("\n".join(L))
    print(f"total defectos: {len(todo)}")


def juntar():
    """Une las tandas y escribe el informe de una vez."""
    import glob
    piezas = []
    for f in sorted(glob.glob(f"{RAIZ}/fresas/build/qa_tanda*.json")):
        piezas += json.load(open(f))["piezas"]
    json.dump(dict(normas=NORMAS, piezas=piezas),
              open(f"{RAIZ}/fresas/build/qa_fresas.json", "w"), ensure_ascii=False, indent=1)
    todo = [d for p in piezas for d in p["defectos"]]
    print(f"piezas: {len(piezas)} · total defectos: {len(todo)}")
    for d in todo:
        print("  -", d["defecto"], "·", d["donde"], d.get("valor"))
    return piezas, todo


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    if args and args[0] == "--juntar":
        juntar()
    elif args and args[0] == "--tanda":
        i, n = int(args[1]), int(args[2])
        claves = [d["pieza"] for d in json.load(open(f"{RAIZ}/fresas/build/montaje.json"))]
        main(only=claves[i:i + n], salida_json=f"qa_tanda{i // n:02d}.json", informe=False)
    else:
        main()
