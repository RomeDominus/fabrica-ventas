# El motor (v2)

Un compilador de catálogos y una memoria que crece. **No sabe de ninguna marca.**
Entran dos archivos JSON y una carpeta de pósters; sale un sitio estático con 89 páginas
que reproduce, filtra, descarga y **se indexa**.

```
motor/
├── galeria.py            el generador (770 líneas)
├── plantilla.html        el diseño, con 51 huecos {{ASI}}
├── aprende.py            el auditor (23 puertas) + la memoria
├── aprendizaje/
│   ├── reglas.json       42 lecciones clasificadas por quién las aplica
│   └── historial.json    cada corrida, con sus 23 resultados
└── tests/
    └── test_puertas.py   23 roturas a propósito: cada puerta tiene que ver la suya
```

## Uso

### Tres niveles: la casa, sus proyectos y sus piezas

```
casa.json  ─┐
proyectos.json ─┼─▶  portada (casa) → proyecto/<slug>/ → pieza/<slug>/
piezas.json ─┘        WebSite+Organization  CollectionPage      VideoObject
```

```bash
cd /home/user

python3 motor/galeria.py --config clientes/altura/casa.json \
                         --proyectos clientes/altura/proyectos.json \
                         --piezas clientes/altura/proyectos/fresas/piezas.json \
                         --salida salidas/altura_motor --estricto

python3 motor/aprende.py --sitio salidas/altura_motor --piezas clientes/altura/proyectos/fresas/piezas.json
python3 motor/tests/test_puertas.py          # las puertas se prueban rompiendo el sitio
python3 motor/aprende.py --aprender "una lección nueva"
```

`--estricto` hace que un dato inválido **detenga** la compilación con código 2. Sin él, el
motor avisa y compila igual: sirve para migrar un cliente viejo, no para publicarlo.

`--imagenes auto|inline|archivos` decide qué hacer con las miniaturas:

| Modo | Qué hace | Cuándo |
|---|---|---|
| `inline` | base64 dentro del HTML: cero peticiones | catálogos chicos, vista previa sin red |
| `archivos` | `assets/t/*.jpg` con `loading=lazy` | catálogos grandes: el HTML baja a ~200 KB |
| `auto` (defecto) | inlinea si el total es ≤ 1,8 MB; si no, archivos | siempre |

## Lo que escribe

| Archivo | Qué es |
|---|---|
| `index.html` | la galería completa, autocontenida, con categorías y buscador |
| `pieza/<slug>/index.html` | **una página por pieza**: vídeo, ficha, migas, `VideoObject`, dos contactos |
| `proyecto/<slug>/index.html` | **una página por proyecto**: `CollectionPage` + `ItemList` |
| `assets/t/*.jpg` | miniaturas 360 px y 152 px que comparten todas las páginas |
| `assets/og/*.jpg` | 900×473 para `og:image` y `video:thumbnail_loc` |
| `robots.txt` | `Allow: /` + la línea del sitemap |
| `sitemap.xml` | URLs **reales** (portada + categorías + piezas) con `video:*` |
| `_informe.json` | versión, hash de entradas, modo, textos por defecto, categorías |

Antes del 19-dic el sitemap apuntaba a `/#v-ID`: Google no indexa fragmentos, así que el
sitio no tenía ni una URL indexable más allá de la portada. Hoy tiene 89.

## El contrato de los datos

### `marca.json`

| Campo | Para qué |
|---|---|
| `marca.nombre` | título, JSON-LD, cabecera, `<title>` de cada página |
| `marca.claim`, `marca.sector` | cabecera y `Organization` |
| `marca.descripcion` | meta description, OG y JSON-LD |
| `marca.dominio` | canonical, sitemap y robots (**se valida como dominio**) |
| `marca.keywords`, `locale`, `locale_og`, `autor` | metaetiquetas |
| `colores` | `verde, fondo, crema, acento, alerta, hueso, gris, linea` |
| `lugar.corto`, `lugar.largo` | dónde está la marca |
| `contacto.whatsapp_url`, `whatsapp_texto`, `carpeta` | el botón de pedido |
| `textos` | 15 esenciales + los opcionales de adorno (ver abajo) |
| `textos.categorias` | descripción propia por colección, si el cliente la tiene |
| `hashtags` | lista; el pie y cada ficha toman de ahí |
| `ficha_img` | fotograma de la sección de ficha, relativo a la carpeta del cliente |

