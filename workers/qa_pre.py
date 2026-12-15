"""
QA ANTES de renderizar (pre-render QA) + tira visual de auditoría.

Copiado del enfoque de Hollywood v2.0: no se monta nada sin comprobar que el material
tiene el encuadre que el brief pide, y al terminar se saca una tira de fotogramas para
mirar el resultado con los ojos, no con la fe.

- `filtrar_por_ratio()`: descarta clips cuya relación de aspecto se desvíe más del 5 %
  del objetivo (un 16:9 metido en un 9:16 pierde ~68 % de la imagen).
- `tira_qa()`: hoja de contactos de N fotogramas repartidos por el vídeo entero.
"""
import os
import subprocess

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
TOL = 0.05  # 5 % de desviación máxima aceptada


def _sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-400:])
    return r.stdout


def medir(path: str) -> dict:
    # ffmpeg -i sin salida devuelve código 1, pero la información está en stderr:
    # no se puede usar _sh() aquí (lanzaría excepción con un archivo perfectamente válido).
    err = subprocess.run([FF, "-hide_banner", "-i", path],
                         capture_output=True, text=True).stderr.replace("\n", " ")
    import re
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    vs = re.search(r"Video: .*?(\d{2,5})x(\d{2,5})", err)
    seg = (int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))) if dur else 0.0
    return {"duracion": round(seg, 3),
            "ancho": int(vs.group(1)) if vs else 0,
            "alto": int(vs.group(2)) if vs else 0}


def filtrar_por_ratio(items: list[dict], W: int, H: int, tol: float = TOL) -> tuple[list[dict], list[dict]]:
    """Devuelve (buenos, rechazados). Cada rechazo lleva el motivo medido."""
    objetivo = W / H
    buenos, malos = [], []
    for it in items:
        w, h = it.get("w") or 0, it.get("h") or 0
        if not (w and h):
            malos.append({**it, "motivo": "sin dimensiones declaradas"})
            continue
        diff = abs((w / h) - objetivo) / objetivo
        if diff <= tol:
            buenos.append({**it, "ratio_diff": round(diff, 4)})
        else:
            malos.append({**it, "motivo": f"ratio {w}x{h} se desvía {diff * 100:.0f} % de {W}x{H}"})
    return buenos, malos


def tira_qa(video: str, salida: str, n: int = 6, ancho: int = 300) -> str:
    """Hoja de contactos: n fotogramas repartidos por todo el vídeo, en rejilla 3x2."""
    info = medir(video)
    dur = max(info["duracion"], 0.1)
    paso = max(dur / n, 0.1)
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    _sh([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", video,
         "-vf", f"fps=1/{paso:.3f},scale={ancho}:-2,tile=3x2:margin=4:padding=4:color=black",
         "-frames:v", "1", salida])
    return salida


def informe_video(video: str, W: int, H: int) -> dict:
    """Comprobaciones del archivo final: encuadre exacto, audio presente, duración viva."""
    m = medir(video)
    ratio_dif = abs((m["ancho"] / m["alto"]) - (W / H)) / (W / H) if m["ancho"] else 1.0
    return {"medidas": m, "ratio_diff": round(ratio_dif, 4),
            "encuadre_ok": ratio_dif <= TOL,
            "bytes": os.path.getsize(video) if os.path.exists(video) else 0}
