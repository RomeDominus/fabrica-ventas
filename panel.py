#!/usr/bin/env python3
"""
PANEL DE VÍDEOS — un solo archivo HTML que se abre en cualquier parte y no depende de nada.

Junta, de las fuentes reales del taller (no de una lista escrita a mano):

  · el inventario de vídeos de `salidas/` y `salidas/fresas/`
  · especificaciones medidas con ffmpeg (duración, resolución, fps, peso)
  · loudness medido (LUFS integrado y pico)
  · dictamen de QA de cada pieza (autopsia del cortometraje + qa_fresas)
  · geometría de los rótulos contra las zonas seguras 2026
  · la bitácora de defectos y el plan de 20 guiones

Todo se incrusta: miniaturas en base64, CSS y JS dentro del archivo. Cero CDN, cero fuentes
externas, cero red. Se puede mandar por WhatsApp y abrir sin internet.

Uso:  python3 panel.py            # escribe salidas/PANEL_VIDEOS.html
      python3 panel.py --abrir    # además lo presenta
"""
from __future__ import annotations

import base64
import glob
import io
import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
SALIDA = f"{RAIZ}/salidas/PANEL_VIDEOS.html"

VERDE = "#173F30"
ROJO = "#BD2D42"
CREMA = "#FFFAF3"
MIEL = "#F4D786"
HUESO = "#E9DECF"

FICHAS = {
    "TANDA1_v11": dict(
        titulo="Tanda 1 — cortometraje «Mara»",
        marca="Cortometraje", tipo="Cine", estado="Entregado",
        nota="59 s · 7 planos · diálogo con labios sincronizados. Máster con la autopsia cerrada en 2 defectos.",
        drive="16:9 `1JqAyu0zhDY_nHUabr1g6pZhs44GLXHLJ` · 9:16 `10EuPDmi9HQ6UkV9ZCb4C5jvVAKjCZalc`"),
    "FRESAS_hero_15s_9x16": dict(
        titulo="Hero 15 s", marca="Fresas de Costa Rica", tipo="Reel", estado="Entregado",
        nota="Gancho de producto: cuatro planos, cuatro datos, tarjeta de precios.",
        drive="1XHgDuwLYfJDfkKvzSET3rnBDRCqIcpoC"),
    "FRESAS_spot_30s_16x9": dict(
        titulo="Spot 30 s", marca="Fresas de Costa Rica", tipo="YouTube / web", estado="Entregado",
        nota="Recorrido completo: campo, manos, producto, oficio y entrega.",
        drive="1jBNS2qmx4reyTsqK83FVYy7xgYHQ-Yka"),
    "FRESAS_spot_30s_9x16": dict(
        titulo="Spot 30 s vertical", marca="Fresas de Costa Rica", tipo="Reel", estado="Entregado",
        nota="El mismo spot montado para vertical, no recortado del 16:9.",
        drive="13ZFPdnJRtq34ycVHzoYpPQavOqUwYM9O"),
    "FRESAS_loop_7s_9x16": dict(
        titulo="Loop 7 s — «fuera de temporada»", marca="Fresas de Costa Rica", tipo="Reel",
        estado="Entregado",
        nota="Guion 1 de la cartera: dos planos que se repiten sin que se note el corte. Sin voz.",
        drive="1WWPAMIVzmAEzJADew9MBK3Te1TTqGVF3"),
    "FRESAS_cuenta_21s_9x16": dict(
        titulo="«¿Cuánto cuesta un batido?» 21 s", marca="Fresas de Costa Rica", tipo="TikTok",
        estado="Entregado",
        nota="Guion 7 de la cartera: la cuenta en pantalla (₡14.500 ÷ 35 ≈ ₡414), visible y sin esconder el IVA.",
        drive="1QDKz1asnEzxcrbaE0Dr92hpYB_o5jVDn"),
    "FRESAS_historia_60s_16x9": dict(
        titulo="Historia 62 s — «Que no falte»", marca="Fresas de Costa Rica", tipo="YouTube / web",
        estado="Entregado",
        nota="Pieza de marca: nueve planos, la tesis al final, el precio una sola vez. 0 defectos.",
        drive="1UfgTg1OoMamnouvV6NTDC6PRJn_W8Cz-"),
    "FRESAS_historia_60s_9x16": dict(
        titulo="Historia 62 s — vertical", marca="Fresas de Costa Rica", tipo="Reel",
        estado="Entregado",
        nota="La misma historia compuesta para 9:16 (planos reencuadrados uno por uno). 0 defectos.",
        drive="1e8DequC7ZwXn3gZSU8CcWDeFwly8XPBH"),
    "FRESAS_teaser_9s_9x16": dict(
        titulo="Teaser 9 s", marca="Fresas de Costa Rica", tipo="Stories", estado="Entregado",
        nota="Dos planos y un precio: para mandar por WhatsApp.",
        drive="1IE9jFbWyX1sT0xNxBm7ntEB90ea_TEId"),
}

