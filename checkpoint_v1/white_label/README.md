# WHITE LABEL · cómo se levanta otro cliente con este mismo sistema

Este kit genera la misma galería cinematográfica (parallax 2.5D, visor con descarga,
hashtags, SEO) para **cualquier** marca, sin tocar el código: solo dos JSON.

## Arranque en 4 pasos

```bash
# 1 · copiar y editar la marca
cp config/marca.json config/cliente.json

# 2 · editar las piezas (una por archivo: poster + vídeo + historia + etiquetas)
cp datos/piezas.json datos/cliente_piezas.json

# 3 · generar
python3 galeria_web.py --config config/cliente.json \
                       --piezas datos/cliente_piezas.json \
                       --salida sitio_cliente/

# 4 · publicar
cd sitio_cliente && zip -r ../cliente.zip index.html robots.txt sitemap.xml thumbs/
# arrastrar el zip en app.netlify.com/drop (o Cloudflare Pages → Upload assets)
```

El resultado es **un `index.html` autocontenido** (pósters en base64, sin CDN, sin fuentes
externas) más `thumbs/`, `robots.txt` y `sitemap.xml`. Pesa ~1,5 MB con 80 piezas.

## Qué hay en esta carpeta

| Archivo | Para qué |
|---|---|
| `galeria_web.py` | El generador. No sabe de ninguna marca: todo entra por JSON. |
| `plantilla.html` | El HTML/CSS/JS con tokens `{{ASI}}`. Se puede tocar sin tocar Python. |
| `config/marca.json` | **Marca**: nombre, claim, sector, colores, textos, contacto, hashtags. |
| `datos/piezas.json` | **Piezas**: título, historia, formato, segundos, etiquetas, póster, vídeo. |
| `FORMULARIO_DATOS.md` | Lo que hay que pedirle al cliente, campo por campo. |
| `PASO_A_PASO.md` | El proceso completo: del formulario al sitio publicado. |
| `datos/posters/` | Ejemplo de pósters (los reales los produce el taller de vídeo). |

## Pieza mínima (una entrada de `datos/piezas.json`)

```json
{
  "id": "p01",
  "titulo": "El lote de hoy",
  "desc": "Cómo se elige el grano que sale hoy y por qué no todo se tuesta igual.",
  "coleccion": "El oficio",
  "formato": "9:16",
  "segundos": 23.4,
  "tags": ["cafedealtura", "lote", "tueste"],
  "poster": "posters/p01.jpg",
  "stream": "https://…/video.mp4",
  "ficha": "https://…",
  "destacada": true
}
```

- `formato`: `9:16`, `16:9`, `4:5`, `1:1` o `2:3` (definen el filtro y la proporción).
- `destacada: true` → tarjeta grande con historia; `false` → tira del archivo.
- `poster`: **obligatorio** y con contraste real. Un póster plano (desviación < 20 sobre gris)
  se descarta solo: mejor menos piezas que cuadros vacíos.
- `stream` / `descarga` / `ficha`: aceptan cualquier URL que sirva el MP4 con soporte de
  rangos (probado con Google Drive: `drive.usercontent.google.com/download?id=…&export=download`).
  Si se dejan vacíos, el visor muestra el póster y el botón de descarga no aparece.

## Reglas que el kit ya cumple (no hay que reimplementarlas)

- Reproduce el MP4 en la página con `<video>` nativo y lo descarga con su nombre.
- Tres niveles: vídeo en local (`videos/`) → URL de stream → póster con botón de respaldo.
- Filtros por formato + buscador sin tildes + estado «sin resultados».
- Visor con teclado (← → Esc), contador de piezas, `prefers-reduced-motion`.
- SEO: `VideoObject` por pieza, OG/Twitter, `robots.txt`, `sitemap.xml`.
- Móvil sin desborde horizontal; tarjetas recortadas a 4:5 en pantalla chica.
- Nada de datos del cliente anterior: la plantilla solo tiene tokens.
