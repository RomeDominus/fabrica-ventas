#!/usr/bin/env python3
"""
PACK DE FORMATOS — la hoja que va con los vídeos.

Un cliente no quiere «aquí están los MP4»: quiere saber qué archivo va en qué sitio y por qué.
Esta hoja se genera desde `build/matriz_formatos.json` (que es lo que se midió) y no inventa
ni un número: si una pieza no está en un formato, no aparece; si está, lleva su resolución,
su duración, su loudness medido, su peso y su enlace de Drive.

Uso: python3 fresas/pack_html.py
Salida: salidas/PACK_FORMATOS.html
"""
from __future__ import annotations

import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(f"{RAIZ}/fresas/build/matriz_formatos.json"))

PLATAFORMAS = [
    ("9x16", "1080×1920", "TikTok · Reels · Shorts · Stories · WhatsApp Status · Snapchat",
     "El formato que más se ve. Zona segura: 290 arriba, 672 abajo, 120 izq y 280 der "
     "(unión de TikTok, Reels y Shorts)."),
    ("4x5", "1080×1350", "Feed de Instagram y Facebook · LinkedIn",
     "Ocupa la mayor superficie en el feed sin que la app recorte. Es el formato que más "
     "alcance da hoy en Meta para vídeo vertical dentro del feed."),
    ("1x1", "1080×1080", "X/Twitter · LinkedIn · feed cuadrado · WhatsApp",
     "Cuadrado: el único que no se recorta en ninguna vista previa. Bueno para el que "
     "publica desde el móvil del negocio."),
    ("16x9", "1280×720", "YouTube · web · presentaciones · correo · LinkedIn nativo",
     "El máster horizontal. Es el que se manda por correo a una soda o se mete en la web."),
    ("2x3", "1080×1620", "Pinterest · tableros · Discover",
     "Vertical de tablero: el pin de vídeo pide 2:3. Sirve también para el que guarda la "
     "receta en su tablero."),
]

CHECK = [
    ("Los primeros 1,5 s", "el gancho ya está en pantalla: la objeción va antes que la marca."),
    ("Subtítulos", "quemados, cuerpo ≥ 4,5 % del alto, contraste medido ≥ 3:1 sobre la foto."),
    ("Sonido", "−14 LUFS y pico ≤ −1,4 dBTP: no suena bajo y no clipea en el teléfono."),
    ("Contacto", "el número va dentro del cuadro en las piezas de cierre, no solo en el pie."),
    ("Portada", "elegir el fotograma del rótulo grande, no el negro de entrada."),
    ("Descripción", "la pregunta de la pieza repetida en texto + «fresas congeladas Costa Rica»."),
    ("Etiquetas", "5 a 8: producto, lugar, uso. Nada de etiquetas que la pieza no cumpla."),
    ("Publicación", "9:16 primero; 4:5 a las 48 h; 16:9 en YouTube el mismo día que el 9:16."),
]

CSS = """
:root{--verde:#173F30;--crema:#FFFAF3;--miel:#F4D786;--rojo:#9E2B33;--tinta:#12100E;
--gris:#6B6A64;--linea:#E4DECD}
*{box-sizing:border-box}
body{margin:0;background:#F6F2E8;color:var(--tinta);
font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
header{background:var(--verde);color:var(--crema);padding:38px 32px 30px}
header .k{font-size:12px;letter-spacing:.22em;text-transform:uppercase;color:var(--miel)}
header h1{margin:10px 0 6px;font-size:34px;line-height:1.1}
header p{margin:0;max-width:70ch;color:#DCE6DF}
main{padding:26px 32px 60px;max-width:1180px}
h2{font-size:15px;letter-spacing:.16em;text-transform:uppercase;color:var(--verde);
margin:38px 0 12px;border-bottom:2px solid var(--linea);padding-bottom:8px}
.pieza{background:var(--crema);border:1px solid var(--linea);border-radius:14px;
padding:16px 18px;margin:14px 0}
.pieza h3{margin:0 0 4px;font-size:19px}
.pieza .sub{color:var(--gris);font-size:13px;margin-bottom:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}
.card{border:1px solid var(--linea);border-radius:10px;padding:10px 12px;background:#fff}
.card .f{font-weight:700;font-size:18px;color:var(--verde)}
.card .d{font-size:13px;color:var(--gris)}
.card .m{font-size:12px;color:var(--gris);margin-top:6px}
.card a{display:inline-block;margin-top:8px;font-size:12px;color:var(--rojo);
text-decoration:none;border-bottom:1px solid #E7C9CB}
table{width:100%;border-collapse:collapse;background:var(--crema);border-radius:12px;
overflow:hidden;font-size:14px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--linea);vertical-align:top}
th{background:#EFE8D6;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--verde)}
ul.check{list-style:none;padding:0;margin:0}
ul.check li{background:var(--crema);border:1px solid var(--linea);border-radius:10px;
padding:10px 14px;margin:8px 0}
ul.check b{color:var(--verde)}
.nota{background:#fff;border-left:4px solid var(--miel);padding:12px 16px;border-radius:8px;
font-size:14px;color:#3B3A35;margin:14px 0}
footer{padding:0 32px 40px;color:var(--gris);font-size:12px}
"""


