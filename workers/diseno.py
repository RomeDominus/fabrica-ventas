"""
KIT DE DISEÑO — lo que separa «un vídeo» de «una pieza que se puede vender».

Antes cada pieza salía sin título, sin marca y sin cierre: parecía un banco de imágenes
con voz. Aquí va la identidad: tarjeta de título, marca de agua discreta, barra de
progreso, y cierre con llamada a la acción y firma.

Todo con drawtext/drawbox y textfile (este FFmpeg no trae libass).
La tipografía es Liberation Sans (Arial métrica) en vez de DejaVu: más limpia en pantalla.
"""
from __future__ import annotations

import os
import textwrap

FUENTES = {
    "bold": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "reg": "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "serif": "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
}

# Paletas listas para usar. El acento es el color de la marca: el que hace que
# dos piezas distintas parezcan del mismo negocio.
# Zona segura medida en 1080x1920 (la intersección de TikTok, Reels y Shorts):
# arriba 270 px (pestañas y cámara), abajo 540 px (usuario, texto, audio y botones),
# derecha 205 px (columna de me gusta/compartir), izquierda 60 px.
# Antes los subtítulos iban a 250 px del borde inferior: los tapaba la interfaz.
SEGURIDAD = {
    "vertical": {"arriba": 0.145, "abajo": 0.285, "derecha": 0.19, "izquierda": 0.056},
    "horizontal": {"arriba": 0.06, "abajo": 0.10, "derecha": 0.05, "izquierda": 0.05},
}


def zona_segura(W: int, H: int) -> dict:
    return SEGURIDAD["vertical"] if H > W else SEGURIDAD["horizontal"]


PALETAS = {
    "cafe": {"acento": "0xFFB43B", "tinta": "0x120D0A", "texto": "0xFFF6E9"},
    "tech": {"acento": "0x4CC9F0", "tinta": "0x0A0E14", "texto": "0xF2F7FF"},
    "salud": {"acento": "0x54D98C", "tinta": "0x0B1512", "texto": "0xF0FFF7"},
    "fuego": {"acento": "0xFF5A3C", "tinta": "0x140A08", "texto": "0xFFF3EF"},
    "neutro": {"acento": "0xFFE25C", "tinta": "0x08090B", "texto": "0xFFFFFF"},
}


def marca(nombre: str, handle: str, paleta: str = "neutro", *, url: str = "",
          claim: str = "", acento: str | None = None) -> dict:
    p = dict(PALETAS.get(paleta, PALETAS["neutro"]))
    if acento:
        p["acento"] = acento
    return {"nombre": nombre, "handle": handle, "url": url, "claim": claim, **p}


def _cap(tmp: str, texto: str, tag: str, ancho: int = 40) -> str:
    ruta = os.path.join(tmp, f"txt_{tag}.txt")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(textwrap.wrap(texto, ancho)) if "\n" not in texto else texto)
    return ruta


def _fuente_px(W: int, H: int, factor: float = 1.0) -> int:
    return max(18, int(min(H * 0.040, W * 0.058) * factor))


def filtros_persistentes(m: dict, W: int, H: int, dur: float, tmp: str) -> list[str]:
    """Marca de agua + barra de progreso: van sobre TODO el vídeo, incluido el cierre."""
    f = []
    # firma arriba, pequeña y con un punto de color de marca
    if m.get("handle"):
        cap = _cap(tmp, m["handle"], "marca", 30)
        while_enable = f":enable='lt(t,{max(dur - 3.1, 0.1):.2f})'" if dur > 4 else ""
        px = max(14, int(_fuente_px(W, H) * 0.52))
        zs = zona_segura(W, H)
        y_marca = int(H * zs["arriba"]) + int(px * 0.15)
        f.append(f"drawbox=x={int(W * 0.5) - (int(len(m['handle']) * px * 0.31)) - int(px * 0.9)}:"
                 f"y={y_marca + int(px * 0.22)}:w={int(px * 0.42)}:h={int(px * 0.42)}:"
                 f"color={m['acento']}@0.95:t=fill{while_enable}")
        f.append(f"drawtext=textfile='{cap}':fontfile='{FUENTES['bold']}':"
                 f"fontcolor=white@0.82:fontsize={px}:x=(w-text_w)/2:y={y_marca}{while_enable}")
    # barra de progreso de 3 px: el espectador sabe cuánto queda (retención)
    if dur > 0:
        alto = max(3, int(H * 0.0022))
        f.append(f"drawbox=x=0:y=ih-{alto}:w='iw*t/{dur:.3f}':h={alto}:"
                 f"color={m['acento']}@0.85:t=fill")
    return f