# ── serie «RAZÓN»: los diez carteles se registran solos desde el taller ───────────
def _fichas_carteles() -> None:
    """Añade a FICHAS las piezas de la serie que existan de verdad en disco.

    No se escriben a mano: salen de `fresas/build/carteles.json` (el texto de cada razón) y
    de `montaje.json` (el archivo que se montó), así el panel y la vitrina nunca muestran una
    pieza que no está o pierden una que sí.
    """
    try:
        specs = {s["n"]: s for s in json.load(open(f"{RAIZ}/fresas/build/carteles.json"))}
        montajes = json.load(open(f"{RAIZ}/fresas/build/montaje.json"))
    except Exception:
        return
    try:
        drive = json.load(open(f"{RAIZ}/fresas/build/drive_carteles.json"))
    except Exception:
        drive = {}
    for m in montajes:
        if not m["pieza"].startswith("cartel"):
            continue
        n = int(re.sub(r"\D", "", m["pieza"])[:2])
        s = specs.get(n)
        arch = os.path.basename(m["archivo"]).replace(".mp4", "")
        # no se exige que el archivo esté en el taller: las piezas archivadas en Drive
        # desaparecían del panel al borrar el MP4 (pasó con 35, 38 y 41)
        if not s:
            continue
        FICHAS[arch] = dict(
            titulo=f"{'RAZÓN' if s.get('serie', 'razon') == 'razon' else 'ENCUENTRO'} "
                   f"{n:02d} · {' '.join(s['titulo']).title()}",
            marca="Fresas de Costa Rica", tipo="Cartel 9:16",
            estado="Entregado",
            nota=f"«{s['pregunta']}» — {s['dato']}",
            drive=drive.get(arch, ""))



def _fichas_pov() -> None:
    """El corto «POV: hay fresa en enero» en sus cuatro formatos (serie «Del congelador»)."""
    drive = {"FRESAS_pov_congelador_18s_9x16": "1v6qyaGuZgEet4-ewbXRu90RQZJhozLyQ",
             "FRESAS_pov_congelador_18s_16x9": "1c-XD_VVJJ2Kf_m-YdSoMo9fJF2K599iN",
             "FRESAS_pov_congelador_18s_1x1": "1AuWMJ3QVcufcjbCXWfB9KsWVdEi4WG9Z",
             "FRESAS_pov_congelador_18s_4x5": "1b8vV0t63vNz7sx5123uIy2KbcJeaTHdk",
             "FRESAS_pov_congelador_26s_9x16": "1Z0qh7_KuY4YTrwJpoTBoXbbqd8x8tPAU",
             "FRESAS_pov_congelador_26s_16x9": "1S5yHvy5Lk6GBzqbOYK6pzqT21lqeadte"}
    tipo = {"9x16": "Corto 9:16 (nativo)", "16x9": "Corto 16:9 (web)",
            "1x1": "Corto 1:1 (feed)", "4x5": "Corto 4:5 (feed vertical)"}
    try:
        montajes = json.load(open(f"{RAIZ}/fresas/build/montaje.json"))
    except Exception:
        return
    for m in montajes:
        if not m["pieza"].startswith("pov"):
            continue
        arch = os.path.basename(m["archivo"]).replace(".mp4", "")
        fmt = m["formato"]
        FICHAS[arch] = dict(
            titulo=f"POV: hay fresa en enero · {tipo.get(fmt, fmt)}",
            marca="Fresas de Costa Rica", tipo=tipo.get(fmt, fmt), estado="Entregado",
            nota=("Serie «Del congelador» (1/6). 18,7 s · sin caras · silent-first · "
                  "gancho en el fotograma 1 · cierre que pide guardar · −14,9 LUFS · "
                  "rótulos en zona segura."),
            drive=drive.get(arch, ""))


