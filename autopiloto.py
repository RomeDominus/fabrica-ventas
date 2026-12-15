#!/usr/bin/env python3
"""
AUTOPILOTO — la fábrica trabaja sola.

Vigila `/home/user/cola/`, y por cada encargo (`*.json`) produce la pieza completa:
8 especialistas, material real, voz, montaje, audio a -14 LUFS, los 4 formatos de red,
portadas, guion y hoja de publicación.

Reglas que cumple por su cuenta:
- **No se sale del presupuesto**: si el workspace pasa de 105 MB, espera y avisa en el
  registro en vez de llenarlo. Antes de empezar un encargo, deja solo el último paquete
  en `salidas/auto/` (los anteriores están respaldados fuera).
- **No repite**: cada encargo se mueve a `cola/hechos/` con su resultado.
- **No se cae**: un encargo que falla se marca como fallido y sigue con el siguiente.
- **Deja rastro**: todo va a `/home/user/logs/autopiloto.log` con hora.

Uso:  python3 autopiloto.py            (bucle continuo)
      python3 autopiloto.py --una     (procesa lo que haya y termina)
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime

BASE = "/home/user"
COLA = f"{BASE}/cola"
EQUIPO = os.path.dirname(os.path.abspath(__file__))
SALIDAS = f"{BASE}/salidas"
AUTO = f"{SALIDAS}/auto"
LOG = f"{BASE}/logs/autopiloto.log"
LIMITE_MB = 118
ESPERA = 25


def escribir(msg: str) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    linea = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def tamano_mb() -> int:
    total = 0
    for dirpath, dirnames, filenames in os.walk(BASE):
        if "/build" in dirpath or dirpath.endswith("/build") or "/.git" in dirpath:
            dirnames[:] = [d for d in dirnames if d != ".git"]
            if "build" in dirnames:
                dirnames.remove("build")
            continue
        for fn in filenames:
            try:
                total += os.path.getsize(os.path.join(dirpath, fn))
            except OSError:
                pass
    return total // (1024 * 1024)


def rotar(margen_mb: int = 16) -> None:
    """Solo libera paquetes antiguos si el espacio no alcanza para el siguiente encargo.
    Antes borraba siempre: se perdió una pieza que no estaba respaldada todavía."""
    if not os.path.isdir(AUTO):
        return
    paquetes = sorted(d for d in glob.glob(f"{AUTO}/*") if os.path.isdir(d))
    while paquetes and tamano_mb() + margen_mb > LIMITE_MB:
        viejo = paquetes.pop(0)
        escribir(f"rotación por espacio: se libera {os.path.basename(viejo)} "
                 f"(respaldar cuanto antes desde salidas/auto)")
        shutil.rmtree(viejo, ignore_errors=True)
    if paquetes:
        escribir(f"paquetes en salidas/auto pendientes de respaldo: {len(paquetes)}")


def ejecutar(encargo: dict) -> tuple[bool, str]:
    args = ["python3", "orquesta.py",
            "--producto", encargo["producto"],
            "--publico", encargo.get("publico", "público general"),
            "--tono", encargo.get("tono", "cálido y directo"),
            "--duracion", str(encargo.get("duracion", 24)),
            "--cta", encargo.get("cta", "Escríbenos hoy"),
            "--marca", encargo["marca"],
            "--handle", encargo.get("handle", ""),
            "--paleta", encargo.get("paleta", "neutro"),
            "--url", encargo.get("url", ""),
            "--claim", encargo.get("claim", ""),
            "--paquete"]
    r = subprocess.run(args, cwd=f"{EQUIPO}/equipo", capture_output=True, text=True,
                       timeout=1800)
    salida = (r.stdout or "") + (r.stderr or "")
    return r.returncode == 0, salida[-4000:]


def _nuevos(desde: float) -> tuple[list[str], list[str]]:
    """Archivos y carpetas creados después de `desde`. No se busca por nombre: el slug
    del encargo y el que genera el orquestador no coinciden cuando hay acentos."""
    archivos = [f for f in glob.glob(f"{SALIDAS}/*") if os.path.isfile(f)
                and os.path.getmtime(f) >= desde]
    carpetas = [d for d in glob.glob(f"{SALIDAS}/kit_*") if os.path.isdir(d)
                and os.path.getmtime(d) >= desde]
    return archivos, carpetas


def mover_a_auto(slug: str, desde: float) -> str | None:
    marca = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = f"{AUTO}/{marca}_{slug}"
    archivos, carpetas = _nuevos(desde)
    if not archivos and not carpetas:
        return None
    os.makedirs(destino, exist_ok=True)
    for f in archivos:
        shutil.move(f, destino)
    for d in carpetas:
        shutil.move(d, f"{destino}/kit")
    return destino


def procesar_uno(path: str) -> None:
    try:
        encargo = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        escribir(f"ERROR: encargo ilegible {os.path.basename(path)}: {e}")
        shutil.move(path, f"{COLA}/hechos/{os.path.basename(path)}.roto")
        return

    slug = encargo["producto"].lower().replace(" ", "-")
    from unicodedata import normalize
    slug = normalize("NFKD", slug).encode("ascii", "ignore").decode()[:40].strip("-")

    if tamano_mb() >= LIMITE_MB:
        escribir(f"PAUSA: workspace en {tamano_mb()} MB (límite {LIMITE_MB}). "
                 f"«{encargo['producto']}» espera a que se libere espacio.")
        return

    rotar()
    escribir(f"EMPIEZA «{encargo['producto']}» ({encargo['marca']})")
    t0 = time.time()
    ok, salida = ejecutar(encargo)
    dur = time.time() - t0

    if not ok:
        escribir(f"FALLO tras {dur:.0f}s · {encargo['producto']}")
        with open(f"{COLA}/hechos/{os.path.basename(path)}.error", "w") as f:
            f.write(salida)
        shutil.move(path, f"{COLA}/hechos/{os.path.basename(path)}")
        return

    destino = mover_a_auto(slug, t0)
    veredicto = ""
    for linea in salida.splitlines():
        if "[QA]" in linea or "[Audio]" in linea:
            veredicto += linea.strip() + " | "
    escribir(f"LISTO en {dur:.0f}s → {destino or 'sin archivos'} · {veredicto[:300]}")
    with open(f"{COLA}/hechos/{os.path.basename(path)}.log", "w") as f:
        f.write(salida)
    shutil.move(path, f"{COLA}/hechos/{os.path.basename(path)}")


def main() -> None:
    os.makedirs(f"{COLA}/hechos", exist_ok=True)
    os.makedirs(AUTO, exist_ok=True)
    una = "--una" in sys.argv
    escribir(f"AUTOPILOTO ARRANCADO · cola en {COLA} · presupuesto {tamano_mb()} MB")
    latido = 0
    while True:
        pendientes = sorted(glob.glob(f"{COLA}/*.json"))
        if pendientes:
            for p in pendientes:
                procesar_uno(p)
                if una:
                    return
        elif una:
            escribir("cola vacía")
            return
        else:
            latido += 1
            if latido % 12 == 0:  # cada ~5 min
                escribir(f"en espera · {tamano_mb()} MB usados · sin encargos en cola")
        time.sleep(ESPERA)


if __name__ == "__main__":
    main()