def tarjeta_titulo(m: dict, titular: str, sub: str, dur: float, W: int, H: int, fps: int,
                   tmp: str, idx: int = 950) -> str:
    """Portada de 2-3 s: marca arriba, titular grande, línea de acento. Es lo que frena el scroll."""
    from montar_spot import sh, FF  # import diferido: evita ciclo
    salida = os.path.join(tmp, f"seg{idx:03d}.mp4")
    px_t = _fuente_px(W, H, 1.42)
    px_m = max(16, int(_fuente_px(W, H) * 0.62))
    cap_t = _cap(tmp, titular.upper(), "titulo", max(10, int(0.78 * W / (px_t * 0.58))))
    cap_m = _cap(tmp, (m.get("nombre") or "").upper(), "marcanombre", 30)
    cap_s = _cap(tmp, sub.upper(), "subtitulo", max(18, int(W / (px_m * 0.62))))
    barra_w = int(W * 0.16)
    vf = [
        f"drawbox=x={int(W * 0.5) - barra_w // 2}:y={int(H * 0.30)}:w={barra_w}:h={max(5, int(H * 0.005))}:"
        f"color={m['acento']}:t=fill",
        f"drawtext=textfile='{cap_m}':fontfile='{FUENTES['bold']}':fontcolor={m['acento']}:"
        f"fontsize={px_m}:x=(w-text_w)/2:y={int(H * 0.22)}",
        f"drawtext=textfile='{cap_t}':fontfile='{FUENTES['bold']}':fontcolor={m['texto']}:"
        f"fontsize={px_t}:line_spacing={int(px_t * 0.18)}:x=(w-text_w)/2:y={int(H * 0.36)}",
        f"drawtext=textfile='{cap_s}':fontfile='{FUENTES['reg']}':fontcolor=white@0.72:"
        f"fontsize={px_m}:x=(w-text_w)/2:y={int(H * 0.62)}",
        f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(dur - 0.35, 0):.2f}:d=0.35",
        "format=yuv420p",
    ]
    sh([FF, "-y", "-f", "lavfi", "-i", f"color=c={m['tinta']}:s={W}x{H}:r={fps}",
        "-t", f"{dur:.3f}", "-vf", ",".join(vf),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", salida])
    return salida


def tarjeta_cierre(m: dict, cta: str, dur: float, W: int, H: int, fps: int, tmp: str,
                   idx: int = 980, creditos: str | None = None) -> str:
    """Cierre: la llamada a la acción tiene que ser lo último y lo más grande que se lee."""
    from montar_spot import sh, FF
    salida = os.path.join(tmp, f"seg{idx:03d}.mp4")
    px_n = _fuente_px(W, H, 1.25)
    px_c = _fuente_px(W, H, 1.22)
    px_h = max(15, int(_fuente_px(W, H) * 0.66))
    cap_n = _cap(tmp, (m.get("nombre") or "").upper(), "cierre_nombre", 26)
    cap_c = _cap(tmp, cta.upper(), "cierre_cta", max(10, int(0.80 * W / (px_c * 0.58))))
    cap_h = _cap(tmp, (m.get("claim") or "").strip(), "cierre_handle", 34)
    cap_u = _cap(tmp, m.get("url") or "", "cierre_url", 40) if m.get("url") else None
    cap_cr = None
    if creditos:
        # los créditos de material van en una sola línea corta y legible, no en un párrafo
        corto = creditos if len(creditos) <= 78 else creditos[:75].rsplit(" ", 1)[0] + "…"
        cap_cr = _cap(tmp, corto, "cierre_cred", 78)
    y = int(H * 0.34)
    vf = [
        f"drawtext=textfile='{cap_n}':fontfile='{FUENTES['bold']}':fontcolor={m['acento']}:"
        f"fontsize={px_n}:x=(w-text_w)/2:y={y}",
        f"drawtext=textfile='{cap_c}':fontfile='{FUENTES['bold']}':fontcolor={m['texto']}:"
        f"fontsize={px_c}:line_spacing={int(px_c * 0.16)}:x=(w-text_w)/2:y={int(H * 0.44)}",
        f"drawbox=x={int(W * 0.5) - int(W * 0.09)}:y={int(H * 0.585)}:w={int(W * 0.18)}:h={max(4, int(H * 0.004))}:"
        f"color={m['acento']}@0.9:t=fill",
        f"drawtext=textfile='{cap_h}':fontfile='{FUENTES['bold']}':fontcolor=white:"
        f"fontsize={px_h}:x=(w-text_w)/2:y={int(H * 0.62)}",
    ]
    if cap_u:
        vf.append(f"drawtext=textfile='{cap_u}':fontfile='{FUENTES['reg']}':fontcolor=white@0.66:"
                  f"fontsize={int(px_h * 0.86)}:x=(w-text_w)/2:y={int(H * 0.665)}")
    if cap_cr:
        vf.append(f"drawtext=textfile='{cap_cr}':fontfile='{FUENTES['reg']}':fontcolor=white@0.42:"
                  f"fontsize={max(12, int(px_h * 0.62))}:x=(w-text_w)/2:"
                  f"y={H - int(H * zona_segura(W, H)['abajo']) - int(px_h * 0.8)}")
    vf.append(f"fade=t=in:st=0:d=0.4,fade=t=out:st={max(dur - 0.4, 0):.2f}:d=0.4")
    vf.append("format=yuv420p")
    sh([FF, "-y", "-f", "lavfi", "-i", f"color=c={m['tinta']}:s={W}x{H}:r={fps}",
        "-t", f"{dur:.3f}", "-vf", ",".join(vf),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", salida])
    return salida


def miniatura(m: dict, titular: str, entrada: str, salida: str) -> str:
    """Miniatura 1280x720 para YouTube: fotograma real + franja de tinta + titular grande."""
    from montar_spot import sh, FF
    W, H = 1280, 720
    px = 92
    cap = _cap("/tmp", titular.upper(), "miniatura", 22)
    capm = _cap("/tmp", (m.get("nombre") or "").upper(), "mininombre", 30)
    vf = [
        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
        "eq=contrast=1.12:saturation=1.05:brightness=-0.05",
        f"drawbox=x=0:y=h-{int(H * 0.42)}:w=iw:h={int(H * 0.42)}:color={m['tinta']}@0.72:t=fill",
        f"drawbox=x=0:y=h-{int(H * 0.42)}:w={int(W * 0.012)}:h={int(H * 0.42)}:color={m['acento']}:t=fill",
        f"drawtext=textfile='{cap}':fontfile='{FUENTES['bold']}':fontcolor={m['texto']}:"
        f"fontsize={px}:line_spacing={int(px * 0.16)}:x={int(W * 0.05)}:y=h-{int(H * 0.36)}:"
        f"borderw=4:bordercolor=black@0.55",
        f"drawtext=textfile='{capm}':fontfile='{FUENTES['bold']}':fontcolor={m['acento']}:"
        f"fontsize=44:x={int(W * 0.05)}:y={int(H * 0.06)}",
        "format=yuv420p",
    ]
    sh([FF, "-y", "-i", entrada, "-vf", ",".join(vf), "-frames:v", "1", "-q:v", "3", salida])
    return salida
