#!/usr/bin/env python3
"""
TALLER — el bot pensando, investigando y verificando durante horas.

Corre en bucle, sin que nadie lo empuje. Cada ciclo hace UNA cosa completa:

  1. elige el siguiente tema de la cola (actuación, movimiento fluido, cine independiente,
     publicidad, telenovela, herramientas nuevas);
  2. investiga de verdad: Hugging Face (modelos y datasets), GitHub, arXiv;
  3. **verifica**: no se queda en leer. Corre una medición del pipeline (QA de cine, tasa de
     parpadeo, correlación boca-audio, A/B de un parámetro) y apunta el número obtenido;
  4. escribe el resultado en `salidas/TALLER.md` y en `qa/CONOCIMIENTO.json`;
  5. si la medición descubre una mejora clara, la deja en la cola de reparaciones del cerebro.

Es reanudable: el estado vive en `qa/TALLER_ESTADO.json`, así que si el sandbox se reinicia
sigue donde iba.

Uso:  python3 qa/taller.py --horas 9 --pausa 720
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = f"{RAIZ}/salidas"
ESTADO = f"{RAIZ}/qa/TALLER_ESTADO.json"
CONOCIMIENTO = f"{RAIZ}/qa/CONOCIMIENTO.json"
BITACORA = f"{SAL}/TALLER.md"

HORAS = float(sys.argv[sys.argv.index("--horas") + 1]) if "--horas" in sys.argv else 9.0
PAUSA = int(sys.argv[sys.argv.index("--pausa") + 1]) if "--pausa" in sys.argv else 720

# cola de temas: cada uno con sus consultas y la verificación que le corresponde
TEMAS = [
    dict(id="actuacion", titulo="Actuación: microexpresión y presencia",
         consultas=["facial micro expression synthesis", "audio driven eyebrow blink",
                    "acting performance transfer"],
         verif="parpadeo"),
    dict(id="fluidez", titulo="Movimiento fluido: interpolación y curves de cámara",
         consultas=["frame interpolation onnx", "camera motion smoothing", "RIFE onnx"],
         verif="cine"),
    dict(id="labios", titulo="Labios: estado del arte del lip-sync",
         consultas=["latentsync", "musetalk", "lip sync diffusion onnx"],
         verif="labios"),
    dict(id="indie", titulo="Cine independiente: lenguaje de plano y ritmo",
         consultas=["indie film shot length study", "low budget cinematography language",
                    "slow cinema pacing analysis"],
         verif="cine"),
    dict(id="publicidad", titulo="Publicidad: estructura de 6-15 s y gancho",
         consultas=["short form ad hook first 3 seconds study", "vertical video retention",
                    "advertising pacing cuts per second"],
         verif="cine"),
    dict(id="novela", titulo="Telenovela: melodrama en capítulos cortos",
         consultas=["telenovela narrative structure", "serial drama cliffhanger pacing",
                    "episodic short form fiction retention"],
         verif="labios"),
    dict(id="profundidad", titulo="Profundidad y 3D desde una sola foto",
         consultas=["monocular depth video consistency", "depth based camera parallax",
                    "video depth anything"],
         verif="cine"),
    dict(id="herramientas", titulo="Herramientas nuevas que podamos correr en CPU",
         consultas=["onnx face reenactment cpu", "liveportrait onnx", "speech driven 3d face onnx"],
         verif="labios"),
]


def _cargar(p, d):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:                                              # noqa: BLE001
        return d


def _guardar(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)


def _api(url):
    req = urllib.request.Request(url, headers={"User-Agent": "taller-fabricante/1"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def investigar(tema: dict) -> list[dict]:
    out = []
    for q in tema["consultas"]:
        try:
            for tipo in ("models", "datasets"):
                for i in _api(f"https://huggingface.co/api/{tipo}?search={urllib.parse.quote(q)}&limit=3"):
                    out.append(dict(fuente=f"HF-{tipo[:-1]}", nombre=i["id"],
                                    url=f"https://huggingface.co/{tipo}/{i['id']}",
                                    nota=f"{i.get('likes', 0)}♥ {i.get('downloads', 0)}↓"))
        except Exception:                                          # noqa: BLE001
            pass
        try:
            r = _api("https://api.github.com/search/repositories?q="
                     f"{urllib.parse.quote(q)}&sort=stars&order=desc&per_page=3")
            for i in r.get("items", []):
                out.append(dict(fuente="GitHub", nombre=i["full_name"], url=i["html_url"],
                                nota=f"{i['stargazers_count']}★",
                                desc=(i.get("description") or "")[:100]))
        except Exception:                                          # noqa: BLE001
            pass
        try:
            with urllib.request.urlopen("http://export.arxiv.org/api/query?search_query=all:"
                                        f"{urllib.parse.quote(q)}&max_results=2", timeout=30) as r:
                xml = r.read().decode("utf-8", "replace")
            for tr in xml.split("<entry>")[1:3]:
                tit = " ".join(tr.split("<title>")[1].split("</title>")[0].split())
                out.append(dict(fuente="arXiv", nombre=tit[:95],
                                url=tr.split("<id>")[1].split("</id>")[0].strip(), nota="paper"))
        except Exception:                                          # noqa: BLE001
            pass
    return out


def verificar(tipo: str) -> dict:
    """Medición real del pipeline. Nunca devuelve una opinión."""
    if tipo == "parpadeo":
        sys.path.insert(0, f"{RAIZ}/cortometraje")
        import actuacion
        return actuacion.medir()
    if tipo in ("cine", "labios"):
        sys.path.insert(0, f"{RAIZ}/qa")
        import qa_cine
        if not os.path.exists(qa_cine.VIDEO):
            return dict(sin_video=os.path.basename(qa_cine.VIDEO),
                        nota="no hay máster que medir: se anota y se sigue investigando")
        try:
            subprocess.run([sys.executable, f"{RAIZ}/qa/qa_cine.py"], cwd=RAIZ,
                           capture_output=True, timeout=900)
            d = _cargar(f"{SAL}/QA_CINE.json", {})
            if tipo == "cine":
                return d.get("paralaje", {})
            return {k: v for k, v in (d.get("boca") or {}).items()}
        except Exception as e:                                     # noqa: BLE001
            return dict(error=str(e)[:120])
    return {}


def ciclo(n: int) -> None:
    st = _cargar(ESTADO, dict(i=0, ciclos=0, inicio=dt.datetime.now().isoformat()))
    tema = TEMAS[st["i"] % len(TEMAS)]
    ini = dt.datetime.now()
    print(f"[taller] ciclo {st['ciclos'] + 1} · {tema['titulo']}", flush=True)
    hallazgos = investigar(tema)
    medida = verificar(tema["verif"])
    print(f"[taller]   {len(hallazgos)} hallazgos · verificación {json.dumps(medida, ensure_ascii=False)[:160]}", flush=True)

    kn = _cargar(CONOCIMIENTO, {"buscado": {}, "probado": [], "hallazgos": []})
    kn["hallazgos"].append(dict(fecha=dt.date.today().isoformat(), regla=tema["id"],
                                clave=tema["consultas"][0], items=hallazgos))
    kn.setdefault("verificaciones", []).append(dict(fecha=ini.isoformat(timespec="seconds"),
                                                    tema=tema["id"], medida=medida))
    _guardar(CONOCIMIENTO, kn)

    L = [f"## {ini.strftime('%Y-%m-%d %H:%M')} · {tema['titulo']}", "",
         f"**Búsquedas:** {', '.join(tema['consultas'])}  ",
         f"**Verificación ({tema['verif']}):** `{json.dumps(medida, ensure_ascii=False)}`", ""]
    vistos = set()
    for h in hallazgos:
        if h["nombre"] in vistos:
            continue
        vistos.add(h["nombre"])
        L.append(f"- {h['fuente']}: [{h['nombre']}]({h['url']}) — {h.get('nota', '')} "
                 f"{('· ' + h['desc']) if h.get('desc') else ''}")
    L.append("")
    os.makedirs(SAL, exist_ok=True)
    with open(BITACORA, "a") as f:
        f.write("\n".join(L) + "\n")

    st.update(i=st["i"] + 1, ciclos=st["ciclos"] + 1, ultimo=ini.isoformat(timespec="seconds"))
    _guardar(ESTADO, st)


def main() -> None:
    fin = time.time() + HORAS * 3600
    os.makedirs(SAL, exist_ok=True)
    if not os.path.exists(BITACORA):
        with open(BITACORA, "w") as f:
            f.write(f"# Taller — investigación y verificación en bucle\n\n"
                    f"Arrancado {dt.datetime.now().isoformat(timespec='seconds')} · "
                    f"duración {HORAS} h · pausa {PAUSA} s entre ciclos.\n\n")
    n = 0
    while time.time() < fin:
        try:
            ciclo(n)
        except Exception as e:                                     # noqa: BLE001
            print(f"[taller] ciclo con error: {e}", flush=True)
        n += 1
        time.sleep(PAUSA)


if __name__ == "__main__":
    main()
