# FORMULARIO DE DATOS · para levantar un cliente nuevo

Se copia, se responde y con eso se genera el sitio. Lo que no se responda, se queda con el
valor por defecto (y se dice cuál es). **No se inventa nada**: si un dato no existe, se deja
vacío y la sección se oculta o se escribe neutra.

---

## 1 · Marca

| Campo | Qué es | Ejemplo | ¿Obligatorio? |
|---|---|---|---|
| `marca.nombre` | Como se escribe siempre (mayúsculas incluidas) | `ALTURA FILMS` | **Sí** |
| `marca.claim` | La línea chiquita de abajo del logo | `cine de origen` | Sí |
| `marca.sector` | El negocio, en 2–4 palabras | `Fresas de Costa Rica` | **Sí** |
| `marca.descripcion` | Una frase de 120–160 caracteres para Google | `29 piezas rodadas y montadas en Poás…` | **Sí** |
| `marca.keywords` | 6–10 búsquedas separadas por coma | `fresa congelada, pulpa de fresa, …` | Sí |
| `marca.dominio` | Dominio final, sin `https://` | `alturafilms.cr` | **Sí** |
| `marca.locale` | Idioma del sitio | `es-CR` | No (`es-CR`) |
| `marca.autor` | Quién firma | `Fresas de Costa Rica` | No |

## 2 · Identidad visual

| Campo | Qué es | Por defecto |
|---|---|---|
| `colores.fondo` | Fondo general (casi negro, con tinte) | `#0B1512` |
| `colores.verde` | Bloque oscuro de contraste | `#173F30` |
| `colores.crema` | Texto principal | `#FFFAF3` |
| `colores.acento` | Botones, precios, hashtags | `#F4D786` |
| `colores.alerta` | Segunda línea de los títulos | `#BD2D42` |
| `colores.gris` | Texto secundario | `#9AA79F` |
| `logo_svg` | SVG del logo (24×24, `currentColor`) | marca genérica |
| `favicon` | Data URI SVG 32×32 | claqueta genérica |

> Si el cliente tiene manual de marca, se sacan 5 colores y listo. Si no, se proponen y se
> aprueban por escrito antes de generar.

## 3 · Lugar

| Campo | Qué es | Ejemplo |
|---|---|---|
| `lugar.corto` | Para la pantalla de carga | `Poás · Costa Rica` |
| `lugar.largo` | Para el pie y las fichas | `Poás de Alajuela` |

## 4 · Contacto y descargas

| Campo | Qué es | Ejemplo |
|---|---|---|
| `contacto.whatsapp_url` | Enlace `wa.me` con código de país, sin espacios | `https://wa.me/50660651612` |
| `contacto.whatsapp_texto` | Lo que dice el botón | `Pedidos · WhatsApp 6065 1612` |
| `contacto.carpeta` | Carpeta pública con todos los másters | `https://drive.google.com/drive/folders/…` |
| `textos.legal` | Línea legal del pie | `Precios base + IVA · factura electrónica` |

> **La carpeta de descargas tiene que ser pública** (cualquiera con el enlace → lector). Si no,
> los botones piden cuenta y el cliente se queja.

## 5 · Catálogo de piezas

Una fila por pieza. Es el corazón del sitio: de aquí salen las tarjetas, los filtros, el
buscador, el visor y el JSON-LD.

| Campo | Qué es | Nota |
|---|---|---|
| `id` | Clave corta y única | `p01`, `d03` |
| `titulo` | 3–7 palabras | El gancho, no el tema |
| `desc` | **De qué trata**: 1–2 frases | Obligatorio: es lo que pidió el cliente |
| `coleccion` | Grupo visible arriba del título | `El oficio`, `El precio`, `Marca` |
| `formato` | `9:16`, `16:9`, `4:5`, `1:1`, `2:3` | Define el filtro |
| `segundos` | Duración **medida** del máster | No la del nombre del archivo |
| `tags` | 3–5 hashtags sin `#` | Se muestran como `#tag` |
| `poster` | JPG del fotograma | Obligatorio |
| `stream` | URL que sirve el MP4 | Drive, S3, R2, el propio dominio |
| `descarga` | URL de descarga (si es distinta) | Opcional |
| `ficha` | Página del vídeo | Opcional |
| `destacada` | `true` = tarjeta grande | Máx. ~30 |

## 6 · Textos de la página

| Token | Dónde sale | Largo |
|---|---|---|
| `textos.kicker` | Arriba del título grande | 40–60 car. |
| `textos.h1` / `textos.h1em` | Título (2 líneas, la 2.ª en dorado) | 2–4 palabras cada uno |
| `textos.hero_p` | Párrafo bajo el título | 200–260 car. |
| `textos.manif_h2` | Título del manifiesto (acepta `<br>` y `<em>`) | 6–10 palabras |
| `textos.manif_p1` / `manif_p2` | Dos párrafos del manifiesto | 300–420 car. cada uno |
| `textos.gal_kicker` / `gal_tit` | Encabezado de la galería | `La galería` / `Selección` |
| `textos.fmt_tit` / `fmt_intro` | Sección de formatos | — |
| `textos.arch_tit` / `arch_intro` | Sección de archivo | — |
| `textos.pie_desc` | Pie de página | 1–2 frases |
| `textos.aviso` | Nota de honestidad bajo la galería | 1 frase |
| `textos.btn_desc` / `btn_ficha` | Botones del visor | `Descargar el máster` |

## 7 · Hashtags

`hashtags`: 6–10 etiquetas con `#`, sin espacios. Salen en la cinta y en el pie.

## 8 · Técnico

| Dato | Para qué |
|---|---|
| Dominio comprado o por comprar | `canonical`, `og:url`, `sitemap` |
| Dónde se publica | Netlify / Cloudflare Pages / Vercel / hosting del cliente |
| ¿Hay vídeos propios o solo enlace? | Si hay: `videos/` en el hosting. Si no: solo stream |
| ¿Quién da de alta Search Console? | Enviar `sitemap.xml` el primer día |

## 9 · Lo que NO se pide (y por qué)

- **Testimonios, cifras de venta, «+500 clientes»**: no se inventan.
- **Precios que no estén publicados por la marca**: si no hay tarifa oficial, no se escribe.
- **Fotos de stock**: los pósters son fotogramas reales de las piezas. Si no hay piezas,
  no hay galería todavía.