**Textos esenciales** (si falta uno, la puerta `textos` falla y no se publica): `kicker, h1,
h1em, hero_p, pie_txt, manif_h2, manif_p1, gal_kicker, gal_tit, gal_nota, vacio, aviso,
legal, btn_desc, btn_ficha`.

Los demás (`cifra1..3`, `pie_tags_tit`, `btn_pieza`, `fmt_*`, `arch_*`…) tienen un defecto
razonable y no bloquean.

### `piezas.json`

```json
{"piezas": [{
  "id": "FRESAS_d04_30s_9x16",
  "titulo": "La merma",
  "desc": "Lo que se pierde cuando la fresa no se congela a tiempo. (≥ 25 caracteres)",
  "coleccion": "El oficio",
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

Validaciones que hace `--estricto`: `id` único y sin caracteres raros · `formato` del catálogo
(`9:16 16:9 4:5 1:1 2:3`) · `desc` ≥ 25 caracteres · `segundos` > 0 · `stream/descarga/ficha`
en **https** (una `javascript:` se rechaza) · nada de marcado ni `on*=` en los textos · el
póster tiene que existir. Los avisos (menos de 2 etiquetas, sin colección) no detienen.

- Las rutas son **relativas a la carpeta del JSON de piezas**, no al motor.
- `formato` decide el ancho de la miniatura: `9:16 → 420`, `16:9 → 420`, `4:5 → 400`, `1:1 → 360`, `2:3 → 300`.
- `segundos` es la duración **medida**: copiarla del nombre del archivo es lo que caza
  `duracion` (lección 26).
- Un póster plano (desviación < 20) se descarta y la pieza sale del sitio: mejor sin tarjeta
  que con un rectángulo negro (lección 17). Queda anotado en `_informe.json`.

## El escape: la regla que no se negocia

Todo dato del cliente pasa por `esc()` — un solo punto, `html.escape(..., quote=True)`.
El índice `__PIEZAS__` se serializa con `<` >` y `</` escapados, así un título no puede
cerrar el `<script>` que lo contiene. En la plantilla, el visor escapa con `esc()` en JS y
valida URLs con `tel()`.

El 18-dic un título `Fresa "premium" <img src=x onerror=alert(1)>` producía 6 inyecciones
dentro de un HTML que la auditoría daba por bueno. Hoy ese caso está en los tests: se escapa
y la puerta `inyeccion` confirma que no quedó ninguna etiqueta ejecutable.

## Cómo se sirve el vídeo

El HTML no lleva MP4. Cada pieza apunta a Drive:

```python
STREAM_DRIVE = "https://drive.usercontent.google.com/download?id=%s&export=download"
VER_DRIVE    = "https://drive.google.com/file/d/%s/view"
```

Ese endpoint responde `video/mp4` con `Access-Control-Allow-Origin: *` y `accept-ranges: bytes`
(206 con `Range`), que es lo que el `<video>` necesita para buscar dentro del archivo. El
`/uc?export=download` redirige 303 y rompe la reproducción; `/preview` mete un iframe que no
se puede controlar. Lección 37: los MP4 no se copian, se sirven.

## Las 23 puertas

```
✓ No quedan tokens sin reemplazar      ✓ SEO completo                    ✓ Sin texto de plantilla
✓ El índice coincide                  ✓ Sitemap con todas las piezas     ✓ Ningún dato se vuelve código
✓ Cada pieza tiene fuente de vídeo     ✓ Móvil sin desborde              ✓ Los textos son del cliente
✓ Cada pieza se puede descargar        ✓ Accesibilidad mínima            ✓ Una página por pieza
✓ Cada pieza cuenta de qué trata       ✓ Sin llaves en el HTML           ✓ La casa se navega por proyectos
✓ Etiquetas para buscar                ✓ El sitio pesa menos de 2,5 MB   ✓ Datos estructurados completos
✓ Títulos distintos                    ✓ Sin imágenes duplicadas         ✓ Versión y hash de entradas
✓ Duración medida · Pósters con contraste
```

Sale con código 1 si hay FALLA, para poder encadenar con `&&`. Un AVISO no bloquea.

## Estado de hoy

ALTURA FILMS (casa) · 1 proyecto · 81 piezas · **83 páginas** (1 portada + 7 categorías + 81 piezas) ·
`index.html` 1,65 MB en modo inline · 8,3 MB de salida total · **23 OK · 0 AVISO · 0 FALLA** ·
42 lecciones · 2.227 líneas de código probadas por `tests/test_puertas.py`.
