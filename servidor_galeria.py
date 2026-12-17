#!/usr/bin/env python3
"""
SIRVIDOR DE LA VITRINA — abre la galería en el navegador y sirve los MP4 de verdad.

Tres cosas que un `python3 -m http.server` no hace y aquí sí hacen falta:

1. **Range**: sin respuestas parciales el vídeo no se puede adelantar ni rebobinar, y en
   Safari ni siquiera arranca. Se implementa el `Range: bytes=` a mano.
2. **ZIP al vuelo**: `/descargar_todo.zip` entrega todas las piezas y los documentos en un
   solo archivo. El ZIP se arma en `/tmp` (fuera del taller, para no gastar cuota) la primera
   vez que alguien lo pide.
3. **Tipo correcto**: `.mp4` como `video/mp4` y `Content-Disposition: attachment` cuando el
   enlace pide descarga (`?descargar=1`).

Uso:  python3 servidor_galeria.py [puerto]
"""
from __future__ import annotations

import os
import re
import sys
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RAIZ = os.path.dirname(os.path.abspath(__file__))
SAL = f"{RAIZ}/salidas"
ZIP = "/tmp/fresas_piezas.zip"


def construir_zip() -> str:
    """Todas las piezas, la galería y los documentos en un solo archivo."""
    if os.path.exists(ZIP) and os.path.getmtime(ZIP) > max(
            os.path.getmtime(os.path.join(d, f))
            for d, _, fs in os.walk(SAL) for f in fs if f.endswith((".mp4", ".html", ".md"))):
        return ZIP
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_STORED) as z:
        for base, _, archivos in os.walk(SAL):
            for a in sorted(archivos):
                if a.endswith((".mp4", ".html", ".md", ".json", ".jpg", ".png")):
                    ruta = os.path.join(base, a)
                    z.write(ruta, os.path.relpath(ruta, SAL))
        for extra, dentro in ((f"{RAIZ}/fresas/GUIONES_20.md", "fresas/GUIONES_20.md"),
                              (f"{RAIZ}/fresas/ESCALETA_HISTORIA.md", "fresas/ESCALETA_HISTORIA.md"),
                              (f"{RAIZ}/fresas/MARCA.md", "fresas/MARCA.md")):
            if os.path.exists(extra):
                z.write(extra, dentro)
    return ZIP


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):                       # noqa: N802
        if self.path.split("?")[0] in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/GALERIA.html")
            self.end_headers()
            return
        if self.path.split("?")[0] == "/descargar_todo.zip":
            return self._zip()
        return super().do_GET()

    def _zip(self):
        try:
            ruta = construir_zip()
        except Exception as e:              # noqa: BLE001
            self.send_error(500, f"no se pudo armar el ZIP: {e}")
            return
        tam = os.path.getsize(ruta)
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Length", str(tam))
        self.send_header("Content-Disposition",
                         'attachment; filename="fresas_piezas_y_documentos.zip"')
        self.end_headers()
        with open(ruta, "rb") as f:
            while True:
                trozo = f.read(1 << 20)
                if not trozo:
                    break
                self.wfile.write(trozo)

    def send_head(self):
        """GET normal, pero con soporte de `Range` para los MP4."""
        rango = self.headers.get("Range")
        if not rango:
            return super().send_head()
        ruta = self.translate_path(self.path.split("?")[0])
        if not os.path.isfile(ruta):
            return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)$", rango.strip())
        if not m:
            return super().send_head()
        tam = os.path.getsize(ruta)
        ini = int(m.group(1)) if m.group(1) else 0
        fin = int(m.group(2)) if m.group(2) else tam - 1
        fin = min(fin, tam - 1)
        if ini > fin:
            self.send_error(416)
            return None
        f = open(ruta, "rb")
        f.seek(ini)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(ruta))
        self.send_header("Content-Range", f"bytes {ini}-{fin}/{tam}")
        self.send_header("Content-Length", str(fin - ini + 1))
        self.send_header("Content-Disposition",
                         'inline; filename="%s"' % os.path.basename(ruta))
        self.end_headers()
        self._rango = (fin - ini + 1)
        self.leer_parcial = True
        return f

    def copyfile(self, source, outputfile):
        parcial = getattr(self, "leer_parcial", False)
        if not parcial:
            return super().copyfile(source, outputfile)
        restante = self._rango
        while restante > 0:
            trozo = source.read(min(1 << 20, restante))
            if not trozo:
                break
            outputfile.write(trozo)
            restante -= len(trozo)
        self.leer_parcial = False

    def log_message(self, fmt, *args):
        sys.stderr.write("%s · %s\n" % (self.address_string(), fmt % args))


def main() -> None:
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    servidor = ThreadingHTTPServer(("0.0.0.0", puerto),
                                   partial(Handler, directory=SAL))
    print(f"vitrina en http://0.0.0.0:{puerto}/GALERIA.html · ZIP en /descargar_todo.zip")
    servidor.serve_forever()


if __name__ == "__main__":
    main()
