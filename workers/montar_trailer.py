#!/usr/bin/env python3
"""Tráiler de A-14 (≈70 s) montado SOLO con material real:
   - voz y música: pistas YA MEZCLADAS del máster final (cortes por subtítulo)
   - imagen: láminas originales 2560x1440 (recortadas de su marco negro)
   - rótulos quemados: texto exacto del SRT
Sin GPU, sin red, sin servicios externos. Todo CPU + ffmpeg.
"""
import json
import os
import subprocess
import sys
import textwrap

sys.path.insert(0, "/home/user/fabrica_ventas/workers")
from render_pieza import recortar_bordes  # misma función ya validada

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
MASTER = "/home/user/salidas/A14_EL_EVANGELIO_DE_LA_CARNE_VACIA_720p.mp4"
LAMINAS = "/home/user/build/canvas2"
OUT = "/home/user/build/trailer"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W = int(os.environ.get("ANCHO", 1280))
H = int(os.environ.get("ALTO", 720))
FPS = 24

# (inicio, fin, texto, lámina) — tiempos del SRT, voz del máster
BEATS = [
    (103.67, 109.26, "Toda historia de horror necesita, primero, recordar lo que fue amado.", "003"),
    (223.85, 227.67, "La luz lunar no bendice: disecciona.", "030"),
    (306.27, 312.75, "Estoy viva. Estoy limpia. Estoy aquí.", "045"),
    (257.16, 264.17, "Una corona de fuego frío sella su condena: ni el cielo la reclama, ni la tierra la descompone.", "058"),
    (571.15, 577.46, "Y mira fijamente a cámara durante la mordida. Te convierte en cómplice.", "072"),
    (661.32, 669.25, "Tú creías ser el observador seguro, detrás de la pantalla. Nunca lo fuiste.", "085"),
    (738.27, 750.08, "El ritual no murió en mil novecientos setenta y ocho. Salió a caminar entre nosotros.", "097"),
    (764.67, 771.75, "Nadie las vio. Nadie las llora. El expediente queda cerrado.", "105"),
]

PRE, POST = 0.25, 0.55  # aire antes/después de cada línea
FUENTE_PX = int(min(H * 0.043, W * 0.058))
ANCHO_TXT = max(18, int(0.90 * W / (0.58 * FUENTE_PX)))


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print("FALLO:", " ".join(cmd)[:400])
        print((r.stderr or "")[-1200:])
        raise SystemExit(1)
    return r


def txt_file(path, texto):
    with open(path, "w", encoding="utf-8") as f:
        f.write(texto)
    return path


def clip_beat(i, a0, a1, texto, lam):
    dur = round(a1 - a0, 3)
    src = recortar_bordes(os.path.join(LAMINAS, f"{lam}.jpg"))
    cap = txt_file(f"{OUT}/cap{i}_{W}.txt", textwrap.fill(texto, ANCHO_TXT))
    out = f"{OUT}/beat{i}.mp4"
    # capa nítida: deriva lenta dentro del encuadre + encoge a 0.93 del alto
    nitida = (
        f"[0:v]crop=w='iw/1.06':h='ih/1.06':x='(iw-ow)/2+14*sin(t/4.2)':"
        f"y='(ih-oh)/2+10*cos(t/5.1)',scale=-2:{int(H*0.93)}[fg]"
    )
    fondo = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
             f"gblur=sigma=32,eq=brightness=-0.07:saturation=0.8[bg]")
    vf = (
        f"{fondo};{nitida};[bg][fg]overlay=(W-w)/2:(H-h)/2,"
        f"noise=alls=6:allf=t+u,vignette=PI/4.6,"
        f"drawtext=textfile='{cap}':fontfile='{FONT}':fontcolor=white:fontsize={FUENTE_PX}:"
        f"borderw=2:bordercolor=black@0.85:line_spacing=6:"
        f"x=(w-text_w)/2:y=h-text_h-{int(H*0.07)},"
        f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(dur-0.45,0):.2f}:d=0.45,"
        f"format=yuv420p[v]"
    )
    af = f"afade=t=in:st=0:d=0.18,afade=t=out:st={max(dur-0.45,0):.2f}:d=0.45,aresample=48000"
    sh([FF, "-y", "-loop", "1", "-t", f"{dur}", "-i", src,
        "-ss", f"{a0:.3f}", "-t", f"{dur}", "-i", MASTER,
        "-filter_complex", vf, "-map", "[v]", "-map", "1:a:0",
        "-af", af, "-t", f"{dur}", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", out])
    print(f"  beat {i}: {dur:5.2f}s  {texto[:48]}")
    return out


def clip_titulo(i, lineas, dur, fuente_audio=(760.0, 766.0)):
    cap = txt_file(f"{OUT}/tit{i}_{W}.txt", "\n".join(lineas))
    out = f"{OUT}/titulo{i}.mp4"
    vf = (f"drawtext=textfile='{cap}':fontfile='{FONT}':fontcolor=white:fontsize={int(min(H*0.075, W*0.105))}:"
          f"line_spacing=14:x=(w-text_w)/2:y=(h-text_h)/2,"
          f"noise=alls=4:allf=t+u,vignette=PI/5,"
          f"fade=t=in:st=0:d=0.6,fade=t=out:st={dur-0.8:.2f}:d=0.8,format=yuv420p[v]")
    a0, a1 = fuente_audio
    sh([FF, "-y", "-f", "lavfi", "-i", f"color=c=0x08090b:s={W}x{H}:r={FPS}",
        "-ss", f"{a0:.3f}", "-t", f"{dur}", "-i", MASTER,
        "-filter_complex", vf, "-map", "[v]", "-map", "1:a:0",
        "-af", f"volume=0.9,afade=t=in:st=0:d=0.6,afade=t=out:st={dur-0.8:.2f}:d=0.8,aresample=48000",
        "-t", f"{dur}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", out])
    print(f"  título {i}: {dur}s")
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    piezas = []
    print("montando beats…")
    piezas.append(clip_titulo(0, ["EXPEDIENTE A-14", "archivo sin firmar · 1978"], 4.0,
                              fuente_audio=(55.0, 59.0)))
    for i, (a, b, texto, lam) in enumerate(BEATS, start=1):
        piezas.append(clip_beat(i, a - PRE, b + POST, texto, lam))
    piezas.append(clip_titulo(9, ["EL EVANGELIO", "DE LA CARNE VACÍA", "", "13:05 · prohibido dormir"], 7.0,
                              fuente_audio=(762.0, 769.0)))

    lista = f"{OUT}/lista.txt"
    with open(lista, "w") as f:
        for p in piezas:
            f.write(f"file '{p}'\n")
    final = os.environ.get("SALIDA", "/home/user/salidas/A14_TRAILER_720p.mp4")
    sh([FF, "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy",
        "-movflags", "+faststart", final])
    info = subprocess.run([FF, "-hide_banner", "-i", final], capture_output=True, text=True).stderr
    dur = [l for l in info.splitlines() if "Duration" in l]
    sz = os.path.getsize(final)
    print(f"\nOK {final}  {sz/1048576:.2f} MB  {dur[0].strip() if dur else ''}")
    json.dump({"archivo": final, "bytes": sz, "beats": len(BEATS)}, open(f"{OUT}/resumen.json", "w"), indent=1)


if __name__ == "__main__":
    main()
