# El motor

Un generador de galerías de vídeo y una memoria que crece. **No sabe de ninguna marca.**
Todo lo que aparece en la página entra por dos archivos JSON que pone el cliente; el mismo
comando sirve para fresas, para una cafetería o para el catálogo de una mueblería.

```
motor/
├── galeria.py         el generador (no se toca para cambiar de cliente)
├── plantilla.html     el diseño, con 50 huecos {{ASI}}
├── aprende.py         el auditor + la memoria
└── aprendizaje/
    ├── reglas.json    las 39 lecciones, clasificadas por quién las aplica
    └── historial.json cada corrida, con lo que salió bien y lo que salió mal
```

## Uso

```bash
cd /home/user

# 1. generar el sitio del cliente
python3 motor/galeria.py \
  --config  clientes/<cliente>/marca.json \
  --piezas  clientes/<cliente>/piezas.json \
  --salida  salidas/<cliente>/

# 2. auditarlo (sale 1 si hay fallas: no se publica con fallas abiertas)
python3 motor/aprende.py --sitio salidas/<cliente> --piezas clientes/<cliente>/piezas.json

# 3. enseñarle algo
python3 motor/aprende.py --aprender "La lección, en una frase que se entienda sola."
```

Los tres argumentos de `galeria.py` son obligatorios a propósito: si falta uno, el motor no
adivina. Adivinar es cómo un kit termina con la marca del cliente anterior.

Para ver el resultado: `cd salidas/<cliente> && python3 -m http.server 8040 --bind 0.0.0.0`
(la galería también funciona abriendo el `index.html` sin servidor, salvo el vídeo de Drive).

## Lo que escribe

| Archivo | Qué es |
|---|---|
| `index.html` | el sitio entero: CSS, JS, miniaturas en base64. Sin red, sin CDN, sin fuentes remotas |
| `thumbs/` | las miniaturas de respaldo, por si el navegador no acepta base64 |
| `robots.txt` | `Allow: /` + la línea del sitemap con el dominio del cliente |
| `sitemap.xml` | la portada + una URL por pieza (`#v-<id>`) |

Peso de referencia: 81 piezas → 1,63 MB de HTML. El techo es 2,5 MB (regla 10, lección del
taller que llegó a 233 MB y perdió 21 archivos).

## El contrato de los datos

### `marca.json`

| Campo | Para qué |
|---|---|
| `marca.nombre` | el nombre en el `<title>`, el JSON-LD y la cabecera |
| `marca.claim` | la línea corta bajo el nombre |
| `marca.sector`, `marca.descripcion` | SEO; la descripción va a OG y al JSON-LD |
| `marca.dominio` | canonical, sitemap y robots |
| `marca.keywords`, `marca.locale`, `marca.locale_og`, `marca.autor` | metaetiquetas |
| `colores` | `verde, fondo, crema, acento, alerta, hueso, gris, linea` (hex; `linea` puede ser rgba) |
| `lugar.corto`, `lugar.largo` | dónde está la marca |
| `contacto.whatsapp_url`, `contacto.whatsapp_texto` | el botón de pedido |
| `textos` | los 25 textos de la página (kicker, h1, hero_p, gal_tit, vacio, aviso, legal…) |
| `hashtags` | lista; el pie y cada ficha toman de ahí |
| `ficha_img` | fotograma de la sección de ficha, relativo a la carpeta del cliente |

Los 25 textos de `textos` son la razón por la que el motor no inventa copy: si un texto falta,
`DEFECTOS` lo rellena con una frase neutra y genérica, y la auditoría lo delata.

### `piezas.json`

```json
{"piezas": [{
  "id": "FRESAS_d04_30s_9x16",
  "titulo": "La merma",
  "desc": "Lo que se pierde cuando la fresa se madura en la gaveta. (≥ 25 caracteres: cuenta de qué trata)",
  "coleccion": "RAZÓN",
  "formato": "9:16",
  "segundos": 30.0,
  "tags": ["merma", "desperdicio", "fresa"],
  "poster": "posters/FRESAS_d04_30s_9x16.jpg",
  "stream": "https://drive.usercontent.google.com/download?id=<ID>&export=download",
  "descarga": "https://drive.google.com/file/d/<ID>/view",
  "ficha": "https://drive.google.com/file/d/<ID>/view",
  "destacada": true
}]}
```

- `poster` y demás rutas son **relativas a la carpeta del JSON de piezas** (no a la del motor).
- `destacada: true` la pone arriba; el resto cae al archivo. Sin `destacada`, todo va al archivo.
- `formato` decide el ancho de la miniatura: `9:16 → 420`, `16:9 → 420`, `4:5 → 400`, `1:1 → 360`, `2:3 → 300`.
- `segundos` es la duración **medida**. Copiarla del nombre del archivo es lo que la regla
  `duracion` caza (lección 26).
- Un póster plano (desviación de luminancia < 20) se descarta y la pieza toma la miniatura de
  otra: no se publica una tarjeta negra. Lección 17.

## Cómo se sirve el vídeo

El HTML no lleva MP4. Cada pieza apunta a Drive:

```python
STREAM_DRIVE = "https://drive.usercontent.google.com/download?id=%s&export=download"
VER_DRIVE    = "https://drive.google.com/file/d/%s/view"
```

Ese endpoint responde `video/mp4` con `Access-Control-Allow-Origin: *` y `accept-ranges: bytes`
(206 con `Range`), que es lo que el `<video>` necesita para buscar dentro del archivo. El
`/uc?export=download` de siempre redirige con 303 y rompe la reproducción; el `/preview` mete un
iframe que no se puede controlar. Lección 37: los MP4 no se copian, se sirven.

## La auditoría

17 reglas, cada una con su porqué en `aprendizaje/reglas.json`. Se corre **después** de generar,
sobre el HTML real, no sobre los datos de entrada: auditar el JSON no dice si el sitio salió bien.

```
✓ No quedan tokens sin reemplazar
✓ El índice de piezas existe y coincide
✓ Cada pieza tiene fuente de vídeo
✓ Cada pieza se puede descargar
✓ Cada pieza cuenta de qué trata
✓ Etiquetas para buscar
✓ Títulos distintos
✓ Duración medida, no de diseño
✓ Pósters con contraste
✓ El sitio pesa menos de 2,5 MB
✓ Sin imágenes duplicadas
✓ SEO completo
✓ Sitemap con todas las piezas
✓ Móvil sin desborde
✓ Accesibilidad mínima
✓ Sin llaves en el HTML
✓ Sin texto de plantilla
```

Sale por el código 1 si hay alguna FALLA, para que se pueda encadenar en un `&&`. Un AVISO no
bloquea; una FALLA sí.

## Estado de hoy

Fresas de Costa Rica, 81 piezas (29 destacadas + 52 de archivo), `salidas/altura_motor/`,
1,63 MB, 17 OK · 0 AVISO · 0 FALLA, 39 lecciones en memoria.
