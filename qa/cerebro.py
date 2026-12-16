#!/usr/bin/env python3
"""
EL CEREBRO — ve, diagnostica, investiga, prueba y solo entonces repara.

Cada vez que se ejecuta:

  ① VE        corre el QA de cuadros/boca (`qa/qa_perfecto.py`) y el de cine
              (`qa/qa_cine.py`): temblor de cámara, deriva de bordes, textura del parche
              de labios contra la piel de la misma cara.
  ② DIAGNOSTICA  reglas numéricas: «la boca está más lisa que la piel», «la cámara
              tiembla», «la boca va desplazada», «la malla facial no ve esta cara»...
  ③ INVESTIGA  busca en Hugging Face, GitHub y arXiv para cada diagnóstico, y guarda lo
              hallado en `qa/CONOCIMIENTO.json`. Es acumulativo: no repite búsquedas ya
              hechas y recuerda lo que YA se probó y falló.
  ④ PRUEBA    para los diagnósticos que tienen candidato implementado, renderiza una tira
              corta con y sin el arreglo y mide. Solo se adopta si el número mejora.
  ⑤ REPARA    escribe los parámetros ganadores en `cortometraje/parametros.json` (el
              rodaje los lee) y deja constancia en `qa/REGISTRO_MEJORAS.json`.

Uso:  python3 qa/cerebro.py [--video ruta.mp4] [--sin-investigar] [--sin-probar]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = f"{RAIZ}/salidas"
CONOCIMIENTO = f"{RAIZ}/qa/CONOCIMIENTO.json"
REGISTRO = f"{RAIZ}/qa/REGISTRO_MEJORAS.json"
PARAMS = f"{RAIZ}/cortometraje/parametros.json"
VIDEO = next((a for a in sys.argv[1:] if a.endswith(".mp4")), f"{SAL}/ULTIMA_RONDA_v6_16x9.mp4")


# ─────────────────────────────────────────────────────── utilidades
def _cargar(p, defecto):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:                                              # noqa: BLE001
        return defecto


def _guardar(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)


def _api(url):
    req = urllib.request.Request(url, headers={"User-Agent": "cerebro-fabricante/1"})
    with urllib.request.urlopen(req, timeout=35) as r:
        return json.load(r)


# ─────────────────────────────────────────────────────── ① ver
def ver(video: str) -> dict:
    print("① VE — midiendo cuadros, boca y cine…")
    try:
        subprocess.run([sys.executable, f"{RAIZ}/qa/qa_perfecto.py", video],
                       cwd=RAIZ, capture_output=True, timeout=1800)
    except Exception as e:                                         # noqa: BLE001
        print(f"   qa_perfecto falló: {e}")
    sys.path.insert(0, f"{RAIZ}/qa")
    import qa_cine
    qa_cine.VIDEO = video
    m = dict(cuadros=_cargar(f"{SAL}/QA_PERFECTO.json", {}),
             cine=dict(paralaje=qa_cine.medir_paralaje(video), boca=qa_cine.medir_boca(video)))
    return m


# ─────────────────────────────────────────────────────── ② diagnosticar
def diagnosticar(m: dict) -> list[dict]:
    d = []
    cine = m["cine"]
    for plano, b in cine["boca"].items():
        if not b.get("medible"):
            continue
        if b["textura_boca"] < 0.75:
            d.append(dict(regla="boca_plastica", plano=plano,
                          dice=(f"el parche de labios tiene el {b['textura_boca'] * 100:.0f} % de la "
                                f"textura de la piel de al lado → se lee como plástico"),
                          datos=b, claves=["face detail transfer high frequency",
                                           "lip sync realism texture", "gfpgan onnx"]))
        if b["nervios"] > 1.6:
            d.append(dict(regla="boca_parpadea", plano=plano,
                          dice=f"el parche vibra {b['nervios']:.1f}× más que la piel",
                          datos=b, claves=["temporal consistency video stitching",
                                           "wav2lip flicker"]))
        if b["costura"] > 12:
            d.append(dict(regla="costura_boca", plano=plano,
                          dice=f"salto de gradiente en el borde del parche ({b['costura']:.0f})",
                          datos=b, claves=["seamless blending poisson image editing"]))
    p = cine["paralaje"]
    if p["temblor_px"] > 0.8:
        d.append(dict(regla="camara_tiembla", plano="(vídeo)",
                      dice=f"la cámara acelera {p['temblor_px']:.2f} px por cuadro de media "
                           f"(p95 {p['temblor_p95']:.2f}): movimiento de mano falso",
                      datos=p, claves=["depth based 2.5d parallax", "smooth camera motion path"]))
    if p["foco_inestable"] > 0.25:
        d.append(dict(regla="foco_baila", plano="(vídeo)",
                      dice=f"la nitidez oscila un {p['foco_inestable'] * 100:.0f} % a lo largo del plano",
                      datos=p, claves=["depth of field bokeh rendering", "consistent focus pull"]))
    for plano, v in (m["cuadros"].get("labios") or {}).items():
        if v.get("medible") and v.get("mar_p90", 1) < 0.18:
            d.append(dict(regla="boca_baja", plano=plano,
                          dice=f"la apertura máxima (p90 {v['mar_p90']:.2f}) se queda corta",
                          datos=v, claves=["lip sync amplitude", "audio driven facial animation"]))
        if v.get("medible") is False:
            d.append(dict(regla="sin_malla", plano=plano,
                          dice="la malla facial no detecta esta cara: no se puede afirmar qué fonema dice",
                          datos=v, claves=["face landmark low light robust", "face detection heavy makeup"]))
    return d


# ─────────────────────────────────────────────────────── ③ investigar
def investigar(diags: list[dict]) -> list[dict]:
    base = _cargar(CONOCIMIENTO, {"buscado": {}, "probado": [], "hallazgos": []})
    hoy = dt.date.today().isoformat()
    vistos = set()
    for dg in diags:
        if dg["regla"] in vistos or dg["regla"] in base["buscado"]:
            continue
        vistos.add(dg["regla"])
        clave = dg["claves"][0]
        hallados = []
        try:
            for tipo in ("models", "datasets"):
                for i in _api(f"https://huggingface.co/api/{tipo}?search={urllib.parse.quote(clave)}&limit=4"):
                    hallados.append(dict(fuente=f"HF-{tipo[:-1]}", nombre=i["id"],
                                         url=f"https://huggingface.co/{tipo}/{i['id']}",
                                         nota=f"{i.get('likes', 0)}♥ {i.get('downloads', 0)}↓"))
        except Exception:                                          # noqa: BLE001
            pass
        try:
            for q in dg["claves"][1:]:
                r = _api("https://api.github.com/search/repositories?q="
                         f"{urllib.parse.quote(q)}&sort=stars&order=desc&per_page=4")
                for i in r.get("items", []):
                    hallados.append(dict(fuente="GitHub", nombre=i["full_name"], url=i["html_url"],
                                         nota=f"{i['stargazers_count']}★", desc=(i.get("description") or "")[:110]))
        except Exception:                                          # noqa: BLE001
            pass
        try:
            with urllib.request.urlopen("http://export.arxiv.org/api/query?search_query=all:"
                                        f"{urllib.parse.quote(clave)}&max_results=3", timeout=30) as r:
                xml = r.read().decode("utf-8", "replace")
            for trozo in xml.split("<entry>")[1:4]:
                tit = " ".join(trozo.split("<title>")[1].split("</title>")[0].split())
                enl = trozo.split("<id>")[1].split("</id>")[0].strip()
                hallados.append(dict(fuente="arXiv", nombre=tit[:100], url=enl, nota="paper"))
        except Exception:                                          # noqa: BLE001
            pass
        base["buscado"][dg["regla"]] = hoy
        base["hallazgos"].append(dict(fecha=hoy, regla=dg["regla"], clave=clave, items=hallados))
        print(f"   investigado «{dg['regla']}»: {len(hallados)} hallazgos")
    _guardar(CONOCIMIENTO, base)
    return base["hallazgos"]


# ─────────────────────────────────────────────────────── ④ probar
def _tira_palaje(n=24):
    """A/B del paralaje: capas GrabCut + senos  vs  profundidad."""
    sys.path.insert(0, f"{RAIZ}/cortometraje")
    import cv2
    import numpy as np
    import animar
    import profundidad as P
    W, H = 1280, 720
    placa = animar.cargar(f"{RAIZ}/cortometraje/plates2/mara_medio.jpg", W, H)
    D = P.profundidad(placa, "mara_medio")
    fg, bg = animar.separar(placa)
    bg = animar.desenfocar_fondo(bg, 2)
    A = [animar.paralaje(fg, bg, W, H, "in", k / (n - 1), k) for k in range(n)]
    B = [P.desenfocar_por_profundidad(P.cuadro(placa, D, "in", k, n), D, 3.0) for k in range(n)]

    def temblor(frames):
        g = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32), (640, 360)) for f in frames]
        mov = np.array([cv2.phaseCorrelate(a, b)[0] for a, b in zip(g, g[1:])])
        acc = np.sqrt((np.diff(mov, axis=0) ** 2).sum(1))
        nit = float(np.median([cv2.Laplacian(cv2.resize(x.astype(np.uint8), (640, 360)), cv2.CV_32F).var() for x in g]))
        return dict(temblor=float(acc.mean()), p95=float(np.percentile(acc, 95)), nitidez=nit)

    a, b = temblor(A), temblor(B)
    print(f"   paralaje: capas+senos {a} → profundidad {b}")
    return a, b


def _tira_grano(n=48):
    """A/B del realismo de labios: grano de la placa 0 vs 2,0."""
    sys.path.insert(0, f"{RAIZ}/cortometraje")
    sys.path.insert(0, f"{RAIZ}/qa")
    import cv2
    import numpy as np
    import animar
    import wav2lip_onnx as W2L
    import rodar2 as R
    from qa_cine import _hf
    d = R.PLACAS["plates2/mara_final.jpg"]
    img = animar.cargar(f"{RAIZ}/cortometraje/plates2/mara_final.jpg", R.W, R.H)
    m = W2L.mascara_desde_boca(tuple(d["boca"]), tuple(d["cara"]), img.shape)
    wav = "/tmp/kassets/l2.wav"
    if not os.path.exists(wav):
        return None
    BOCA, PIEL = (615, 412, 150, 100), (600, 300, 130, 70)

    def textura(fr):
        hb, hc = [], []
        for f in fr:
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
            hb.append(_hf(g[BOCA[1]:BOCA[1] + BOCA[3], BOCA[0]:BOCA[0] + BOCA[2]]))
            hc.append(_hf(g[PIEL[1]:PIEL[1] + PIEL[3], PIEL[0]:PIEL[0] + PIEL[2]]))
        return float(np.mean(hb) / max(np.mean(hc), 1e-6))

    res = {}
    for grano in (0.0, 2.0):
        fr = W2L.hablar(img, tuple(d["cara"]), wav, fps=24, n_frames=n, progreso=None,
                        ganancia=1.30, retardo_frames=-2, grano=grano, **m)
        res[grano] = textura(fr)
        print(f"   grano {grano}: textura boca/piel {res[grano]:.2f}")
    return res


def probar(diags: list[dict]) -> dict:
    aplicados = {}
    reglas = {d["regla"] for d in diags}
    if "camara_tiembla" in reglas or "foco_baila" in reglas or True:
        try:
            a, b = _tira_palaje()
            if b["temblor"] < a["temblor"] * 0.8 and b["nitidez"] > a["nitidez"]:
                aplicados["paralaje"] = dict(metodo="profundidad",
                                             antes=round(a["temblor"], 3), despues=round(b["temblor"], 3),
                                             unidad="px de aceleración de cámara")
        except Exception as e:                                     # noqa: BLE001
            print(f"   A/B de paralaje no se pudo medir: {e}")
    if "boca_plastica" in reglas:
        try:
            r = _tira_grano()
            if r and r[2.0] > r[0.0] * 1.25:
                aplicados["grano"] = dict(valor=2.0, antes=round(r[0.0], 2), despues=round(r[2.0], 2),
                                          unidad="textura boca/piel")
        except Exception as e:                                     # noqa: BLE001
            print(f"   A/B de grano no se pudo medir: {e}")
    return aplicados


# ─────────────────────────────────────────────────────── ⑤ reparar
def reparar(aplicados: dict) -> None:
    params = _cargar(PARAMS, {})
    hoy = dt.date.today().isoformat()
    reg = _cargar(REGISTRO, [])
    for nombre, v in aplicados.items():
        params[nombre] = v
        reg.append(dict(nombre=f"cerebro: {nombre}", fecha=hoy, antes=v["antes"], despues=v["despues"],
                        delta=round(v["despues"] - v["antes"], 4), unidad=v["unidad"],
                        nota="adoptado por el cerebro tras A/B medido"))
    if aplicados:
        _guardar(PARAMS, params)
        _guardar(REGISTRO, reg)
    print(f"   reparaciones adoptadas: {list(aplicados) or 'ninguna'}")


# ─────────────────────────────────────────────────────── informe
def informe(m, diags, hallazgos, aplicados):
    hoy = dt.date.today().isoformat()
    L = [f"# Cerebro — {hoy}", "",
         f"Vídeo mirado: **{m['cuadros'].get('video', os.path.basename(VIDEO))}**", "",
         "## Lo que ve", "",
         "| plano | textura boca/piel | contraste | costura | nervios |",
         "|---|---|---|---|---|"]
    for plano, b in m["cine"]["boca"].items():
        if b.get("medible"):
            L.append(f"| {plano} | {b['textura_boca']:.2f}× | {b['contraste_boca']:.2f}× | "
                     f"{b['costura']:.1f} | {b['nervios']:.2f}× |")
    p = m["cine"]["paralaje"]
    L += ["", f"Cámara: temblor **{p['temblor_px']:.2f} px** (p95 {p['temblor_p95']:.2f}) · "
              f"deriva de bordes {p['deriva_bordes']:.3f} · foco inestable {p['foco_inestable'] * 100:.0f} % · "
              f"nitidez {p['nitidez_mediana']:.0f}", "", "## Diagnóstico", ""]
    if not diags:
        L.append("Nada fuera de umbral.")
    for d in diags:
        L.append(f"- **{d['plano']}** · `{d['regla']}` — {d['dice']}")
    L += ["", "## Investigación (HF / GitHub / arXiv)", ""]
    vistos = set()
    for h in hallazgos[-6:]:
        if h["regla"] in vistos:
            continue
        vistos.add(h["regla"])
        L.append(f"### {h['regla']} — buscado con «{h['clave']}»")
        for i in h["items"][:6]:
            enl = f"[{i['nombre']}]({i['url']})" if i.get("url") else i["nombre"]
            L.append(f"- {i['fuente']}: {enl} — {i.get('nota', '')} {('· ' + i.get('desc', '')) if i.get('desc') else ''}")
        L.append("")
    L += ["## Arreglos probados y adoptados", ""]
    if not aplicados:
        L.append("Ninguno superó el A/B en esta pasada.")
    for k, v in aplicados.items():
        L.append(f"- **{k}**: {v['antes']} → **{v['despues']}** {v['unidad']}")
    with open(f"{SAL}/CEREBRO.md", "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"  → {SAL}/CEREBRO.md")


def main() -> None:
    m = ver(VIDEO)
    diags = diagnosticar(m)
    print(f"② DIAGNOSTICA — {len(diags)} hallazgos")
    for d in diags:
        print(f"   · {d['plano']}: {d['dice']}")
    hallazgos = [] if "--sin-investigar" in sys.argv else investigar(diags)
    aplicados = {} if "--sin-probar" in sys.argv else probar(diags)
    reparar(aplicados)
    informe(m, diags, hallazgos, aplicados)


if __name__ == "__main__":
    main()