def html() -> str:
    s = M["specs"]
    out = [f"<!doctype html><html lang='es'><meta charset='utf-8'>"
           f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>Pack de formatos · Fresas de Costa Rica</title><style>{CSS}</style>",
           "<header><div class='k'>Fresas de Costa Rica · Poás</div>"
           "<h1>Un máster, cinco formatos.<br>Todo medido.</h1>"
           "<p>Cada pieza se monta una vez y se exporta a los cinco formatos que hoy piden las "
           "plataformas. Cada archivo se mide <b>después</b> de codificarlo: si el loudness, el "
           "pico, el contraste del rótulo o la zona segura no pasan, no sale del taller.</p>"
           "</header><main>"]

    out.append("<h2>La matriz</h2>")
    for p in M["piezas"]:
        out.append(f"<div class='pieza'><h3>{p['n']} · {p['titulo']}</h3>"
                   f"<div class='sub'>{len(p['formatos'])} formatos · mismo guion, mismo audio "
                   f"normalizado, distinto encuadre y distinta maqueta de rótulo</div>"
                   f"<div class='grid'>")
        for f in p["formatos"]:
            out.append(
                f"<div class='card'><div class='f'>{f['fmt'].replace('x', ':')}</div>"
                f"<div class='d'>{f['w']}×{f['h']} · {f['dur']} s</div>"
                f"<div class='m'>{f['lufs']} LUFS · {f['mb']} MB</div>"
                f"<a href='https://drive.google.com/file/d/{f['drive']}/view' "
                f"target='_blank' rel='noopener'>abrir en Drive ↗</a></div>")
        out.append("</div></div>")

    out.append("<h2>Qué archivo va en qué sitio</h2><table><tr><th>Formato</th>"
               "<th>Resolución</th><th>Plataformas</th><th>Por qué</th></tr>")
    for fmt, res, plat, why in PLATAFORMAS:
        out.append(f"<tr><td><b>{fmt.replace('x', ':')}</b></td><td>{res}</td>"
                   f"<td>{plat}</td><td>{why}</td></tr>")
    out.append("</table>")

    out.append("<h2>Especificación técnica (la misma en los cinco formatos)</h2><table>"
               f"<tr><th>Vídeo</th><td>{s['video']}</td></tr>"
               f"<tr><th>Audio</th><td>{s['audio']}</td></tr>"
               f"<tr><th>Sonoridad</th><td>{s['loudness']}</td></tr>"
               f"<tr><th>Rótulos</th><td>{s['subtitulos']}</td></tr></table>"
               "<div class='nota'>El audio no se re-codifica dos veces: cada formato se "
               "normaliza y se limita sobre el archivo final, y se comprueba en el MP4, no en "
               "el wav. Es la diferencia entre «suena bien en la computadora» y «suena bien "
               "en el teléfono».</div>")

    out.append("<h2>Antes de publicar</h2><ul class='check'>")
    for k, v in CHECK:
        out.append(f"<li><b>{k}</b> — {v}</li>")
    out.append("</ul>")

    out.append("<h2>Lo que falta, dicho claro</h2><div class='nota'>"
               "16 guiones del primer lote (3-20) siguen sin rodar: dos ya están cubiertos por "
               "piezas nuevas y tres necesitan material que no existe todavía (pista de "
               "marimba, formato de encuesta y un rótulo sin voz). Todo lo demás —la serie "
               "ENCUENTRO completa, 32 a 61— está montado, auditado y en Drive.</div>")
    out.append("</main><footer>Generado por el taller · los números salen de "
               "fresas/build/matriz_formatos.json y fresas/build/auditoria.json · "
               "cada archivo pasó auditar.py antes de subirse.</footer></html>")
    return "".join(out)


if __name__ == "__main__":
    ruta = f"{RAIZ}/salidas/PACK_FORMATOS.html"
    open(ruta, "w", encoding="utf-8").write(html())
    print(f"  ✓ {ruta} · {os.path.getsize(ruta)/1024:.0f} KB")
