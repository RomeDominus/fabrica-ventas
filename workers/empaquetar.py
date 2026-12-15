"""
EMPAQUETADO PROFESIONAL — un vídeo no se entrega cuando está renderizado, se entrega
cuando el cliente puede publicarlo en todas partes sin tocar nada.

Hace tres cosas:
1. `exportar_formatos()`: saca la misma pieza en los formatos que de verdad usan las redes
   (Reel/Short/TikTok 9:16, feed 4:5, cuadrado 1:1, YouTube 16:9). Cuando el destino es más
   ancho que el original (vertical → YouTube) NO se recorta: fondo desenfocado + vídeo centrado.
2. `escribir_kit()`: metadatos listos para pegar — título, descripción, etiquetas y hashtags
   para YouTube, y el pie de publicación para TikTok/Instagram.
3. `miniatura`: la portada del vídeo de YouTube (1280×720 con titular real).
"""
from __future__ import annotations

import json
import os
import subprocess

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()

# Los formatos que de verdad se usan hoy. 9:16 es el rey (Reels, Shorts, TikTok),
# 4:5 domina el feed de Instagram, 1:1 sigue sirviendo para anuncios y 16:9 es YouTube.
FORMATOS = {
    "vertical_9x16": (1080, 1920),
    "feed_4x5": (1080, 1350),
    "cuadrado_1x1": (1080, 1080),
    "youtube_16x9": (1920, 1080),
}


def _sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-600:])
    return r


def _filtro(W: int, H: int, w0: int, h0: int) -> str:
    """Si el destino es más ancho que el original, se rellena con el propio vídeo
    desenfocado (nada de bandas negras). Si es igual o más estrecho, recorte centrado."""
    # Relleno desenfocado solo cuando el destino es MUY distinto (vertical → 16:9, 3,2x).
    # Para 4:5 y 1:1 se recorta el alto del vertical: sobra imagen y se ve mejor sin bandas.
    proporcion = (W / H) / (w0 / h0)
    # Relleno desenfocado también cuando el destino es mucho MÁS ESTRECHO que el original
    # (16:9 → 9:16/4:5/1:1). Recortar ahí se come a los personajes de los lados: en una
    # película de diálogo eso destruye la escena. Mejor el vídeo entero sobre fondo borroso.
    if proporcion > 2.0 or proporcion < 0.75:
        return (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"gblur=sigma=32,eq=brightness=-0.08[b];"
                f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease[f];"
                f"[b][f]overlay=(W-w)/2:(H-h)/2")
    return (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},format=yuv420p")


def exportar_formatos(src: str, carpeta: str, *, crf: int = 25, fps: int = 30,
                      formatos: dict | None = None) -> list[dict]:
    from qa_pre import medir
    os.makedirs(carpeta, exist_ok=True)
    info = medir(src)
    w0, h0 = info["ancho"] or 1080, info["alto"] or 1920
    hechos = []
    for nombre, (W, H) in (formatos or FORMATOS).items():
        if (W, H) == (w0, h0):
            continue
        dst = os.path.join(carpeta, f"{os.path.splitext(os.path.basename(src))[0]}_{nombre}.mp4")
        _sh([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", src,
             "-filter_complex", _filtro(W, H, w0, h0),
             "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
             "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
             "-movflags", "+faststart", dst])
        m = medir(dst)
        hechos.append({"formato": nombre, "archivo": dst, "ancho": m["ancho"],
                       "alto": m["alto"], "segundos": m["duracion"],
                       "bytes": os.path.getsize(dst)})
        print(f"    · {nombre:<15} {m['ancho']}x{m['alto']} · {os.path.getsize(dst) / 1048576:.1f} MB")
    return hechos


def portada(diseno_mod, marca: dict, titular: str, sub: str, destino: str,
            W: int = 1080, H: int = 1920) -> str:
    """Portada fija 9:16 (miniatura de Reels/TikTok/Shorts), sacada de la tarjeta de título."""
    import os, tempfile
    tmp = tempfile.mkdtemp()
    seg = diseno_mod.tarjeta_titulo(marca, titular, sub, 1.0, W, H, 30, tmp, idx=1)
    _sh([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", seg, "-frames:v", "1",
         "-q:v", "3", destino])
    return destino


