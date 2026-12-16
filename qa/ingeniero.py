#!/usr/bin/env python3
"""
EL INGENIERO DE IMAGEN — el que mira el QA, investiga y deja constancia.

No opina: lee los números de `salidas/QA_PERFECTO.json`, los convierte en un diagnóstico,
sale a buscar (GitHub, Hugging Face, arXiv) quién resolvió ese mismo defecto, puntúa los
candidatos y escribe `salidas/INGENIERO.md`. Los arreglos que YA se aplicaron y se
midieron viven en `qa/REGISTRO_MEJORAS.json` (antes → después), de modo que cada mejora
queda con su número, no con una promesa.

Uso:
    python3 qa/ingeniero.py                 # diagnóstico + investigación del día
    python3 qa/ingeniero.py --aplicar NOMBRE --antes 0.012 --despues 0.085 \
        --unidad "MAR med" --nota "..."     # registra un arreglo YA medido
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_QA = f"{RAIZ}/salidas/QA_PERFECTO.json"
SALIDA = f"{RAIZ}/salidas/INGENIERO.md"
REGISTRO = f"{RAIZ}/qa/REGISTRO_MEJORAS.json"

# ── reglas de diagnóstico: síntoma medido → causa probable → qué investigar
REGLAS = [
    dict(id="boca_quieta", prueba=lambda m: m.get("mar_med", 1) < 0.06,
         diag="la boca casi no abre (MAR bajo): el generador de labios es débil o el parche "
              "está aplastado por la máscara de fundido",
         claves=["wav2lip gan onnx", "lip sync onnx model", "talking head audio driven face"]),
    dict(id="boca_baja", prueba=lambda m: m.get("medible") and m.get("mar_p90", 1) < 0.18,
         diag="la apertura máxima se queda corta incluso en vocales abiertas (p90 < 0,18)",
         claves=["lip sync amplitude boost", "audio driven facial animation"],
          ),
    # el desfase se juzga con el retraso por sílabas (mediana); la correlación global solo
    # si su pico domina, porque en réplicas cortas se va a lóbulos falsos
    dict(id="desfase", prueba=lambda m: bool(m.get("medible")) and (
        abs(m["silabas_retraso_ms"]) > 80 if m.get("silabas_retraso_ms") is not None
        else abs(m.get("lag_ms", 0)) > 80 and m.get("dominio", 0) >= 0.05),
         diag="la boca va desplazada respecto al audio (|desfase| > 80 ms): ventana de mel "
              "descentrada o mezcla mal alineada",
         claves=["lip sync offset correction", "syncnet lip sync evaluation"]),
    dict(id="silabas_perdidas", prueba=lambda m: bool(m.get("medible")) and m.get("silabas_pct", 100) < 80,
         diag="hay sílabas sin apertura de boca: la boca no articula todas las vocales",
         claves=["viseme detection", "phoneme viseme mapping audio"]),
    dict(id="sin_malla", prueba=lambda m: m.get("medible") is False,
         diag="la malla facial no detecta la cara (maquillaje/oscuro): no se puede afirmar "
              "qué fonema dice; hace falta medir con otro método o replantear el plano",
         claves=["face landmark dark low light detection", "robust face mesh low light"]),
    dict(id="cuadros_sucios", prueba=lambda q: q.get("bloqueo", 0) > 1.10 or q.get("saltos_luma", 0) > 6,
         diag="artefactos de compresión o saltos de brillo entre cuadros",
         claves=["video compression deblocking", "temporal consistency video restoration"]),
]


def _get(url: str, timeout: int = 30):
    req = urllib.request.Request(url, headers={"User-Agent": "qa-ingeniero/2.0",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def buscar_github(clave: str, limite: int = 6) -> list[dict]:
    try:
        d = _get("https://api.github.com/search/repositories?q="
                 f"{urllib.parse.quote(clave)}&sort=stars&order=desc&per_page={limite}")
        return [dict(fuente="GitHub", nombre=i["full_name"], url=i["html_url"],
                     nota=f"{i['stargazers_count']}★ · {i.get('language') or '—'}",
                     desc=(i.get("description") or "")[:120]) for i in d.get("items", [])]
    except Exception as e:                                        # noqa: BLE001
        return [dict(fuente="GitHub", nombre="(sin respuesta)", url="", nota=str(e)[:80], desc="")]


def buscar_hf(clave: str, limite: int = 6) -> list[dict]:
    out = []
    for tipo in ("models", "datasets"):
        try:
            d = _get(f"https://huggingface.co/api/{tipo}?search={urllib.parse.quote(clave)}&limit={limite}")
            for i in d[:limite]:
                out.append(dict(fuente=f"HF-{tipo[:-1]}", nombre=i["id"],
                                url=f"https://huggingface.co/{tipo}/{i['id']}",
                                nota=f"{i.get('likes', 0)}♥", desc=", ".join(i.get("tags", [])[:5])))
        except Exception as e:                                    # noqa: BLE001
            out.append(dict(fuente=f"HF-{tipo[:-1]}", nombre="(sin respuesta)", url="", nota=str(e)[:80], desc=""))
    return out


def buscar_arxiv(clave: str, limite: int = 4) -> list[dict]:
    u = ("http://export.arxiv.org/api/query?search_query=all:"
         f"{urllib.parse.quote(clave)}&start=0&max_results={limite}&sortBy=relevance")
    try:
        with urllib.request.urlopen(u, timeout=30) as r:
            xml = r.read().decode("utf-8", "replace")
    except Exception as e:                                        # noqa: BLE001
        return [dict(fuente="arXiv", nombre="(sin respuesta)", url="", nota=str(e)[:80], desc="")]
    out = []
    for trozo in xml.split("<entry>")[1:limite + 1]:
        tit = trozo.split("<title>")[1].split("</title>")[0].strip().replace("\n", " ")
        enl = trozo.split("<id>")[1].split("</id>")[0].strip()
        out.append(dict(fuente="arXiv", nombre=" ".join(tit.split())[:110], url=enl, nota="paper", desc=""))
    return out


def cargar(p: str, defecto):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:                                             # noqa: BLE001
        return defecto


def guardar(p: str, d) -> None:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)


def registrar(nombre: str, antes: float, despues: float, unidad: str, nota: str) -> None:
    reg = cargar(REGISTRO, [])
    reg.append(dict(nombre=nombre, fecha=dt.date.today().isoformat(), antes=antes,
                    despues=despues, delta=round(despues - antes, 4), unidad=unidad, nota=nota))
    guardar(REGISTRO, reg)
    print(f"registrado: {nombre} {antes} → {despues} {unidad}")


def main() -> None:
    if "--aplicar" in sys.argv:
        a = sys.argv
        g = lambda k, d=None: a[a.index(k) + 1] if k in a else d        # noqa: E731
        registrar(g("--aplicar"), float(g("--antes")), float(g("--despues")),
                  g("--unidad", "—"), g("--nota", ""))
        return

    qa = cargar(JSON_QA, {})
    if not qa:
        sys.exit("falta salidas/QA_PERFECTO.json — corre primero qa/qa_perfecto.py")
    reg = cargar(REGISTRO, [])
    hoy = dt.date.today().isoformat()

    diagnosticos = []
    for nombre, m in (qa.get("labios") or {}).items():
        for r in REGLAS:
            try:
                if r["prueba"](m):
                    diagnosticos.append(dict(plano=nombre, regla=r["id"], diag=r["diag"], claves=r["claves"],
                                             datos={k: m.get(k) for k in
                                                    ("mar_med", "mar_p90", "mar_max", "corr", "lag_ms",
                                                     "silabas_pct", "silabas_retraso_ms", "medible")}))
            except Exception:                                     # noqa: BLE001
                continue
    for r in REGLAS:
        if r["id"].startswith("cuadros"):
            try:
                if r["prueba"](qa.get("cuadros", {})):
                    diagnosticos.append(dict(plano="(vídeo)", regla=r["id"], diag=r["diag"], claves=r["claves"],
                                             datos={k: qa["cuadros"].get(k) for k in ("bloqueo", "saltos_luma")}))
            except Exception:                                     # noqa: BLE001
                pass

    # investigación: una búsqueda por regla distinta (sin repetir)
    vistos, lineas_inv = set(), []
    for d in diagnosticos:
        if d["regla"] in vistos:
            continue
        vistos.add(d["regla"])
        lineas_inv.append((d, buscar_hf(d["claves"][0], 4) + buscar_github(d["claves"][-1], 4)
                           + buscar_arxiv(d["claves"][0], 3)))

    L = [f"# Ingeniero de imagen — {hoy}", "",
         f"Fuente de los números: `{os.path.basename(JSON_QA)}` del vídeo "
         f"**{qa.get('video', '?')}**. Esto no es una opinión: cada línea sale de una métrica.",
         "", "## Diagnóstico", ""]
    if not diagnosticos:
        L.append("Sin defectos por encima de los umbrales. (Sospechoso: revisa que el QA haya medido la boca.)")
    for d in diagnosticos:
        datos = ", ".join(f"{k}={v}" for k, v in d["datos"].items() if v is not None)
        L.append(f"- **{d['plano']}** · `{d['regla']}` — {d['diag']}  \n  datos: {datos}")
    L += ["", "## Investigación", ""]
    for d, cands in lineas_inv:
        L.append(f"### {d['regla']}")
        for c in cands:
            enl = f"[{c['nombre']}]({c['url']})" if c["url"] else c["nombre"]
            L.append(f"- {c['fuente']}: {enl} — {c['nota']} {('· ' + c['desc']) if c['desc'] else ''}")
        L.append("")
    L += ["## Arreglos ya medidos (antes → después)", "",
          "| fecha | arreglo | antes | después | Δ | unidad | nota |", "|---|---|---|---|---|---|---|"]
    for r in reg:
        L.append(f"| {r['fecha']} | {r['nombre']} | {r['antes']} | {r['despues']} | "
                 f"{r['delta']:+} | {r['unidad']} | {r['nota']} |")
    if not reg:
        L.append("| — | (vacío) | | | | | |")
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"→ {SALIDA}  ({len(diagnosticos)} diagnósticos, {len(reg)} arreglos registrados)")


if __name__ == "__main__":
    main()
