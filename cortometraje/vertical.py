#!/usr/bin/env python3
"""9x16 con reencuadre por plano — el vertical no es un recorte al azar del centro.

Cada plano tiene su cara en un sitio distinto (Mara a la izquierda en `mara_medio`, el
barman a la derecha…). Recortar 9x16 desde el centro deja al personaje fuera de cuadro
la mitad de las veces. Aquí el centro del recorte sale de la caja de cara calibrada, se
limita a los bordes del cuadro y se cambia por corte (no se interpola: en un corte el
espectador no ve el salto, y barrer el encuadre sí se notaría).

Uso: python3 cortometraje/vertical.py salidas/TANDA1_v7.mp4
"""
from __future__ import annotations

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

W, H = 1280, 720
ANCHO_V = int(H * 9 / 16)          # 405


def _ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def planos(solo=None):
    import rodar2 as R
    ps = R.PLANOS if not solo else [R.PLANOS[i - 1] for i in solo]
    t, out = 0.0, []
    for p in ps:
        d = R.PLACAS.get(p["plato"], {})
        cara = d.get("cara")
        cx = (cara[0] + cara[2] / 2) if cara else W / 2
        x = int(max(0, min(W - ANCHO_V, cx - ANCHO_V / 2)))
        out.append((t, t + p["dur"], x))
        t += p["dur"]
    return out, t


def construir(video: str, destino: str, solo=None) -> str:
    cortes, dur = planos(solo)
    expr = f"{cortes[-1][2]}"
    for (_, fin, x) in reversed(cortes[:-1]):
        expr = f"if(lt(t,{fin:.3f}),{x},{expr})"
    vf = (f"crop={ANCHO_V}:{H}:x='{expr}':y=0,scale=1080:1920:flags=lanczos,"
          "format=yuv420p")
    subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-i", video,
                    "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "copy", "-movflags", "+faststart", destino], check=True)
    return destino


# ────────────────────────────────── 9x16 desde los fotogramas crudos
def desde_frames(sel, nombre: str, build: str | None = None) -> str:
    """Reencuadra 9x16 ANTES de quemar los subtítulos.

    Cortar el máster ya subtitulado parte el texto («¿Viste a mi hermano?» salía como
    «iste a mi hermano?»). Aquí se parte de los PNG sin rótulos del build, se recorta a
    9x16 con el centro de la cara y se quema el subtítulo a la medida del vertical
    (1080×1920, cuerpo 40, dos líneas), y al final se le pega el audio del máster.
    """
    import textwrap
    import rodar2 as R
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    R.BUILD = build or R.BUILD
    clips = []
    for i in sel:
        p = R.PLANOS[i - 1]
        d = R.PLACAS.get(p["plato"], {})
        cara = d.get("cara")
        cx = (cara[0] + cara[2] / 2) if cara else W / 2
        x = int(max(0, min(W - ANCHO_V, cx - ANCHO_V / 2)))
        cadena = []
        for j, (quien, texto, t, _propia) in enumerate(p["lineas"]):
            ini, fin = t, t + R._seg_por_texto(texto)
            txt = f"{R.BUILD}/vsub_{i}_{j}.txt"
            open(txt, "w", encoding="utf-8").write(
                textwrap.fill(texto, 24, break_long_words=False))
            cadena.append(
                "drawtext=textfile='" + txt + "':fontfile='" + R.FUENTE_T + "'"
                ":fontcolor=0xF6EFE2:fontsize=40:line_spacing=10"
                ":borderw=3:bordercolor=black@0.85:box=1:boxcolor=black@0.30:boxborderw=16"
                ":x=(w-text_w)/2:y=h-420"
                f":enable='between(t,{ini:.2f},{fin:.2f})'")
        vf = (f"crop={ANCHO_V}:{H}:{x}:0,scale=1080:1920:flags=lanczos,"
              + (",".join(cadena) + "," if cadena else "")
              + R.grado_ffmpeg())
        out = f"{R.BUILD}/v{i - 1:02d}.mp4"
        subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(R.FPS),
                        "-i", f"{R.BUILD}/f{i - 1:02d}/%05d.png", "-vf", vf,
                        "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                        "-pix_fmt", "yuv420p", out], check=True)
        clips.append(out)
        print(f"    · vertical plano {i} ({os.path.basename(p['plato'])}) x={x}")
    lista = f"{R.BUILD}/vlista.txt"
    open(lista, "w").write("".join(f"file '{c}'\n" for c in clips))
    mudo = f"{R.BUILD}/vmudo.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lista, "-c", "copy", mudo], check=True)
    destino = f"/home/user/salidas/{nombre}_9x16.mp4"
    master = f"/home/user/salidas/{nombre}.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", mudo, "-i", master,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", destino],
                   check=True)
    return destino


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--frames":
        nom = sys.argv[2] if len(sys.argv) > 2 else "TANDA1_v8"
        rg = sys.argv[3] if len(sys.argv) > 3 else "1-7"
        x, y = [int(v) for v in rg.split("-")]
        print("LISTO →", desde_frames(list(range(x, y + 1)), nom,
                                      build="/home/user/cortometraje/build2_t1_7"))
        raise SystemExit(0)
    src = sys.argv[1] if len(sys.argv) > 1 else f"/home/user/salidas/TANDA1_v8.mp4"
    dst = src.replace(".mp4", "_9x16.mp4")
    sel = None
    if len(sys.argv) > 2:
        a = sys.argv[2]
        if "-" in a:
            x, y = [int(v) for v in a.split("-")]
            sel = list(range(x, y + 1))
        else:
            sel = [int(v) for v in a.split(",")]
    print("cortes:", planos(sel))
    construir(src, dst, sel)
    print(f"LISTO → {dst} · {os.path.getsize(dst) / 1048576:.1f} MB")
