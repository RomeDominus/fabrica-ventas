#!/usr/bin/env python3
"""
ensamblar.py — Del bucket al corto, con oficio de postproducción.

Toma los cuadros renderizados de Supabase Storage y produce:
  · master_1080p.mp4   → H.264 High, 1920×1080, 24 fps, yuv420p (el estándar universal)
  · master_1080p.webm  → VP9 (para web/Chrome)
  · preview.gif        → para verlo en cualquier sitio

Cadencia: stop-motion real. Cada cuadro se repite TPB veces (por defecto 3 =
"on sixes" en una línea de 24 fps), así 120 cuadros únicos = 60 s.

Uso:
  python3 ensamblar.py --escenas 1-8 --tpb 3 --salida ../salidas
"""
import argparse
import io
import os
import subprocess
import tempfile

import requests

SB = os.environ.get("SUPABASE_URL", "https://kxmmxatmbruutheyuelm.supabase.co")
KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
BUCKET = os.environ.get("BUCKET", "cuadros")


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001
        return "ffmpeg"


def descargar(escenas, destino):
    H = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}
    total = 0
    for e in escenas:
        r = requests.get(
            f"{SB}/rest/v1/fotogramas?select=cuadro,url_imagen&escena=eq.{e}"
            f"&estado=eq.listo&order=cuadro", headers=H, timeout=60)
        for fila in r.json():
            data = requests.get(fila["url_imagen"], timeout=120).content
            n = f"e{e:02d}_c{fila['cuadro']:03d}.png"
            open(os.path.join(destino, n), "wb").write(data)
            total += 1
    return total


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--escenas", default="1-8")
    ap.add_argument("--tpb", type=int, default=3, help="frames por cuadro (3 = on sixes)")
    ap.add_argument("--salida", default="../salidas")
    ap.add_argument("--fps", type=int, default=24)
    a = ap.parse_args()

    ini, fin = (int(x) for x in a.escenas.split("-"))
    escenas = list(range(ini, fin + 1))
    os.makedirs(a.salida, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        n = descargar(escenas, tmp)
        print(f"descargados {n} cuadros de escenas {escenas[0]}–{escenas[-1]}")
        entrada = os.path.join(tmp, "e%02d_c%03d.png")
        # nombre ordenado: escena primero, cuadro después → secuencia correcta
        patron = "e%02d_c%03d.png"

        # 1) master 1080p H.264
        master = os.path.join(a.salida, "master_1080p.mp4")
        filtro = (
            "scale=1920:1080:flags=lanczos:force_original_aspect_ratio=increase,"
            "crop=1920:1080,"
            "noise=alls=5:allf=t+u,"
            "vignette=PI/6,"
            "format=yuv420p"
        )
        cmd = [ffmpeg(), "-y", "-loglevel", "error",
               "-framerate", str(a.fps / a.tpb), "-i", os.path.join(tmp, patron),
               "-vf", filtro, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
               "-profile:v", "high", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", "-r", str(a.fps), master]
        subprocess.run(cmd, check=True)
        print("master →", master, os.path.getsize(master) // 1024, "KB")

        # 2) VP9 para web
        try:
            webm = os.path.join(a.salida, "master_1080p.webm")
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", master,
                            "-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0",
                            "-row-mt", "1", webm], check=True)
            print("webm   →", webm)
        except Exception as e:  # noqa: BLE001
            print("webm: no disponible en este ffmpeg", e)

        # 3) GIF de previsualización
        try:
            gif = os.path.join(a.salida, "preview.gif")
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", master,
                            "-vf", "fps=8,scale=480:-1:flags=lanczos,"
                                   "split[a][b];[a]palettegen=max_colors=96[p];"
                                   "[b][p]paletteuse=dither=bayer", gif], check=True)
            print("gif    →", gif)
        except Exception as e:  # noqa: BLE001
            print("gif: no disponible", e)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
