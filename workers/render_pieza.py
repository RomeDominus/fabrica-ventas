#!/usr/bin/env python3
"""Renderiza UNA pieza de la entrega a partir del manifiesto.

Diseñado para correr dentro de un job de GitHub Actions (4 vCPU / 16 GB).
El paralelismo lo da el workflow: 20 jobs, un manifiesto, cero coordinación.

La imagen puede ser:
  · una ruta local           "assets/lamina-01.jpg"
  · una URL pública          "https://.../lamina-01.jpg"   ← recomendado:
    el material vive en Supabase y el repo público solo lleva código.

Uso:  python3 workers/render_pieza.py --manifiesto entrega.json --id pieza-03
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

SALIDA = "salida"

FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]


def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:                                   # entorno sin ffmpeg del sistema
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        sys.exit("ffmpeg no disponible")


def fuente() -> str | None:
    for f in FUENTES:
        if os.path.exists(f):
            return f
    return None


def traer(imagen: str, temporal: str) -> str | None:
    """Devuelve una ruta local para la imagen, descargándola si es una URL."""
    if not imagen:
        return None
    if imagen.startswith(("http://", "https://")):
        destino = os.path.join(temporal, os.path.basename(imagen.split("?")[0]) or "img.jpg")
        try:
            urllib.request.urlretrieve(imagen, destino)
            return destino if os.path.getsize(destino) > 1024 else None
        except Exception as e:
            print(f"AVISO: no se pudo descargar {imagen}: {e}", flush=True)
            return None
    return imagen if os.path.exists(imagen) else None


def correr(cmd: list[str]) -> None:
    print("»", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def _escapar(texto: str) -> str:
    """drawtext es frágil: se escapan los caracteres con significado."""
    for a, b in (("\\", r"\\\\"), (":", r"\:"), ("'", ""), ('"', ""),
                 ("%", r"\%"), (",", r"\,"), ("[", "("), ("]", ")")):
        texto = texto.replace(a, b)
    return texto.strip()


def _cadena_calidad(semilla: int) -> str:
    """Grano, viñeta y contraste: quita el aspecto de 'imagen pegada'."""
    return (f"noise=alls=5:allf=t+u,vignette=PI/{4 + (semilla % 3)},"
            f"eq=contrast=1.05:saturation=0.96:brightness=-0.01,format=yuv420p")


def render(pieza: dict, temporal: str) -> str:
    os.makedirs(SALIDA, exist_ok=True)
    destino = os.path.join(SALIDA, f"{pieza['id']}.mp4")
    W, H = pieza.get("resolucion", [1280, 720])
    dur = float(pieza.get("duracion_s", 5))
    fps = 24
    img = traer(pieza.get("imagen", ""), temporal)
    if img:
        img = recortar_bordes(img)
    semilla = int(hashlib.md5(pieza["id"].encode()).hexdigest(), 16)
    entra = semilla % 2 == 0
    z = "min(zoom+0.0009,1.16)" if entra else "if(eq(on,1),1.16,max(zoom-0.0009,1.0))"

    texto = _escapar(pieza.get("texto", ""))
    credito = _escapar(pieza.get("credito", ""))
    f = fuente()
    fa = f":fontfile='{f}'" if f else ""
    textos = ""
    if texto:
        textos += (f",drawtext=text='{texto}'{fa}:fontcolor=white:fontsize={int(H*0.055)}:"
                   f"x=(w-text_w)/2:y=h*0.80:box=1:boxcolor=black@0.5:boxborderw=18:"
                   f"shadowcolor=black@0.6:shadowx=2:shadowy=2")
    if credito:
        textos += (f",drawtext=text='{credito}'{fa}:fontcolor=white@0.75:"
                   f"fontsize={int(H*0.026)}:x=(w-text_w)/2:y=h*0.88")

    audio = pieza.get("audio")
    extra_audio = ["-i", audio, "-map", "1:a", "-shortest", "-c:a", "aac", "-b:a", "160k"] \
        if audio and os.path.exists(audio) else []

    if img:
        # ¿la imagen ya llena el encuadre? (margen del 8 %)
        r_img = _ratio(img)
        r_obj = W / H
        desajuste = abs(r_img - r_obj) / r_obj

        if desajuste <= 0.08:
            # mismo formato: relleno + Ken Burns directo
            vf = (f"scale={int(W*1.2)}:{int(H*1.2)}:force_original_aspect_ratio=increase,"
                  f"crop={int(W*1.2)}:{int(H*1.2)},"
                  f"zoompan=z='{z}':d={int(dur*fps)}:s={W}x{H}:fps={fps},"
                  + _cadena_calidad(semilla) + textos)
            cmd = [ffmpeg(), "-y", "-loop", "1", "-framerate", str(fps), "-t", str(dur),
                   "-i", img]
            if extra_audio:
                cmd += ["-loop", "1", "-framerate", str(fps), "-t", str(dur), "-i", img]
            cmd += ["-vf", vf]
        else:
            # formato distinto (lámina vertical en pieza horizontal o al revés):
            # fondo desenfocado que rellena + lámina nítida centrada.
            # Es el tratamiento estándar de broadcast, no un parche.
            fc = (
                f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H},gblur=sigma=30,eq=brightness=-0.02:saturation=0.92[bg];"
                f"[1:v]scale=w='if(gt(a,{W}/{H}),{int(W*0.94)},-2)':"
                f"h='if(gt(a,{W}/{H}),-2,{int(H*0.96)})',setsar=1[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2:format=auto[comp];"
                f"[comp]zoompan=z='{z}':d={int(dur*fps)}:s={W}x{H}:fps={fps},"
                + _cadena_calidad(semilla) + textos + "[v]"
            )
            cmd = [ffmpeg(), "-y",
                   "-loop", "1", "-framerate", str(fps), "-t", str(dur), "-i", img,
                   "-loop", "1", "-framerate", str(fps), "-t", str(dur), "-i", img,
                   "-filter_complex", fc, "-map", "[v]"]
            extra_audio = ["-map", "2:a", "-shortest", "-c:a", "aac", "-b:a", "160k"] \
                if audio and os.path.exists(audio) else []
    else:
        # Relleno de emergencia: degradado radial oscuro con deriva lenta.
        r0, g0, b0 = 8 + semilla % 24, 10 + (semilla >> 3) % 26, 18 + (semilla >> 6) % 40
        vf = ("geq="
              f"r='{r0}+40*(1-hypot(X-W/2,Y-H/2)/(W/2))+12*sin(2*PI*T/9)':"
              f"g='{g0}+34*(1-hypot(X-W/2,Y-H/2)/(W/2))+10*sin(2*PI*T/7+1)':"
              f"b='{b0}+52*(1-hypot(X-W/2,Y-H/2)/(W/2))+14*sin(2*PI*T/11+2)',"
              + _cadena_calidad(semilla) + textos)
        cmd = [ffmpeg(), "-y", "-f", "lavfi", "-i",
               f"color=c=black:s={W}x{H}:d={dur}:r={fps}", "-vf", vf]

    cmd += extra_audio
    cmd += ["-t", str(dur), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-g", "48", "-pix_fmt", "yuv420p", "-movflags", "+faststart", destino]
    correr(cmd)
    return destino


def recortar_bordes(ruta: str, umbral: int = 24) -> str:
    """Quita el marco negro que traen las láminas (lienzo 2560×1440 con la
    ilustración centrada). Sin esto, al recortar a 16:9 quedan barras negras."""
    try:
        from PIL import Image
        with Image.open(ruta) as im:
            im = im.convert("L")
            w, h = im.size
            px = im.load()
            def col(x): return max(px[x, y] for y in range(0, h, 23)) <= umbral
            def fil(y): return max(px[x, y] for x in range(0, w, 23)) <= umbral
            i = 0
            while i < w // 3 and col(i):
                i += 1
            j = w - 1
            while j > w * 2 // 3 and col(j):
                j -= 1
            k = 0
            while k < h // 3 and fil(k):
                k += 1
            l = h - 1
            while l > h * 2 // 3 and fil(l):
                l -= 1
            if (j - i) < w * 0.2 or (l - k) < h * 0.2:      # detección poco fiable
                return ruta
            if i == 0 and j == w - 1 and k == 0 and l == h - 1:
                return ruta                                  # no había bordes
            salida = ruta.rsplit(".", 1)[0] + "_recortada.png"
            with Image.open(ruta) as orig:
                orig.crop((i, k, j + 1, l + 1)).save(salida)
            print(f"bordes negros recortados: {w}x{h} → {j+1-i}x{l+1-k}", flush=True)
            return salida
    except Exception as e:
        print(f"AVISO: no se pudo recortar bordes: {e}", flush=True)
        return ruta


def _ratio(ruta: str) -> float:
    """Ratio ancho/alto de la imagen, leyendo solo la cabecera."""
    try:
        from PIL import Image
        with Image.open(ruta) as im:
            return im.size[0] / im.size[1]
    except Exception:
        return 16 / 9


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifiesto", default="entrega.json")
    ap.add_argument("--id")
    ap.add_argument("--listar", action="store_true")
    a = ap.parse_args()

    with open(a.manifiesto, encoding="utf-8") as f:
        man = json.load(f)
    piezas = man["piezas"]

    if a.listar:
        print(json.dumps([p["id"] for p in piezas]))
        return
    if not a.id:
        sys.exit("--id es obligatorio salvo con --listar")

    pieza = next((p for p in piezas if p["id"] == a.id), None)
    if not pieza:
        sys.exit(f"pieza {a.id} no está en el manifiesto")

    with tempfile.TemporaryDirectory() as tmp:
        salida = render(pieza, tmp)

    tam = os.path.getsize(salida)
    print(f"OK {salida} ({tam/1024:.0f} KB)")
    with open(os.path.join(SALIDA, f"{pieza['id']}.json"), "w", encoding="utf-8") as f:
        json.dump({"id": pieza["id"], "archivo": salida, "bytes": tam,
                   "imagen": pieza.get("imagen", "generado"),
                   "duracion_s": pieza.get("duracion_s", 5)}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