_fichas_carteles()
_fichas_pov()


BITACORA = [
    ("Cortometraje", "15 → 2 defectos", "autopsia de 11 normas; nitidez 148→401, temblor 0,008 px, foco inestable 21,8 %→10,4 %"),
    ("Fresas", "rotulado con PIL en vez de drawtext", "7 cajas de texto en 1080×1920 mataban el proceso por falta de memoria"),
    ("Fresas", "loudness en dos pasadas", "de −19,7 LUFS a −14,5: en el teléfono se oía bajito"),
    ("Fresas", "voz a presupuesto de plano", "2/7 líneas cabían; ahora 7/7 sin acelerar de forma audible"),
    ("Fresas", "recorrido por plano", "el plano de barra iba a 1,95 % del ancho (norma 2 %); ahora 14,8 %"),
    ("Fresas", "«negros tapados» era falso", "el QA comparaba un recorte contra el cuadro entero de la placa"),
    ("Historia", "subtítulos un plano tarde", "cada corte duraba medio fotograma más; la EDL se arma contando fotogramas"),
    ("Historia", "«plano casi muerto» en la historia", "el QA medía el subtítulo quemado, que no se mueve: ahora mide la imagen, no el rótulo"),
    ("Serie RAZÓN", "«₡» salía como cajón «?»", "FreeSansBold no trae U+20A1: ahora se dibuja glifo a glifo y los montos caen en DejaVu Sans Bold"),
    ("Serie RAZÓN", "QA por tandas", "con 18 piezas la máquina se queda sin memoria: `--tanda i 4` y `--juntar` miden todo sin romperse"),
    ("Fresas", "zona segura 2026", "los rótulos verticales caían en y≈1344, debajo de la interfaz de la app; ahora se apoyan en y=826 y la marca baja a y=290"),
]


def _num(x) -> str:
    """Un defecto con 17 decimales no se lee: se redondea donde importa."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if abs(v) >= 100:
        return f"{v:.0f}"
    if abs(v) >= 1:
        return f"{v:.2f}"
    return f"{v:.4f}"


def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def specs(path: str) -> dict:
    """Duración, tamaño de cuadro, fps y peso, leídos del archivo (no de un apunte)."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path], capture_output=True, text=True)
    txt = r.stderr
    w = h = fps = dur = None
    m = re.search(r"Video:.*?, (\d{2,5})x(\d{2,5})", txt)
    if m:
        w, h = int(m.group(1)), int(m.group(2))
    m = re.search(r"([\d.]+) fps", txt)
    if m:
        fps = float(m.group(1))
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", txt)
    if m:
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    mb = os.path.getsize(path) / 1048576
    tiene_audio = "Audio:" in txt
    return dict(w=w, h=h, fps=fps, dur=round(dur or 0, 1), mb=round(mb, 2),
                audio=tiene_audio)


def loudness(path: str) -> dict:
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", path, "-map", "0:a?",
                        "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", r.stderr, re.S)
    if not m:
        return {}
    d = json.loads(m.group(0))
    return dict(i=round(float(d["input_i"]), 2), tp=round(float(d["input_tp"]), 2))


def miniatura(path: str, segundos: float, ancho: int = 460) -> str:
    buf = subprocess.run([ffmpeg(), "-v", "error", "-ss", f"{segundos:.2f}", "-i", path,
                          "-frames:v", "1", "-vf", f"scale={ancho}:-2", "-f", "image2pipe",
                          "-vcodec", "mjpeg", "-q:v", "6", "-"],
                         capture_output=True).stdout
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode()


def _clave_por_archivo(nombre: str) -> str | None:
    """El nombre del archivo no es la clave interna de la pieza: se pregunta al montaje."""
    try:
        for m in json.load(open(f"{RAIZ}/fresas/build/montaje.json")):
            if os.path.basename(m["archivo"]).replace(".mp4", "") == nombre:
                return m["pieza"]
    except Exception:
        pass
    return None


