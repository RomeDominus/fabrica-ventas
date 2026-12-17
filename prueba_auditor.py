#!/usr/bin/env python3
"""PRUEBA DEL AUDITOR · se rompen tres piezas a propósito y el auditor tiene que verlas.

Una puerta de calidad que nunca ha fallado no es una puerta: es un adorno. Este archivo
fabrica tres defectos que ya han ocurrido de verdad en el taller y comprueba que
`fresas/auditar.py` los caza **y devuelve código 1** (lo que corta una publicación).

Los tres defectos, con su precedente:
  1. silencio en medio de la pieza — la música de 12,5 s no cubría las piezas largas
  2. exportación al formato equivocado — 9:16 con nombre de 1:1
  3. audio 8 dB arriba — el lazo de normalización que se rendía ante el techo

Uso:  python3 fresas/prueba_auditor.py        (sale 0 si la prueba pasa)
"""
from __future__ import annotations

import os
import subprocess
import sys

import imageio_ffmpeg

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = f"{RAIZ}/salidas/fresas/FRESAS_pov_congelador_18s_9x16.mp4"
TMP = "/tmp/prueba_auditor"
AUDITOR = f"{RAIZ}/fresas/auditar.py"

# (archivo, filtro de audio o None, motivo que el auditor tiene que imprimir)
CASOS = [
    ("prueba_silencio_9x16.mp4", "volume=enable='between(t,5,11)':volume=0",
     "silencio de"),
    ("prueba_aspecto_1x1.mp4", None, "resolución"),
    ("prueba_pico_9x16.mp4", "volume=8dB", "pico"),
]


def ff() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def romper(nombre: str, filtro: str | None) -> str:
    destino = f"{TMP}/{nombre}"
    orden = [ff(), "-v", "error", "-y", "-i", SRC, "-c:v", "copy"]
    if filtro:
        orden += ["-af", filtro, "-c:a", "aac", "-b:a", "192k"]
    else:
        orden += ["-c", "copy"]
    subprocess.run(orden + [destino], check=True)
    return destino


def main() -> None:
    if not os.path.exists(SRC):
        print(f"falta el máster de referencia: {SRC}")
        sys.exit(2)
    os.makedirs(TMP, exist_ok=True)
    rutas = [romper(n, f) for n, f, _ in CASOS]
    r = subprocess.run([sys.executable, AUDITOR, *sum([["--archivo", p] for p in rutas], []),
                        "--json", f"{TMP}/resultado.json"],
                       capture_output=True, text=True)
    salida = r.stdout + r.stderr
    bien = True
    for (nombre, _, motivo) in CASOS:
        # el auditor imprime el nombre sin extensión: se busca la raíz
        raiz = os.path.splitext(nombre)[0]
        linea = next((l for l in salida.splitlines() if raiz in l and "FAIL" in l), "")
        visto = motivo in salida
        ok = bool(linea) and visto
        bien &= ok
        print(f"  {'✓' if ok else '✗'} {nombre}: {'FAIL detectado' if linea else 'NO se detectó'}"
              f" · motivo «{motivo}» {'presente' if visto else 'AUSENTE'}")
    ok_salida = r.returncode == 1
    bien &= ok_salida
    print(f"  {'✓' if ok_salida else '✗'} código de salida {r.returncode} "
          f"(se espera 1 para que corte la publicación)")
    print("PRUEBA DEL AUDITOR:", "PASA" if bien else "FALLA")
    sys.exit(0 if bien else 1)


if __name__ == "__main__":
    main()
