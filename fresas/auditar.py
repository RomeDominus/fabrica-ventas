#!/usr/bin/env python3
"""AUDITORÍA · las puertas de calidad que el QA de color no veía.

De dónde sale cada puerta (investigación del 17-dic-2026, Hugging Face + GitHub):

  · `DangTruong96/shorts-qc` — puertas de un pipeline que publica a diario:
    probe con aspect obligatorio, banda de loudness, **dead-air** (silencio > 2,5 s),
    **borde casi blanco** (15 % exterior) y capacidad de rótulo calculada por aritmética.
  · `skeptical-agency/shorts-factory` — concat trampa, verificación por diffs y
    **safezone del pulgar**: el gancho puede verse bien en el vídeo y quedar fuera de la
    rejilla donde se decide el clic. También `motion_lint` (zoompan y movimiento por tiempo).
  · `kajisho5/ffmpeg-skill` — `check.py`: PASS/WARN/FAIL por especificación de plataforma,
    `--content` (negro, congelado, silencio, destello) y `--levels` de rango legal.
  · `jasoncookdesign/video-pipeline` — QC de zona segura contra polígono, no contra intuición.

Lo que este archivo añade y no estaba en ninguno: **contraste medido sobre la franja real
de la imagen**, que es exactamente el fallo de la pieza 36 (crema sobre crema, invisible)
y el de los números oscuros sobre foto oscura. El QA viejo decía «0 defectos» y el dato no
se leía. Aquí se mide el píxel.

Uso:
    python3 fresas/auditar.py                 # todas las piezas del taller
    python3 fresas/auditar.py --piezas pov... # solo las que coincidan
    python3 fresas/auditar.py --json fresas/build/auditoria.json
    python3 fresas/auditar.py --archivo /tmp/pieza.mp4   # un archivo suelto
Salida: PASS/WARN/FAIL por pieza; código 1 si alguna pieza falla.
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys

import imageio_ffmpeg

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = f"{RAIZ}/fresas/build"

# ── especificación por formato: lo que la plataforma espera, no lo que salga ──────
FORMATOS = {
    "9x16": dict(w=1080, h=1920, ar=9 / 16),
    "16x9": dict(w=1280, h=720, ar=16 / 9),
    "1x1": dict(w=1080, h=1080, ar=1.0),
    "4x5": dict(w=1080, h=1350, ar=4 / 5),
    "2x3": dict(w=1080, h=1620, ar=2 / 3),
}
LUFS_OK = (-15.5, -13.0)       # la casa normaliza a −14; se admite medio dB arriba y abajo
TP_OBJ = -1.2                  # aviso solo al acercarse al techo (la casa vive en −1,3/−1,5)
TP_TECHO = -1.0                # techo real de las plataformas: por encima, FAIL
MIN_CONTRASTE = 3.0            # WCAG AA para texto grande; por debajo, el dato no se lee
MIN_REL_PX = 0.045             # 4,5 % del alto: suelo de legibilidad (ffmpeg-skill)
MAX_HUECO = 2.5                # s de silencio dentro del cuerpo (shorts-qc)
BORDE_BLANCO = 0.03            # fracción de casi-blanco en el 15 % exterior


def ff() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def _run(args: list[str]) -> str:
    return subprocess.run([ff(), "-hide_banner", *args],
                          capture_output=True, text=True).stderr


# ─────────────────────────────────────────────────────────── probe
def probe(path: str) -> dict:
    err = _run(["-i", path])
    v = re.search(r"Video: .*?, (\d+)x(\d+)", err)
    fps = re.search(r"([\d.]+) fps", err)
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    sar = re.search(r"SAR (\d+:\d+)", err)
    pix = re.search(r"(yuv\d+p)", err)
    aud = "Audio:" in err
    d = 0.0
    if dur:
        d = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))
    return dict(w=int(v.group(1)) if v else 0, h=int(v.group(2)) if v else 0,
                fps=float(fps.group(1)) if fps else 0.0, dur=round(d, 2),
                sar=sar.group(1) if sar else "?", pix=pix.group(1) if pix else "?",
                audio=aud, mb=round(os.path.getsize(path) / 1048576, 2))


def _formato_de(nombre: str) -> str | None:
    for k in FORMATOS:
        if nombre.endswith(k):
            return k
    return None


# ─────────────────────────────────────────────────────────── audio
def loudness(path: str) -> dict:
    err = _run(["-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", err, re.S)
    if not m:
        return {}
    d = json.loads(m.group(0))
    try:
        return dict(i=float(d["input_i"]), tp=float(d["input_tp"]))
    except Exception:
        return {}


def huecos(path: str) -> list[tuple[float, float]]:
    """Silencios de más de 1,2 s: un vacío largo en una pieza corta se oye como error."""
    err = _run(["-i", path, "-af", "silencedetect=noise=-40dB:d=1.2", "-f", "null", "-"])
    out, ini = [], None
    for ln in err.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", ln)
        if m:
            ini = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+)", ln)
        if m and ini is not None:
            out.append((ini, float(m.group(1))))
            ini = None
    return out


# ─────────────────────────────────────────────────────────── imagen
def negro_y_congelado(path: str) -> dict:
    e1 = _run(["-i", path, "-vf", "blackdetect=d=0.4:picture_black_ratio_th=0.98:pixel_black_th=0.10", "-f", "null", "-"])
    e2 = _run(["-i", path, "-vf", "freezedetect=n=0.0005:d=1.5", "-f", "null", "-"])
    return dict(negro=[float(x) for x in re.findall(r"black_start:([\d.]+)", e1)],
                congelado=[float(x) for x in re.findall(r"freeze_start: ([\d.]+)", e2)])


def borde_claro(path: str, n=5) -> float:
    """Fracción de casi-blanco en el 15 % exterior: un borde quemado se ve sucio en el feed."""
    from PIL import Image
    p = probe(path)
    peor = 0.0
    for i in range(n):
        t = p["dur"] * (i + 0.5) / n
        buf = subprocess.run([ff(), "-v", "error", "-ss", f"{t:.2f}", "-i", path,
                              "-frames:v", "1", "-vf", "scale=270:-2", "-f", "image2pipe",
                              "-vcodec", "ppm", "-"], capture_output=True).stdout
        if not buf:
            continue
        try:
            from io import BytesIO
            im = Image.open(BytesIO(buf)).convert("RGB")
        except Exception:
            continue
        w, h = im.size
        px = im.load()
        bx, by = int(w * 0.15), int(h * 0.15)
        tot = claros = 0
        for y in range(h):
            for x in range(w):
                if bx <= x < w - bx and by <= y < h - by:
                    continue
                tot += 1
                r, g, b = px[x, y]
                if r >= 250 and g >= 250 and b >= 250:
                    claros += 1
        if tot:
            peor = max(peor, claros / tot)
    return round(peor, 4)


def _lum(rgb) -> float:
    """Luminancia relativa WCAG (0-1) desde sRGB 0-255."""
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def contraste_en_caja(path: str, rect, t: float) -> dict:
    """Contraste real del rótulo sobre la franja de imagen que tiene detrás.

    No se mide el color declarado: se mide el píxel. Se toman los percentiles de luminancia
    de la caja (el texto es el extremo claro u oscuro, el fondo es el otro) y se calcula el
    cociente WCAG. Es la lección 9 convertida en número.
    """
    from io import BytesIO
    from PIL import Image
    buf = subprocess.run([ff(), "-v", "error", "-ss", f"{max(t, 0):.2f}", "-i", path,
                          "-frames:v", "1", "-f", "image2pipe", "-vcodec", "ppm", "-"],
                         capture_output=True).stdout
    if not buf:
        return dict(ratio=0.0, nota="sin fotograma")
    im = Image.open(BytesIO(buf)).convert("L")
    x0, y0, x1, y1 = [int(v) for v in rect]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(im.width, x1), min(im.height, y1)
    if x1 <= x0 or y1 <= y0:
        return dict(ratio=0.0, nota="caja fuera de cuadro")
    caja = im.crop((x0, y0, x1, y1))
    vals = sorted(caja.get_flattened_data()) if hasattr(caja, "get_flattened_data") else sorted(caja.getdata())
    if not vals:
        return dict(ratio=0.0, nota="caja vacía")
    p95 = vals[int(len(vals) * 0.95)]
    p05 = vals[int(len(vals) * 0.05)]
    L1 = _lum((p95, p95, p95))
    L2 = _lum((p05, p05, p05))
    hi, lo = max(L1, L2), min(L1, L2)
    return dict(ratio=round((hi + 0.05) / (lo + 0.05), 2),
                p95=p95, p05=p05, nota="")


# ─────────────────────────────────────────────────────────── rótulos
def geo_de(nombre: str) -> str | None:
    """Localiza el JSON de geometría de una pieza (carteles por número, montajes por clave)."""
    m = re.search(r"(razon|nos)(\d{2})", nombre)
    if m:
        # el cartel tiene DOS maquetas: la vertical (cartelNN_v) y la horizontal (cartelNN).
        # Se elige por el formato del archivo; antes siempre se leía la vertical y el bloque
        # de contacto del 16:9 se medía con coordenadas de 1920 de alto (FAIL falso).
        horiz = nombre.endswith("_16x9") or "_16x9" in nombre
        p = f"{BUILD}/cartel{m.group(2)}{'' if horiz else '_v'}_rotulos.json"
        return p if os.path.exists(p) else None
    # el formato manda: «FRESAS_d47_15s_16x9» tiene que leer la geometría del 16:9, no la
    # del 9:16. Antes se buscaba por subcadena y caía en la primera que aparecía; el pie de
    # contacto del 16:9 se medía con coordenadas del 9:16 y salía «caja fuera de cuadro»
    # (FAIL falso en las tres piezas horizontales).
    m = re.match(r"FRESAS_(.+?)_(\d+)s_(\d+x\d+)$", nombre)
    if m:
        base, _, fmt = m.groups()
        exacta = f"{BUILD}/{base}_{fmt}_rotulos.json" if fmt != "9x16" \
            else f"{BUILD}/{base}_rotulos.json"
        if os.path.exists(exacta):
            return exacta
    for p in glob.glob(f"{BUILD}/*_rotulos.json"):
        if os.path.basename(p).replace("_rotulos.json", "") in nombre:
            return p
    return None


def rotulos(nombre: str, path: str, p: dict) -> dict:
    from PIL import ImageFont
    ruta = geo_de(nombre)
    if not ruta:
        return dict(cajas=0, fallos=[], avisos=["sin geometría de rótulos"])
    g = json.load(open(ruta))
    zona = g["zona"]
    fuente = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    fallos, avisos, medidos = [], [], []
    for c in g["cajas"]:
        x0, y0, x1, y1 = c["rect"]
        # 1) dentro de la zona segura del formato
        # la zona es el marco del formato; el raíl de iconos es un aviso, no un muro: una
        # banda que cruza el cuadro por debajo de y=840 es legítima si no entra en el raíl
        if x0 < zona["left"] - 1 or x1 > zona["right"] + 1 or y0 < zona["top"] - 1 \
           or y1 > zona["bottom"] + 1:
            fallos.append(f"{c['plano']}: rótulo fuera de zona segura {c['rect']}")
        elif y1 > zona.get("iconos_y", 10**9) and x1 > zona["right"] - 100:
            avisos.append(f"{c['plano']}: roza el raíl de iconos {c['rect']}")
        # 2) suelo de legibilidad: 4,5 % del alto del cuadro
        px_rel = c["px"] / p["h"]
        if px_rel < MIN_REL_PX - 5e-4 and not c.get("pie"):
            avisos.append(f"{c['plano']}: {c['px']} px = {px_rel:.1%} del alto "
                          f"(suelo {MIN_REL_PX:.1%})")
        # 3) la línea más ancha no puede pasarse de la caja
        # el ancho solo se puede juzgar donde el tamaño es el que se declara (`sub` en
        # rotular). Los carteles ajustan el cuerpo al ancho de su banda: ahí manda la
        # medición de contraste y la revisión a ojo, no esta aritmética.
        if c.get("estilo") == "sub":
            f = ImageFont.truetype(fuente, c["px"])
            for ln in c["lineas"]:
                ancho = f.getbbox(ln)[2]
                if ancho > (zona["right"] - zona["left"]):
                    fallos.append(f"{c['plano']}: «{ln}» mide {ancho} px y no cabe")
        # 4) contraste medido sobre la franja real
        ct = contraste_en_caja(path, c["rect"], (c["t0"] + c["t1"]) / 2)
        medidos.append(dict(plano=c["plano"], **ct))
        if ct["ratio"] < MIN_CONTRASTE:
            fallos.append(f"{c['plano']}: contraste {ct['ratio']}:1 sobre la franja "
                          f"(mínimo {MIN_CONTRASTE})")
    # 5) el gancho tiene que verse en la rejilla del pulgar (recorte central)
    if p["h"] > p["w"]:
        alto, ancho = p["h"], p["w"]
        grilla = (alto - ancho) / 2               # recorte cuadrado centrado
        c0 = g["cajas"][0]["rect"]
        if c0[3] < grilla or c0[1] > alto - grilla:
            avisos.append("el primer rótulo (gancho) queda fuera del recorte de la rejilla")
    return dict(cajas=len(g["cajas"]), fallos=fallos, avisos=avisos, contraste=medidos)


# ─────────────────────────────────────────────────────────── lint de movimiento
def lint_movimiento() -> list[str]:
    """`motion_lint`: el zoompan y el movimiento por tiempo son la fuente del temblor.

    No es un error; es un aviso para saber dónde mirar si una pieza «tiembla».
    """
    avisos = []
    for p in ("fresas/montar_fresas.py", "fresas/carteles.py", "fresas/rotular.py"):
        ruta = f"{RAIZ}/{p}"
        if not os.path.exists(ruta):
            continue
        for i, ln in enumerate(open(ruta), 1):
            if "zoompan" in ln:
                avisos.append(f"{p}:{i} usa zoompan (movimiento por tiempo)")
            if re.search(r"crop=.*:t\b|overlay=.*t\*", ln):
                avisos.append(f"{p}:{i} mueve por tiempo en filtro")
    return avisos


# ─────────────────────────────────────────────────────────── pieza
def auditar(path: str) -> dict:
    nombre = os.path.basename(path).replace(".mp4", "")
    p = probe(path)
    fmt = _formato_de(nombre)
    fallos, avisos = [], []

    if not fmt:
        avisos.append("formato no reconocido en el nombre del archivo")
    else:
        esp = FORMATOS[fmt]
        if (p["w"], p["h"]) != (esp["w"], esp["h"]):
            fallos.append(f"resolución {p['w']}x{p['h']} ≠ {esp['w']}x{esp['h']} ({fmt})")
        if not (esp["ar"] - 0.01 < p["w"] / max(p["h"], 1) < esp["ar"] + 0.01):
            fallos.append(f"relación de aspecto {p['w'] / p['h']:.3f} ≠ {esp['ar']:.3f}")
    if p["sar"] not in ("1:1", "?"):
        fallos.append(f"SAR {p['sar']} (píxeles no cuadrados)")
    if p["pix"] != "yuv420p":
        avisos.append(f"pix_fmt {p['pix']} (lo esperado es yuv420p)")
    if not p["audio"]:
        fallos.append("sin pista de audio")

    lu = {}
    if p["audio"]:
        lu = loudness(path)
        if lu:
            if not (LUFS_OK[0] <= lu["i"] <= LUFS_OK[1]):
                fallos.append(f"loudness {lu['i']} LUFS fuera de {LUFS_OK}")
            if lu["tp"] > TP_TECHO:
                fallos.append(f"pico {lu['tp']} dBTP: arriba del techo de plataforma "
                              f"({TP_TECHO})")
            elif lu["tp"] > TP_OBJ:
                avisos.append(f"pico {lu['tp']} dBTP (objetivo {TP_OBJ}; margen de 0,5 dB "
                              f"antes del techo)")
        for a, b in huecos(path):
            if b - a > MAX_HUECO:
                fallos.append(f"silencio de {b - a:.1f} s entre {a:.1f} y {b:.1f}")

    nc = negro_y_congelado(path)
    if nc["negro"]:
        fallos.append(f"{len(nc['negro'])} tramo(s) en negro: "
                      f"{', '.join(f'{t:.1f}s' for t in nc['negro'][:4])}")
    if len(nc["congelado"]) > 1:
        avisos.append(f"{len(nc['congelado'])} tramo(s) congelados")

    bc = borde_claro(path)
    if bc > BORDE_BLANCO:
        avisos.append(f"borde casi blanco {bc:.2%} (tope {BORDE_BLANCO:.0%})")

    ro = rotulos(nombre, path, p)
    fallos += ro["fallos"]
    avisos += ro["avisos"]

    estado = "FAIL" if fallos else ("WARN" if avisos else "PASS")
    return dict(pieza=nombre, formato=fmt, **p, loud=lu, **nc, borde=bc,
                rotulos=ro.get("cajas", 0), contraste=ro.get("contraste", []),
                fallos=fallos, avisos=avisos, estado=estado)


def main() -> None:
    filtros = [a for a in sys.argv[1:] if not a.startswith("--") and a != "json"]
    ruta_json = f"{BUILD}/auditoria.json"
    if "--json" in sys.argv:
        i = sys.argv.index("--json")
        if i + 1 < len(sys.argv):
            ruta_json = sys.argv[i + 1]
    # --archivo permite auditar un archivo suelto (pruebas de regresión, piezas de fuera)
    sueltos = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--archivo"
               and i + 1 < len(sys.argv)]
    rutas = sueltos or (sorted(glob.glob(f"{RAIZ}/salidas/*.mp4")) +
                        sorted(glob.glob(f"{RAIZ}/salidas/fresas/*.mp4")))
    if filtros and not sueltos:
        rutas = [r for r in rutas if any(f in os.path.basename(r) for f in filtros)]
    res = []
    for r in rutas:
        d = auditar(r)
        res.append(d)
        icono = {"PASS": "✓", "WARN": "!", "FAIL": "✗"}[d["estado"]]
        print(f"  {icono} {d['pieza']}: {d['estado']} · {d['w']}x{d['h']} · {d['dur']}s · "
              f"{d['loud'].get('i', '—')} LUFS · {d['rotulos']} rótulos")
        for f in d["fallos"]:
            print(f"      ✗ {f}")
        for a in d["avisos"]:
            print(f"      ! {a}")
    lm = lint_movimiento()
    json.dump(dict(piezas=res, lint_movimiento=lm), open(ruta_json, "w"),
              ensure_ascii=False, indent=1)
    fails = sum(1 for d in res if d["estado"] == "FAIL")
    warns = sum(1 for d in res if d["estado"] == "WARN")
    print(f"\n{len(res)} piezas · {len(res) - fails - warns} PASS · {warns} WARN · {fails} FAIL")
    print(f"→ {ruta_json}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