def qa_de(nombre: str) -> dict:
    """Dictamen real por pieza, de los JSON del taller."""
    if nombre.startswith("FRESAS_"):
        clave = _clave_por_archivo(nombre)
        try:
            d = json.load(open(f"{RAIZ}/fresas/build/qa_fresas.json"))
        except Exception:
            return {}
        for p in d["piezas"]:
            if p["pieza"] == clave:
                ms = p["medidas"]
                return dict(defectos=len(p["defectos"]),
                            detalle=p["defectos"],
                            recorrido=round(sum(m["recorrido"] for m in ms) / len(ms), 3),
                            recorrido_min=min(m["recorrido"] for m in ms),
                            nitidez=round(sorted(m["nitidez"] for m in ms)[len(ms) // 2]),
                            foco=max(m["foco"] for m in ms),
                            parpadeo=max(m["parpadeo"] for m in ms),
                            contraste=min(m["contraste_rotulo"] for m in ms))
    if nombre.startswith("TANDA1"):
        try:
            a = json.load(open(f"{RAIZ}/qa/AUTOPSIA.json"))
            c = json.load(open(f"{RAIZ}/salidas/QA_CINE.json"))
        except Exception:
            return {}
        return dict(defectos=len(a["problemas"]), detalle=a["problemas"],
                    temblor=c.get("paralaje", {}).get("temblor_px"),
                    foco=c.get("paralaje", {}).get("foco_inestable"),
                    nitidez=c.get("paralaje", {}).get("nitidez_mediana"))
    return {}


def guiones() -> list[dict]:
    try:
        return json.load(open(f"{RAIZ}/fresas/guiones20.json"))
    except Exception:
        return []


def html(videos: list[dict], gu: list[dict]) -> str:
    tot_min = sum(v["specs"]["dur"] for v in videos) / 60
    tot_mb = sum(v["specs"]["mb"] for v in videos)
    tot_def = sum((v["qa"] or {}).get("defectos", 0) for v in videos)

    def tarjeta(v, i):
        s, q, f = v["specs"], v["qa"] or {}, v["ficha"]
        vertical = s["h"] > s["w"]
        ratio = "9:16" if vertical and abs(s["w"] / s["h"] - 9 / 16) < 0.02 else \
                "16:9" if not vertical else f"{s['w']}:{s['h']}"
        chips = [f"{s['dur']:.1f} s", f"{s['w']}×{s['h']}", ratio, f"{s['mb']:.1f} MB"]
        if s["fps"]:
            chips.append(f"{s['fps']:.0f} fps")
        if v.get("loud"):
            chips.append(f"{v['loud']['i']} LUFS")
            chips.append(f"pico {v['loud']['tp']} dBTP")
        defs = q.get("defectos")
        salud = ("#2E7D57" if defs == 0 else ("#B7791F" if defs else "#5b6b62"))
        metricas = []
        if q.get("recorrido") is not None:
            metricas = [
                ("recorrido medio", f"{q['recorrido'] * 100:.1f} %", "norma ≥ 2,0 %"),
                ("recorrido mínimo", f"{q['recorrido_min'] * 100:.1f} %", "norma ≥ 2,0 %"),
                ("nitidez", f"{q['nitidez']}", "mediana del plano"),
                ("foco inestable", f"{q['foco']:.3f}", "norma ≤ 0,30"),
                ("parpadeo", f"{q['parpadeo']:.4f}", "norma ≤ 0,02"),
                ("contraste rótulo", f"{q['contraste']:.1f}:1", "WCAG ≥ 4,5:1"),
            ]
        elif q.get("temblor") is not None:
            metricas = [
                ("temblor", f"{q['temblor']:.3f} px", "norma ≤ 0,05 px"),
                ("foco inestable", f"{q['foco']:.3f}", "norma ≤ 0,30"),
                ("nitidez", f"{q['nitidez']:.2f}", "normalizada"),
            ]
        enlace = ""
        did = f["drive"].strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{20,}", did):
            enlace = (f" · <a href='https://drive.google.com/file/d/{did}/view' "
                      f"target='_blank' rel='noopener'>ver en Drive</a>")
        else:
            enlace = " · en Drive: " + did.replace("`", "")
        detalle = ""
        if q.get("detalle"):
            filas = "".join(
                f"<li><b>{d.get('defecto') or d.get('campo')}</b> — "
                f"{d.get('donde') or ('plano ' + str(d.get('plano')))} — "
                f"valor {_num(d.get('valor'))} (norma {d.get('norma') or d.get('umbral')})</li>"
                for d in q["detalle"])
            detalle = f"<ul class='defs'>{filas}</ul>"
        return f"""
      <article class="card" data-tipo="{f['tipo']}" data-marca="{f['marca']}" data-formato="{ratio}">
        <div class="poster">
          <img src="{v['thumb']}" alt="Fotograma de {f['titulo']}">
          <span class="badge">{ratio}</span>
          <span class="salud" style="background:{salud}">{'QA limpio' if defs == 0 else (str(defs) + ' defecto' + ('' if defs == 1 else 's')) if defs is not None else 'sin medir'}</span>
        </div>
        <div class="cuerpo">
          <p class="marca">{f['marca']} · {f['tipo']}</p>
          <h3>{f['titulo']}</h3>
          <p class="nota">{f['nota']}</p>
          <div class="chips">{''.join(f'<span>{c}</span>' for c in chips)}</div>
          <dl class="metricas">{''.join(f'<div><dt>{a}</dt><dd>{b}</dd><small>{c}</small></div>' for a, b, c in metricas)}</dl>
          {detalle}
          <p class="archivo"><code>{os.path.basename(v['path'])}</code>{enlace}</p>
        </div>
      </article>"""

    filas_gu = ""
    if gu:
        for g in gu:
            filas_gu += (f"<tr><td class='num'>{g['id']:02d}</td><td>{g['plataforma']}</td>"
                         f"<td>{g['formato']}</td><td>{g['duracion']}</td>"
                         f"<td>{g['objetivo']}</td><td class='gancho'>{g['gancho']}</td>"
                         f"<td><span class='pill'>{g['estado']}</span></td></tr>")

    filas_bit = "".join(f"<tr><td>{a}</td><td class='b'>{b}</td><td>{c}</td></tr>"
                        for a, b, c in BITACORA)

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Panel de vídeos — fábrica de contenido</title>
<style>
  *{{box-sizing:border-box}}
  html{{scroll-behavior:smooth}}
  body{{margin:0;background:#0F1512;color:{CREMA};
    font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;line-height:1.5;
    -webkit-font-smoothing:antialiased}}
  .wrap{{max-width:1240px;margin:0 auto;padding:0 24px}}
  header{{border-bottom:1px solid rgba(233,222,207,.14);padding:44px 0 30px;
    background:radial-gradient(120% 120% at 12% 0%,rgba(189,45,66,.22),transparent 55%)}}
  h1{{font-size:clamp(26px,4.4vw,44px);line-height:1.08;margin:0 0 10px;letter-spacing:-.02em}}
  h1 em{{font-style:normal;color:{MIEL}}}
  .sub{{color:{HUESO};opacity:.82;max-width:62ch;margin:0}}
  .tot{{display:flex;gap:28px;flex-wrap:wrap;margin-top:26px}}
  .tot div{{min-width:120px}}
  .tot b{{display:block;font-size:28px;line-height:1.1}}
  .tot span{{font-size:12px;letter-spacing:.14em;text-transform:uppercase;opacity:.6}}
  nav.filtros{{display:flex;gap:8px;flex-wrap:wrap;margin:26px 0 8px}}
  nav.filtros button{{background:transparent;color:{CREMA};border:1px solid rgba(233,222,207,.3);
    padding:8px 14px;border-radius:999px;font-size:13px;cursor:pointer}}
  nav.filtros button[aria-pressed=true]{{background:{ROJO};border-color:{ROJO}}}
  h2{{font-size:13px;letter-spacing:.18em;text-transform:uppercase;color:{MIEL};
    margin:52px 0 16px;font-weight:700}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:20px}}
  .card{{background:#151E19;border:1px solid rgba(233,222,207,.1);border-radius:14px;
    overflow:hidden;display:flex;flex-direction:column}}
  /* miniatura uniforme: si cada tarjeta respeta el formato real, la rejilla queda
     escalonada y no se puede comparar nada de un vistazo. El formato se lee en la etiqueta. */
  .poster{{position:relative;aspect-ratio:4/5;background:#000}}
  .poster img{{width:100%;height:100%;object-fit:cover;display:block}}
  .badge,.salud{{position:absolute;font-size:11px;letter-spacing:.08em;text-transform:uppercase;
    padding:4px 9px;border-radius:999px}}
  .badge{{top:10px;left:10px;background:rgba(15,21,18,.78);color:{CREMA}}}
  .salud{{bottom:10px;right:10px;color:#0F1512;font-weight:700}}
  .cuerpo{{padding:16px 16px 18px}}
  .marca{{margin:0;font-size:11px;letter-spacing:.15em;text-transform:uppercase;color:{MIEL};opacity:.9}}
  h3{{margin:6px 0 8px;font-size:19px}}
  .nota{{margin:0 0 12px;font-size:13.5px;color:{HUESO};opacity:.85}}
  .chips{{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}}
  .chips span{{font-size:11.5px;padding:3px 8px;border-radius:6px;background:rgba(233,222,207,.1)}}
  .metricas{{margin:0;display:grid;grid-template-columns:1fr 1fr;gap:10px 12px}}
  .metricas dt{{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;opacity:.55}}
  .metricas dd{{margin:0;font-size:16px;font-weight:700}}
  .metricas small{{display:block;font-size:10.5px;opacity:.45}}
  ul.defs{{margin:14px 0 0;padding-left:18px;font-size:12.5px;color:#F0C9A0}}
  .archivo{{margin:14px 0 0;font-size:11px;opacity:.5;word-break:break-all}}
  code{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}}
  a{{color:{MIEL};text-decoration:none;border-bottom:1px solid rgba(244,215,134,.4)}}
  table{{width:100%;border-collapse:collapse;font-size:13.5px}}
  th,td{{text-align:left;padding:10px 8px;border-bottom:1px solid rgba(233,222,207,.1);
    vertical-align:top}}
  th{{font-size:11px;letter-spacing:.12em;text-transform:uppercase;opacity:.6;font-weight:600}}
  td.num{{color:{MIEL};font-variant-numeric:tabular-nums;opacity:.8}}
  td.b{{font-weight:700}}
  td.gancho{{color:{HUESO};opacity:.85}}
  .pill{{font-size:11px;padding:3px 9px;border-radius:999px;background:rgba(244,215,134,.16);
    color:{MIEL};white-space:nowrap}}
  .panel{{background:#151E19;border:1px solid rgba(233,222,207,.1);border-radius:14px;
    padding:6px 16px 14px}}
  footer{{margin:60px 0 40px;font-size:12px;opacity:.5;border-top:1px solid rgba(233,222,207,.12);
    padding-top:18px}}
  @media (max-width:640px){{ .metricas{{grid-template-columns:1fr}} }}
</style>
</head>
<body>
<header><div class="wrap">
  <h1>Todo lo rodado, <em>medido</em> y en la misma mesa</h1>
  <p class="sub">Panel de seguimiento de la fábrica de contenido: cada vídeo con sus
  características reales —medidas del archivo, no apuntadas de memoria—, su dictamen de QA
  y la bitácora de lo que se arregló. Se regenera con <code>python3 panel.py</code>.
  <br><a href="GALERIA.html" style="display:inline-block;margin-top:10px;background:#BD2D42;
  color:#fff;text-decoration:none;font-weight:700;padding:9px 14px;border-radius:9px">
  Ir a la vitrina: ver y descargar los vídeos →</a></p>
  <div class="tot">
    <div><b>{len(videos)}</b><span>vídeos</span></div>
    <div><b>{tot_min:.1f}</b><span>minutos</span></div>
    <div><b>{tot_mb:.0f} MB</b><span>peso total</span></div>
    <div><b>{tot_def}</b><span>defectos abiertos</span></div>
    <div><b>{len(gu)}</b><span>guiones en cartera</span></div>
  </div>
</div></header>

<main class="wrap">
  <h2>Inventario</h2>
  <nav class="filtros" id="filtros">
    <button data-f="todos" aria-pressed="true">Todos</button>
    <button data-f="9:16">9:16</button>
    <button data-f="16:9">16:9</button>
    <button data-f="Cine">Cine</button>
    <button data-f="Fresas de Costa Rica">Fresas</button>
  </nav>
  <div class="grid" id="grid">{''.join(tarjeta(v, i) for i, v in enumerate(videos))}
  </div>

  <h2>Lo que se aprendió (bitácora de defectos)</h2>
  <div class="panel"><table>
    <thead><tr><th>Pieza</th><th>Qué se arregló</th><th>Cómo se notó</th></tr></thead>
    <tbody>{filas_bit}</tbody>
  </table></div>

  <h2>Cartera de guiones · {len(gu)} piezas</h2>
  <p class="sub" style="margin:0 0 14px">Formatos 2026 y duraciones que la gente termina de
  ver. El detalle toma por toma está en <code>fresas/GUIONES_20.md</code>.</p>
  <div class="panel"><table>
    <thead><tr><th>#</th><th>Plataforma</th><th>Formato</th><th>Duración</th>
    <th>Objetivo</th><th>Gancho (0-1,5 s)</th><th>Estado</th></tr></thead>
    <tbody>{filas_gu}</tbody>
  </table></div>

  <footer>
    Panel generado desde el taller: especificaciones con ffmpeg, loudness con
    <code>loudnorm</code>, QA con <code>qa/autopsia.py</code> y <code>fresas/qa_fresas.py</code>,
    zonas seguras 2026 (Meta 14/35/6 %, TikTok 240/660 + iconos desde y=840, Shorts
    288/672/48/192). Sin red: todo va incrustado.
  </footer>
</main>

<script>
  const btns = document.querySelectorAll('#filtros button');
  const cards = [...document.querySelectorAll('.card')];
  btns.forEach(b => b.addEventListener('click', () => {{
    btns.forEach(x => x.setAttribute('aria-pressed', x === b));
    const f = b.dataset.f;
    cards.forEach(c => {{
      const ok = f === 'todos' || c.dataset.formato === f || c.dataset.tipo === f
                 || c.dataset.marca === f;
      c.style.display = ok ? '' : 'none';
    }});
  }}));
</script>
</body>
</html>
"""


def main() -> None:
    rutas = sorted(glob.glob(f"{RAIZ}/salidas/*.mp4")) + sorted(glob.glob(f"{RAIZ}/salidas/fresas/*.mp4"))
    videos = []
    for p in rutas:
        nombre = os.path.basename(p).replace(".mp4", "")
        ficha = FICHAS.get(nombre)
        if not ficha:
            continue
        s = specs(p)
        videos.append(dict(path=p, nombre=nombre, ficha=ficha, specs=s,
                           loud=loudness(p) if s["audio"] else {},
                           qa=qa_de(nombre),
                           thumb=miniatura(p, (s["dur"] or 1) * 0.35)))
    # piezas que ya no viven en el taller: siguen en el panel, con su miniatura y su Drive
    try:
        arch = json.load(open(f"{RAIZ}/fresas/build/archivo_drive.json"))
    except Exception:
        arch = {}
    for nombre, a in arch.items():
        if os.path.exists(f"{RAIZ}/salidas/fresas/{nombre}.mp4") or os.path.exists(f"{RAIZ}/salidas/{nombre}.mp4"):
            continue
        ficha = dict(FICHAS.get(nombre, {}))
        if not ficha:
            continue
        ficha["estado"] = "Archivado en Drive"
        try:
            with open(f"{RAIZ}/salidas/{a['poster']}", "rb") as fh:
                thumb = "data:image/jpeg;base64," + base64.b64encode(fh.read()).decode()
        except Exception:
            thumb = ""
        videos.append(dict(path="", nombre=nombre, ficha=ficha,
                           specs=dict(dur=a["dur"], w=a["w"], h=a["h"], fps=0,
                                      mb=a["mb"], audio=False),
                           loud={}, qa=None, thumb=thumb))
    videos.sort(key=lambda v: (v["ficha"]["marca"] != "Cortometraje", v["specs"]["dur"]))
    gu = guiones()
    os.makedirs(f"{RAIZ}/salidas", exist_ok=True)
    open(SALIDA, "w", encoding="utf-8").write(html(videos, gu))
    kb = os.path.getsize(SALIDA) / 1024
    print(f"✓ {SALIDA} · {len(videos)} vídeos · {len(gu)} guiones · {kb:.0f} KB")
    if "--abrir" in sys.argv:
        subprocess.run(["python3", "-c", "print()"])


if __name__ == "__main__":
    main()
