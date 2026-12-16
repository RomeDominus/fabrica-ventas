#!/usr/bin/env python3
"""
REPARADOR — el cerebro que mira el máster, encuentra lo que está mal y LO ARREGLA.

Hasta ahora el QA medía tres cosas que ya sabíamos buscar y el «cerebro» elegía entre dos
variantes. Eso no repara: confirma. Este programa cierra el círculo:

    autopsia  →  elige el mando que arregla cada defecto  →  vuelve a rodar SÓLO los planos
    afectados  →  mide otra vez  →  se queda el cambio si mejora, si no lo revierte

Los mandos viven en `cortometraje/parametros.json` y los lee el rodaje al arrancar
(`K_CAMARA`, `K_SIGMA`, `K_PARPADEO`, `K_ARANIAZO` en rodar2.py). Nada se toca a ojo: cada
cambio se justifica con una medida antes→después que queda en `qa/REGISTRO_MEJORAS.json`.

Uso:
    python3 qa/reparar.py salidas/TANDA1_v9.mp4 --planos=1-7        # sólo dictamina
    python3 qa/reparar.py salidas/TANDA1_v9.mp4 --planos=1-7 --aplicar
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "cortometraje"))

PARAMS = f"{RAIZ}/cortometraje/parametros.json"
AUTOPSIA = f"{RAIZ}/qa/AUTOPSIA.json"
REGISTRO = f"{RAIZ}/qa/REGISTRO_MEJORAS.json"

# ── tabla de reparación: defecto → mando, sentido y límites
# (campo, signo, factor, clave, mínimo, máximo, por qué)
REPARACIONES = [
    ("mov_medio", "bajo", 1.35, ("camara", "amplitud"), 0.4, 3.0,
     "plano casi muerto → más recorrido de cámara"),
    ("recorrido_rel", "bajo", 1.35, ("camara", "amplitud"), 0.4, 3.0,
     "el plano recorre poco → más recorrido de cámara"),
    ("parpadeo_luz", "alto", 0.55, ("grado", "parpadeo"), 0.0, 0.05,
     "parpadeo de luz → menos opacidad al fogonazo de película"),
    ("nitidez_vs_placa", "bajo", 0.72, ("foco", "sigma"), 0.7, 3.0,
     "plano blando → menos desenfoque por profundidad"),
    ("nitidez_cara_rel", "bajo", 0.72, ("foco", "sigma"), 0.7, 3.0,
     "cara blanda → menos desenfoque por profundidad"),
    ("foco", "alto", 0.85, ("foco", "sigma"), 0.7, 3.0,
     "foco que respira → menos desenfoque, la nitidez oscila menos"),
    ("desenfoque_excesivo_araniazo", "alto", 0.7, ("grado", "araniazo"), 0.0, 0.2,
     "arañazo demasiado visible"),
]

DEFECTOS_REPARABLES = {r[0] for r in REPARACIONES}


def _leer(path: str, defecto):
    try:
        return json.load(open(path))
    except Exception:
        return defecto


def _get(d: dict, ruta):
    for k in ruta:
        d = d.setdefault(k, {})
    return d


def cargar_params() -> dict:
    return _leer(PARAMS, {})


def guardar_params(p: dict) -> None:
    json.dump(p, open(PARAMS, "w"), ensure_ascii=False, indent=1)


def dictamen(autopsia: dict) -> dict:
    """Qué mando hay que mover, cuánto, y para qué planos."""
    cambios: dict = {}
    planos: set[int] = set()
    for pr in autopsia.get("problemas", []):
        campo = pr["campo"]
        if campo not in DEFECTOS_REPARABLES:
            continue
        if pr["plano"]:
            planos.add(int(pr["plano"]))
        for (c, sentido, factor, ruta, lo, hi, razon) in REPARACIONES:
            if c != campo:
                continue
            cambios.setdefault(ruta, dict(factor=factor, razon=razon, lo=lo, hi=hi,
                                          casos=[]))
            cambios[ruta]["casos"].append(
                dict(plano=pr["plano"], campo=campo, valor=pr["valor"], umbral=pr["umbral"]))
    return dict(cambios=cambios, planos=sorted(planos))


def aplicar(params: dict, cambios: dict) -> tuple[dict, list]:
    """Mueve los mandos y devuelve el antes→después de cada uno."""
    nuevo = json.loads(json.dumps(params))
    registro = []
    for ruta, info in cambios.items():
        nodo = _get(nuevo, list(ruta[:-1]))
        antes = float(nodo.get(ruta[-1], 1.0))
        despues = max(info["lo"], min(info["hi"], antes * info["factor"]))
        if abs(despues - antes) < 1e-6:
            continue
        nodo[ruta[-1]] = round(despues, 4)
        registro.append(dict(mando=".".join(ruta), antes=antes, despues=round(despues, 4),
                             porque=info["razon"],
                             casos=info["casos"][:6]))
    return nuevo, registro


def rodar_y_medir(nombre: str, planos: list[int]) -> dict:
    """Regraba los planos afectados, monta y vuelve a pasar la autopsia."""
    import importlib
    rango = f"{planos[0]}-{planos[-1]}" if len(planos) > 1 else str(planos[0])
    subprocess.run([sys.executable, "-u", f"{RAIZ}/cortometraje/rodar2.py",
                    "--planos", rango, "--nombre", nombre], check=True)
    subprocess.run([sys.executable, "-u", f"{RAIZ}/qa/autopsia.py",
                    f"{RAIZ}/salidas/{nombre}.mp4", f"--planos={rango}"], check=True)
    return _leer(AUTOPSIA, {})


def main() -> None:
    video = next((a for a in sys.argv[1:] if a.endswith(".mp4")),
                 f"{RAIZ}/salidas/TANDA1_v9.mp4")
    aplicar_cambios = "--aplicar" in sys.argv
    rango = None
    for a in sys.argv[1:]:
        if a.startswith("--planos="):
            r = a.split("=")[1]
            if "-" in r:
                x, y = r.split("-")
                rango = list(range(int(x), int(y) + 1))
            else:
                rango = [int(v) for v in r.split(",")]
    if not os.path.exists(AUTOPSIA):
        subprocess.run([sys.executable, "-u", f"{RAIZ}/qa/autopsia.py", video], check=True)
    a = _leer(AUTOPSIA, {})
    if a.get("video") and a["video"] not in video:
        subprocess.run([sys.executable, "-u", f"{RAIZ}/qa/autopsia.py", video], check=True)
        a = _leer(AUTOPSIA, {})
    d = dictamen(a)
    print(f"=== DICTAMEN sobre {os.path.basename(video)}")
    print(f"  defectos totales: {len(a.get('problemas', []))} · "
          f"reparables con mando: {sum(len(v['casos']) for v in d['cambios'].values())} · "
          f"planos afectados: {d['planos'] or 'ninguno'}")
    for ruta, info in d["cambios"].items():
        print(f"  · {'.'.join(ruta)} × {info['factor']} — {info['razon']} "
              f"({len(info['casos'])} casos)")
    if not d["cambios"]:
        print("  nada que reparar con los mandos actuales")
        return
    if not aplicar_cambios:
        print("\n(dictamen sin tocar nada; añade --aplicar para reparar y volver a medir)")
        return
    params = cargar_params()
    nuevo, registro = aplicar(params, d["cambios"])
    guardar_params(nuevo)
    print("\n=== MANDOS MOVIDOS")
    for r in registro:
        print(f"  {r['mando']}: {r['antes']} → {r['despues']}  ({r['porque']})")
    planos = d["planos"] or rango or list(range(1, 8))
    nombre = os.path.basename(video).replace(".mp4", "_reparado")
    antes_n = len(a.get("problemas", []))
    b = rodar_y_medir(nombre, planos)
    despues_n = len(b.get("problemas", []))
    print(f"\n=== RESULTADO: defectos {antes_n} → {despues_n} "
          f"({nombre}.mp4)")
    reg = _leer(REGISTRO, [])
    for r in registro:
        reg.append(dict(nombre=f"reparador: {r['mando']}", fecha="2026-12-16",
                        antes=r["antes"], despues=r["despues"],
                        delta=round(r["despues"] - r["antes"], 4),
                        unidad="valor del mando",
                        nota=f"{r['porque']} · defectos del máster {antes_n} → {despues_n} "
                             f"· casos: {[c['campo'] for c in r['casos']]}"))
    if despues_n > antes_n:
        guardar_params(params)          # no mejoró: se revierte
        reg.append(dict(nombre="reparador: reversión", fecha="2026-12-16",
                        antes=despues_n, despues=antes_n, delta=antes_n - despues_n,
                        unidad="defectos en el máster",
                        nota="el cambio empeoró la autopsia → se devuelven los mandos"))
        print("  el cambio EMPEORÓ: mandos revertidos")
    json.dump(reg, open(REGISTRO, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
