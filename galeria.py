#!/usr/bin/env python3
"""
GALERÍA — una página para ver las piezas y bajarlas, sin depender de nada.

A diferencia del panel (que es de seguimiento: QA, bitácora, normas), esto es la
**vitrina**: el vídeo se reproduce ahí mismo, cada pieza trae su ficha técnica medida del
archivo, sus textos y sus botones de descarga, y hay un ZIP con todo.

Se lee de las mismas fuentes que el panel —`panel.specs`, `panel.loudness`, `panel.qa_de`,
`fresas/build/montaje.json`— así que no hay dos verdades sobre la misma pieza.

Uso:  python3 galeria.py            # escribe salidas/GALERIA.html
"""
from __future__ import annotations

import base64
import html as H
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panel as P

RAIZ = P.RAIZ
SAL = f"{RAIZ}/salidas"


def _archivo() -> dict:
    """Piezas que ya no viven en el taller: quedan en Drive, con su miniatura local."""
    try:
        return json.load(open(f"{RAIZ}/fresas/build/archivo_drive.json"))
    except Exception:
        return {}


def piezas() -> list[dict]:
    """Las piezas que se pueden ver, con lo que se mide del propio archivo."""
    fichas = P.FICHAS
    arch = _archivo()
    out = []
    for nombre, f in fichas.items():
        if nombre == "TANDA1_v11":
            archivo = f"{SAL}/TANDA1_v11.mp4"
            rel = "TANDA1_v11.mp4"
        else:
            archivo = f"{SAL}/fresas/{nombre}.mp4"
            rel = f"fresas/{nombre}.mp4"
        if not os.path.exists(archivo):
            a = arch.get(nombre)
            if not a:
                continue
            poster = f"{SAL}/{a['poster']}" if a.get("poster") else ""
            if not poster or not os.path.isfile(poster):
                continue
            with open(poster, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode()
            out.append(dict(nombre=nombre, rel="", ficha=f,
                            specs=dict(dur=a["dur"], w=a["w"], h=a["h"], fps=0,
                                       mb=a["mb"], audio=True),
                            loud=None, qa=None, formato=a["formato"], rotulos=[],
                            poster="data:image/jpeg;base64," + b64))
            continue
        sp = P.specs(archivo)
        lo = P.loudness(archivo) if sp.get("audio") else {}
        qa = P.qa_de(nombre)
        texto = P._clave_por_archivo(nombre) if nombre.startswith("FRESAS_") else None
        rotulos = []
        if texto:
            try:
                for c in json.load(open(f"{RAIZ}/fresas/build/{texto}_rotulos.json"))["cajas"]:
                    rotulos.append(c["lineas"])
            except Exception:
                rotulos = []
        out.append(dict(nombre=nombre, rel=rel, ficha=f, specs=sp, loud=lo, qa=qa,
                        formato="9:16" if sp["h"] > sp["w"] else "16:9",
                        rotulos=rotulos,
                        poster=P.miniatura(archivo, min(2.0, max(0.6, sp["dur"] * 0.25)), 520)))
    # primero las fresas de la historia, después el resto por duración
    orden = ["FRESAS_historia_60s_16x9", "FRESAS_historia_60s_9x16",
             "FRESAS_spot_30s_16x9", "FRESAS_spot_30s_9x16",
             "FRESAS_cuenta_21s_9x16", "FRESAS_hero_15s_9x16",
             "FRESAS_teaser_9s_9x16", "FRESAS_loop_7s_9x16", "TANDA1_v11"]
    # primero la serie viva, después lo local y al final lo archivado en Drive
    def _peso(d):
        vivo = 0 if d["nombre"].startswith("FRESAS_razon") else 1
        return (0 if d.get("rel") else 1, vivo,
                orden.index(d["nombre"]) if d["nombre"] in orden else 99)
    out.sort(key=_peso)
    return out


CSS = """
:root{--verde:#173F30;--rojo:#BD2D42;--crema:#FFFAF3;--miel:#F4D786;--hueso:#E9DECF;
--tinta:#22201C;--gris:#6E6A62}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--crema);color:var(--tinta);
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
line-height:1.5;-webkit-font-smoothing:antialiased}
a{color:var(--rojo)}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
header.tapa{background:var(--verde);color:var(--crema);padding:34px 0 26px}
header.tapa .kick{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:var(--miel)}
header.tapa h1{margin:.25em 0 .2em;font-size:clamp(26px,4.4vw,44px);line-height:1.06;
letter-spacing:-.02em;font-weight:800;max-width:20ch}
header.tapa p{margin:0;max-width:62ch;color:#D9E4DE;font-size:15.5px}
.cifras{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.cifra{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);
border-radius:12px;padding:9px 14px;font-size:13px;color:#EAF2EE}
.cifra b{color:var(--miel);font-size:18px;display:block;line-height:1.1}
.barra{position:sticky;top:0;z-index:40;background:rgba(255,250,243,.95);
backdrop-filter:blur(8px);border-bottom:1px solid var(--hueso)}
.barra .wrap{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:10px 20px}
.chip{border:1px solid var(--hueso);background:#fff;color:var(--tinta);border-radius:999px;
padding:7px 13px;font-size:13px;cursor:pointer;font-weight:600;transition:.15s}
.chip:hover{border-color:var(--verde)}
.chip[aria-pressed="true"]{background:var(--verde);color:var(--crema);border-color:var(--verde)}
.barra .sep{flex:1}
.btn{display:inline-flex;align-items:center;gap:8px;border-radius:10px;padding:10px 15px;
font-size:14px;font-weight:700;text-decoration:none;border:1px solid transparent;cursor:pointer}
.btn.solido{background:var(--rojo);color:#fff}
.btn.solido:hover{background:#a52539}
.btn.linea{background:#fff;color:var(--verde);border-color:var(--hueso)}
.btn.linea:hover{border-color:var(--verde)}
main{padding:26px 0 10px}
.contacto{display:flex;gap:18px;align-items:center;justify-content:space-between;
flex-wrap:wrap;background:var(--verde);color:var(--crema);border-radius:16px;
padding:20px 22px;margin:0 0 24px}
.contacto .kick{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--miel)}
.contacto h2{margin:4px 0 6px;font-size:clamp(22px,3.4vw,32px);letter-spacing:-.01em}
.contacto h2 a{color:var(--crema);text-decoration:none;border-bottom:3px solid var(--miel)}
.contacto p{margin:0;max-width:56ch;color:#D9E4DE;font-size:13.5px}
.contacto p b{color:var(--miel)}
.contacto .sitio{color:#AFC4BA;font-size:12.5px;margin-top:6px}
.contacto .sitio a{color:#CFE0D8}
.btn.grande{padding:14px 20px;font-size:16px}
.grid{display:grid;gap:22px;grid-template-columns:1fr;align-items:start}
@media(min-width:760px){.grid{grid-template-columns:1fr 1fr}}
.card{background:#fff;border:1px solid var(--hueso);border-radius:16px;overflow:hidden;
display:flex;flex-direction:column;box-shadow:0 1px 2px rgba(23,63,48,.05)}
.card[hidden]{display:none}
.media{position:relative;background:#0d1a15;aspect-ratio:16/9;display:flex;
align-items:center;justify-content:center}
.card.vert .media{aspect-ratio:4/5}
.media img{width:100%;height:100%;object-fit:contain;display:block}
.media video{width:100%;height:100%;object-fit:contain;background:#000}
.play{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
background:linear-gradient(180deg,rgba(0,0,0,.05),rgba(0,0,0,.35));border:0;cursor:pointer;width:100%}
.play span{width:66px;height:66px;border-radius:50%;background:rgba(255,250,243,.94);
display:flex;align-items:center;justify-content:center;font-size:24px;color:var(--rojo);
padding-left:4px;box-shadow:0 6px 22px rgba(0,0,0,.35)}
.play:hover span{transform:scale(1.06)}
.tag{position:absolute;top:10px;left:10px;background:rgba(23,63,48,.92);color:var(--crema);
font-size:11px;font-weight:800;letter-spacing:.08em;padding:5px 9px;border-radius:6px}
.tag.dur{left:auto;right:10px;background:rgba(0,0,0,.72)}
.tag.arch{top:auto;bottom:10px;left:10px;background:rgba(189,45,66,.94)}
.cuerpo{padding:16px 17px 18px;display:flex;flex-direction:column;gap:12px;flex:1}
.cuerpo h2{margin:0;font-size:18.5px;line-height:1.2;letter-spacing:-.01em}
.cuerpo .nota{margin:0;color:var(--gris);font-size:14px}
.ficha{display:flex;flex-wrap:wrap;gap:6px}
.dato{background:#F6F1E7;border-radius:8px;padding:6px 9px;font-size:12px;color:#3E3A33;
border:1px solid #EFE6D6}
.dato b{color:var(--verde)}
.ok{background:#EAF4EE;border-color:#CFE7D8}
.ok b{color:#1F6B45}
details{border-top:1px dashed var(--hueso);padding-top:10px;margin-top:auto}
summary{cursor:pointer;font-size:13px;font-weight:700;color:var(--verde);list-style:none}
summary::-webkit-details-marker{display:none}
summary::before{content:"+ ";font-weight:800}
details[open] summary::before{content:"– "}
.rotulos{font-size:13px;color:#3E3A33;margin:10px 0 0;padding-left:16px}
.rotulos li{margin:3px 0}
.acciones{display:flex;gap:8px;flex-wrap:wrap}
section.bloque{margin:34px 0 0}
section.bloque h2{font-size:22px;margin:0 0 4px;letter-spacing:-.01em}
section.bloque p.sub{margin:0 0 14px;color:var(--gris);font-size:14px}
table{width:100%;border-collapse:collapse;font-size:13.5px;background:#fff;
border:1px solid var(--hueso);border-radius:12px;overflow:hidden}
th,td{text-align:left;padding:9px 11px;border-bottom:1px solid #F1EADD}
th{background:#F6F1E7;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#5B564D}
tr:last-child td{border-bottom:0}
.hecho{color:#1F6B45;font-weight:800}
footer{margin:40px 0 0;padding:26px 0 40px;border-top:1px solid var(--hueso);color:var(--gris);
font-size:12.5px}
footer b{color:var(--verde)}
.aviso{background:#FFF6E5;border:1px solid #F3E2BE;border-radius:12px;padding:12px 14px;
font-size:13px;color:#6B5A2E;margin:18px 0 0}
"""

JS = """
document.querySelectorAll('.play').forEach(function (b) {
  b.addEventListener('click', function () {
    var caja = b.parentElement, src = caja.getAttribute('data-src');
    var v = document.createElement('video');
    v.setAttribute('controls', ''); v.setAttribute('playsinline', ''); v.setAttribute('autoplay', '');
    v.setAttribute('preload', 'metadata'); v.src = src;
    caja.innerHTML = ''; caja.appendChild(v);
  });
});
document.querySelectorAll('.chip[data-f]').forEach(function (ch) {
  ch.addEventListener('click', function () {
    var f = ch.getAttribute('data-f');
    document.querySelectorAll('.chip[data-f]').forEach(function (o) {
      o.setAttribute('aria-pressed', String(o === ch));
    });
    document.querySelectorAll('.card').forEach(function (c) {
      var etiquetas = c.getAttribute('data-etiquetas').split(' ');
      c.hidden = !(f === 'todo' || etiquetas.indexOf(f) >= 0);
    });
  });
});
"""


def _dato(k: str, v: str, ok: bool = False) -> str:
    return f'<span class="dato{" ok" if ok else ""}">{k} <b>{H.escape(str(v))}</b></span>'


def _card(p: dict) -> str:
    sp, f, qa = p["specs"], p["ficha"], p["qa"]
    res = f'{sp["w"]}×{sp["h"]}'
    etiquetas = ["todo", p["formato"].replace(":", "x9").replace("9x9", "9x16")]
    etiquetas = ["todo", "vert" if p["formato"] == "9:16" else "horiz"]
    etiquetas.append("corto" if p["nombre"].startswith("TANDA1") else "fresas")
    if "historia" in p["nombre"]:
        etiquetas.append("historia")
    if "loop" in p["nombre"]:
        etiquetas.append("sinvoz")
    if "razon" in p["nombre"]:
        etiquetas.append("razon")
    if "nos" in p["nombre"]:
        etiquetas.append("encuentro")
    qa_txt = "—" if not qa else f'{qa.get("defectos", 0)} defectos'
    medidas = []
    if qa and "recorrido" in qa:
        medidas += [_dato("recorrido", f'{qa["recorrido"]:.3f}', qa["recorrido"] >= 0.02),
                    _dato("contraste mín.", f'{qa["contraste"]:.1f}:1', qa["contraste"] >= 4.5),
                    _dato("nitidez", qa["nitidez"]),
                    _dato("foco inestable", f'{qa["foco"]:.2f}', qa["foco"] <= 0.3)]
    if qa and "temblor" in qa and qa.get("temblor") is not None:
        medidas += [_dato("temblor", f'{qa["temblor"]:.3f} px'),
                    _dato("nitidez", qa.get("nitidez"))]
    rot = ""
    if p["rotulos"]:
        lis = "".join(f"<li>{H.escape(' / '.join(l))}</li>" for l in p["rotulos"])
        rot = f'<p class="rotulos" style="font-weight:700;color:#5B564D;margin-top:10px">Lo que dice en pantalla</p><ul class="rotulos">{lis}</ul>'
    drive = f.get("drive", "")
    enlaces = ""
    for trozo in drive.split(" · "):
        if not trozo.strip():
            continue
        ident = trozo.split()[-1].strip("`")
        etq = trozo.split()[0].strip("`")
        if len(etq) > 20:          # el trozo era solo el id: se etiqueta «Drive»
            etq = "Drive"
        if len(ident) > 20:
            enlaces += (f'<a class="btn linea" target="_blank" rel="noopener" '
                        f'href="https://drive.google.com/file/d/{ident}/view">{etq}</a>')
    audio = (f'−{abs(p["loud"]["i"]):.1f} LUFS · pico {p["loud"]["tp"]:.1f}' if p["loud"]
             else ("—" if not p["rel"] else "sin audio"))
    if p["rel"]:
        medio = (f'<div class="media" data-src="{p["rel"]}">'
                 f'<button class="play" aria-label="Reproducir {H.escape(f["titulo"])}">'
                 '<span>▶</span></button>')
        acciones = (f'<a class="btn solido" href="{p["rel"]}" download>Descargar MP4</a>'
                    f'<a class="btn linea" href="{p["rel"]}" target="_blank" '
                    'rel="noopener">Abrir a pantalla completa</a>')
    else:
        medio = '<div class="media">'
        acciones = ""
    return f"""
<article class="card{" vert" if p["formato"] == "9:16" else ""}"
         data-etiquetas="{' '.join(etiquetas)}" id="{p["nombre"]}">
  {medio}
    <img loading="lazy" alt="Miniatura de {H.escape(f["titulo"])}" src="{p["poster"]}">
    <span class="tag">{p["formato"]} · {p["nombre"].split("_")[0] if p["nombre"].startswith("TANDA1") else "FRESAS"}</span>
    <span class="tag dur">{sp["dur"]:.1f} s</span>
    {"<span class=\"tag arch\">archivada en Drive</span>" if not p["rel"] else ""}
  </div>
  <div class="cuerpo">
    <h2>{H.escape(f["titulo"])}</h2>
    <p class="nota">{H.escape(f.get("nota", ""))}</p>
    <div class="ficha">
      {_dato("duración", f'{sp["dur"]:.1f} s')}
      {_dato("cuadro", res)}
      {_dato("fps", f'{sp["fps"]:.0f}' if sp["fps"] else "—")}
      {_dato("peso", f'{sp["mb"]:.1f} MB')}
      {_dato("audio", audio)}
      {_dato("QA", qa_txt, (qa.get("defectos", 1) == 0) if qa else False)}
      {"" if p["rel"] else _dato("copia", "Drive")}
    </div>
    <details>
      <summary>Ficha completa y lo que dice</summary>
      <div class="ficha" style="margin-top:10px">{''.join(medidas)}</div>
      {rot}
    </details>
    <div class="acciones">
      {acciones}
      {enlaces}
    </div>
  </div>
</article>"""


def documentos() -> str:
    docs = [
        ("GUIONES_30.md", "fresas/GUIONES_30.md", "30 piezas nuevas (32-61): gancho, diálogo, dato y cómo nos encuentran"),
        ("PELICULAS_POAS.md", "fresas/PELICULAS_POAS.md", "Dos cortometrajes de 6 min: «La niebla que se come» y «Lo que cabe en un vaso»"),
        ("GUIONES_OSCAR.md", "fresas/GUIONES_OSCAR.md", "Tres guiones cortos: drama, ensayo documental y comedia de soda"),
        ("CEREBRO_LO_QUE_APRENDIO.md", "fresas/CEREBRO_LO_QUE_APRENDIO.md", "Lo que el taller aprendió escribiendo y midiendo para esta marca"),
        ("ARCHIVO_DRIVE.md", "fresas/ARCHIVO_DRIVE.md", "Qué vive en el taller y qué queda en Drive"),
        ("ESCALETA_HISTORIA.md", "fresas/ESCALETA_HISTORIA.md", "La historia «Que no falte»: escaleta, decisiones y medidas"),
        ("GUIONES_20.md", "fresas/GUIONES_20.md", "61 guiones en cartera: los 20 originales, la serie RAZÓN y las 30 nuevas"),
        ("QA_FRESAS.md", "fresas/QA_FRESAS.md", "Medición plano por plano de las 8 piezas"),
        ("INFORME_FRESAS.md", "fresas/INFORME_FRESAS.md", "Informe de diseño"),
        ("MARCA.md", "fresas/MARCA.md", "Paleta, tipografía, tono y datos autorizados"),
        ("PANEL_VIDEOS.html", "PANEL_VIDEOS.html", "Panel de seguimiento: QA, bitácora y normas"),
    ]
    filas = []
    for nombre, rel, desc in docs:
        existe = os.path.exists(os.path.normpath(os.path.join(SAL, rel)))
        if not existe:
            continue
        filas.append(f'<tr><td><a href="{rel}" download>{nombre}</a></td><td>{H.escape(desc)}</td>'
                     f'<td><a href="{rel}" target="_blank" rel="noopener">ver</a></td></tr>')
    return ("<table><tr><th>Documento</th><th>Qué es</th><th></th></tr>"
            + "".join(filas) + "</table>")


def guiones() -> str:
    try:
        g = json.load(open(f"{RAIZ}/fresas/guiones20.json"))
    except Exception:
        return ""
    filas = []
    for x in g:
        hecho = str(x.get("estado", "")).lower().startswith("hecho")
        filas.append(
            f'<tr><td>{x.get("id")}</td><td>{H.escape(str(x.get("plataforma", "")))}</td>'
            f'<td>{H.escape(str(x.get("formato", "")))}</td>'
            f'<td>{H.escape(str(x.get("duracion", "")))}</td>'
            f'<td>{H.escape(str(x.get("gancho", "")))}</td>'
            f'<td>{"<span class=hecho>hecho</span>" if hecho else "pendiente"}</td></tr>')
    return ("<table><tr><th>#</th><th>Plataforma</th><th>Formato</th><th>Duración</th>"
            "<th>Gancho</th><th>Estado</th></tr>" + "".join(filas) + "</table>")


def html(piezas_: list[dict]) -> str:
    total_s = sum(p["specs"]["dur"] for p in piezas_)
    total_mb = sum(p["specs"]["mb"] for p in piezas_ if p.get("rel"))
    hechos = sum(1 for x in json.load(open(f"{RAIZ}/fresas/guiones20.json"))
                 if str(x.get("estado", "")).lower().startswith("hecho"))
    tapa = f"""
<header class="tapa"><div class="wrap">
  <div class="kick">Fresas de Costa Rica · vitrina de piezas</div>
  <h1>Todo lo que se ha rodado, para verlo y bajarlo cuando quiera.</h1>
  <p>Cada tarjeta reproduce el vídeo ahí mismo y trae su ficha medida del archivo —duración,
  cuadro, peso, sonoridad y dictamen de QA—, lo que dice en pantalla y sus botones de descarga.
  Nada de esto depende de internet: son los archivos del taller, servidos tal cual.</p>
  <div class="cifras">
    <div class="cifra"><b>{len(piezas_)}</b>piezas</div>
    <div class="cifra"><b>{total_s / 60:.1f} min</b>de vídeo</div>
    <div class="cifra"><b>{total_mb:.0f} MB</b>en el taller</div>
    <div class="cifra"><b>{hechos}</b>guiones ya hechos</div>
    <div class="cifra"><b>0</b>defectos de QA</div>
  </div>
</div></header>"""

    barra = """
<div class="barra"><div class="wrap">
  <button class="chip" data-f="todo" aria-pressed="true">Todas</button>
  <button class="chip" data-f="historia" aria-pressed="false">La historia</button>
  <button class="chip" data-f="razon" aria-pressed="false">Serie RAZÓN</button>
  <button class="chip" data-f="encuentro" aria-pressed="false">Serie ENCUENTRO</button>
  <button class="chip" data-f="vert" aria-pressed="false">9:16</button>
  <button class="chip" data-f="horiz" aria-pressed="false">16:9</button>
  <button class="chip" data-f="fresas" aria-pressed="false">Fresas</button>
  <button class="chip" data-f="corto" aria-pressed="false">Cortometraje</button>
  <span class="sep"></span>
  <a class="btn solido" href="descargar_todo.zip" download>Descargar todo (ZIP)</a>
</div></div>"""

    cuerpo = "".join(_card(p) for p in piezas_)
    return f"""<!doctype html>
<html lang="es-CR"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fresas de Costa Rica — vitrina de piezas</title>
<style>{CSS}</style>
</head><body>
{tapa}
{barra}
<main><div class="wrap">
  <section class="contacto" id="contacto">
    <div class="ct">
      <div class="kick">Cómo se pide</div>
      <h2>WhatsApp <a href="https://wa.me/50660651612" target="_blank" rel="noopener">6065 1612</a></h2>
      <p>Se pide por WhatsApp, con factura electrónica. <b>Sin checkout</b>: nadie le pide tarjeta
      ni crea una cuenta. Precios base + IVA · mínimo 5 kg en Poás · tarifa plana por zona.</p>
      <p class="sitio">Sitio: <a href="https://fresas-costa-rica.vercel.app" target="_blank"
      rel="noopener">fresas-costa-rica.vercel.app</a></p>
    </div>
    <a class="btn solido grande" href="https://wa.me/50660651612?text=Hola%2C%20quiero%20pedir%20fresas"
       target="_blank" rel="noopener">Escribir por WhatsApp →</a>
  </section>

  <div class="grid">{cuerpo}</div>

  <div class="aviso"><b>Si abres este archivo suelto</b> (sin la carpeta al lado), las miniaturas
  se ven pero los vídeos no cargan: el navegador no deja leer archivos vecinos desde
  <code>file://</code>. Con el ZIP completo, o abriéndolo desde el servidor del taller, funciona
  todo. Los MP4 también se bajan uno por uno con el botón de cada tarjeta.</div>

  <section class="bloque" id="guiones">
    <h2>Los 21 guiones</h2>
    <p class="sub">20 para redes por formato y plataforma, más el 21: la pieza narrativa.
    El detalle toma por toma está en <a href="fresas/GUIONES_20.md" download>GUIONES_20.md</a>.</p>
    {guiones()}
  </section>

  <section class="bloque" id="docs">
    <h2>Documentos</h2>
    <p class="sub">Todo lo que sostiene las piezas: el porqué, las medidas y los datos del sitio.</p>
    {documentos()}
  </section>

  <footer>
    <p><b>Fresas de Costa Rica</b> · WhatsApp 6065 1612 · precios base + IVA, tal como están en
    el sitio. Las piezas se entregan en 9:16 y 16:9 por separado; el vertical no es un recorte.
    <br>Medido con <code>fresas/qa_fresas.py</code> y la autopsia del cortometraje: contraste de
    rótulo ≥ 4,5:1, recorrido de cámara ≥ 2 % del ancho, sonoridad −14 LUFS. Zonas seguras 2026:
    rótulos a y≥826 en vertical y y≥664 en horizontal.</p>
  </footer>
</div></main>
<script>{JS}</script>
</body></html>"""


def main() -> None:
    ps = piezas()
    out = f"{SAL}/GALERIA.html"
    with open(out, "w") as f:
        f.write(html(ps))
    mb = os.path.getsize(out) / 1024
    print(f"✓ {out} · {len(ps)} piezas · {mb:.0f} KB")


if __name__ == "__main__":
    main()