def _hashtags(producto: str, publico: str) -> list[str]:
    base = ["#CostaRica", "#Guanacaste", "#Liberia"]
    palabras = [p.strip(".,").lower().replace(" ", "") for p in (producto or "").split() if len(p) > 4]
    extra = [f"#{p}" for p in palabras[:3]]
    vistos, fuera = set(), []
    for h in base + extra:
        if h.lower() not in vistos:      # "#Liberia" y "#liberia" son el mismo
            vistos.add(h.lower()); fuera.append(h)
    return fuera


def escribir_kit(carpeta: str, *, marca: dict, producto: str, publico: str, titular: str,
                 lineas: list[str], cta: str, formatos: list[dict], tira_qa: str | None,
                 creditos: str, mini: str | None, cues: list | None = None,
                 portada_9x16: str | None = None, guion_titulo: str = "") -> dict:
    os.makedirs(carpeta, exist_ok=True)
    etiquetas = _hashtags(producto, publico)
    cuerpo = "\n".join(lineas)
    yt_titulo = (titular or producto).strip()[:70]
    yt_desc = (f"{cuerpo}\n\n{cta}.\n\n{marca['nombre']} · {marca.get('handle','')}\n"
               f"{('Web: ' + marca['url']) if marca.get('url') else ''}\n\n" + " ".join(etiquetas))
    kit = {
        "cliente": marca["nombre"],
        "producto": producto,
        "publico": publico,
        "titular": titular,
        "formatos": formatos,
        "youtube": {"titulo": yt_titulo,
                    "descripcion": yt_desc.strip(),
                    "etiquetas": [e.lstrip("#") for e in etiquetas] + [producto],
                    "miniatura": mini},
        "tiktok_reels": {"pie": f"{titular} {cta} {marca.get('handle','')} {' '.join(etiquetas)}".strip(),
                         "hashtags": etiquetas},
        "portada_9x16": portada_9x16,
        "guion": "GUION.md",
        "creditos_material": creditos,
        "tira_qa": tira_qa,
    }
    with open(os.path.join(carpeta, "kit_publicacion.json"), "w", encoding="utf-8") as f:
        json.dump(kit, f, ensure_ascii=False, indent=2)
    # el guion con tiempos: se entrega junto al vídeo, es lo que el cliente necesita
    # si un día quiere regrabar la voz o cambiar una línea
    if cues:
        with open(os.path.join(carpeta, "GUION.md"), "w", encoding="utf-8") as f:
            f.write(f"# Guion — {marca['nombre']}\n\n**Titular:** {titular}\n\n")
            f.write("| # | Entra | Sale | Línea |\n|---|---|---|---|\n")
            for i, c in enumerate(cues, 1):
                txt = (c.get("texto") or c.get("voz") or "").replace("|", "/")
                f.write(f"| {i} | {c.get('inicio', c.get('start', 0)):.2f}s | "
                        f"{c.get('fin', c.get('end', 0)):.2f}s | {txt} |\n")
            if guion_titulo:
                f.write(f"\n**Titular largo:** {guion_titulo}\n")
            f.write(f"\n**Cierre (CTA):** {cta}\n")
    with open(os.path.join(carpeta, "PUBLICAR.md"), "w", encoding="utf-8") as f:
        f.write(f"# {marca['nombre']} — {titular}\n\n")
        f.write("## YouTube\n\n```\nTítulo: " + yt_titulo + "\n\n" + yt_desc.strip() +
                "\n\nEtiquetas: " + ", ".join(kit["youtube"]["etiquetas"]) + "\n```\n\n")
        f.write("## TikTok / Reels / Shorts\n\n```\n" + kit["tiktok_reels"]["pie"] + "\n```\n\n")
        f.write("## Archivos\n\n| Formato | Resolución | Peso |\n|---|---|---|\n")
        for fm in formatos:
            f.write(f"| {fm['formato']} | {fm['ancho']}×{fm['alto']} | "
                    f"{fm['bytes'] / 1048576:.1f} MB |\n")
        f.write(f"\nMaterial: {creditos}\n")
    return kit
