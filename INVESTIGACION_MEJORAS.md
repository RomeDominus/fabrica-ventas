# Los 6 límites del motor, contra la ingeniería real

**Qué es esto.** El §9 de `REPORTE_TECNICO.md` confiesa seis límites. Aquí se investigó —en GitHub,
Hugging Face y la web— cómo los resuelve la comunidad en 2026, qué cuesta cada salida y cuál conviene.
Todo lo que se afirma con números medidos se midió en este workspace el 19-dic; lo demás lleva fuente.

---

## 0 · Resumen ejecutivo

| # | Límite | Veredicto tras medir | Mejora recomendada | Esfuerzo | Impacto |
|---|---|---|---|---|---|
| 1 | Peso / techo de piezas | **Ya no es un techo de piezas.** Con `--imagenes auto`, 500 piezas = 1,11 MB de HTML y 23/23 puertas | AVIF + `<picture>` (medido: **−35 %** de bytes) y 2 anchos en `srcset` | 3-4 h | Alto (velocidad y móvil) |
| 2 | Sin CMS | Real, pero no urgente: `alta.py revisar` ya dice qué falta | **Sveltia CMS** (MIT, lee un `config.yml`, sin servidor) o **Pages CMS** si editan terceros | 1-2 días | Alto cuando haya clientes |
| 3 | Vídeo en Drive | Drive cumple lo mínimo (200, CORS `*`, `Range: 206`) pero da **una sola calidad** | Seguir gratis; al tercer cliente, **Bunny Stream** + `hls.js` | 2-3 h (Bunny) | Medio-alto |
| 4 | Buscador en cliente | Hoy filtra por texto exacto; sobra motor | **MiniSearch** (6 kB, fuzzy + ranking) | 4 h | Medio |
| 5 | Una sola plantilla | Es una decisión de producto, no un defecto | Tokens de diseño + `plantillas/<nombre>/`; 2 diseños | 2-3 días | Medio |
| 6 | Sin analítica | Correcto como postura; se puede medir sin cookies ni banner | **GoatCounter** self-host (un binario) o **Umami** | 2 h | Alto (decisiones) |

**Lo que de verdad importa:** los límites 1 y 4 ya no son límites técnicos; el 3 es un límite
*económico* que cuesta centavos; el 2 y el 5 son decisiones de negocio; el 6 es una decisión que
hoy nos deja ciegos.

---

## 1 · Límite 1: peso y techo de piezas

### 1.1 Lo medido (no estimado)

`experimentos/techo.py` genera catálogos sintéticos de N piezas con pósters reales y compila:

| piezas | modo | `index.html` | salida total | tiempo | auditoría |
|---:|---|---:|---:|---:|---|
| 100 | inline | 1,09 MB | 5,5 MB | 5,4 s | 23 OK |
| 100 | archivos | 0,32 MB | 4,7 MB | 5,5 s | 23 OK |
| 200 | inline | 1,95 MB | 10,7 MB | 10,6 s | 23 OK |
| 200 | archivos | 0,52 MB | 9,3 MB | 10,4 s | 23 OK |
| 500 | inline | **4,57 MB** | 26,5 MB | 25,0 s | **22 OK · 1 AVISO** |
| 500 | archivos | **1,11 MB** | 23,0 MB | 25,3 s | **23 OK** |

El AVISO a 500 en `inline` quedó identificado: es la puerta `peso` —*«El sitio pesa menos de 2,5 MB»*—.
Es decir: la herramienta **avisa, no falla**, y avisa exactamente de lo que hay que arreglar.

Conclusión honesta: **el techo no es el número de piezas, es el modo.** `auto` (umbral 1,8 MB de
miniaturas embebidas) decide bien solo: a 200 inlinea, a 500 manda a archivos. Por eso el límite 1
del reporte hay que reescribirlo: ya no es «crece con el catálogo», es «cada imagen pesa más de lo
que debería».

### 1.2 Dónde sí hay grasa: los formatos

Medido sobre los **81 pósters reales** del proyecto fresas, a 360 px de ancho:

| formato | 360 px | vs JPEG | 480 px | vs JPEG 360 |
|---|---:|---:|---:|---:|
| JPEG q50 (lo que usamos hoy) | 1,81 MB | — | — | — |
| WebP q62 | 1,65 MB | −9 % | 2,31 MB | +28 % |
| **AVIF q50** | **1,17 MB** | **−35 %** | **1,70 MB** | **−6 %** |

Lectura: **AVIF a 480 px pesa menos que el JPEG a 360 px que servimos hoy, y tiene 78 % más
píxeles.** En pantallas retina se ve el doble de fino gratis. Y Pillow 13 ya lo escribe sin plugins
(`features.check("avif") → True`), o sea no hay dependencia nueva.

Lo que dice la comunidad, y coincide:

- AVIF suele quedar **25-45 % por debajo de WebP** a calidad visual equivalente en foto; WebP gana
  solo en miniaturas de menos de ~200 px (el contenedor de AVIF se come la ganancia) y en imagen con
  grano fino, que AVIF emborrona [(1)](https://semicolonweb.com/blog/responsive-images-srcset-sizes-formats).
- `sizes` —no `srcset`— es lo que decide la descarga; sin `sizes` el navegador asume `100vw` y una
  miniatura de rejilla se baja un archivo de pantalla completa [(2)](https://openimages.app/docs/responsive-images-srcset-explained/).
- 4-5 anchos espaciados ~1,4× bastan; más variantes no mueven la aguja
  [(3)](https://dev.to/pansuriyasagar/image-performance-in-2026-avif-srcset-sizes-and-fetchpriority-done-right-23fe).
- El costo: AVIF tarda **6-10× más en codificar** que WebP, y `effort` 3-4 es la rodilla (effort 4
  cuesta 5× el tiempo de 3 por 3,6 % de bytes; de 6 en adelante ya no baja)
  [(4)](https://dev.to/dev-sahadat/avif-in-sharp-what-each-effort-level-costs-in-time-and-bytes-5042).
  En un build que corre una vez, eso es gratis: 81 pósters ≈ segundos.

### 1.3 Plan para el límite 1

| Paso | Qué | Detalle |
|---|---|---|
| A1 | `escribir_thumb` escribe `.avif` y `.jpg` | `quality=50, effort=4` para AVIF; JPEG se queda como respaldo |
| A2 | La tarjeta emite `<picture>` | `<source type="image/avif">` → `<img src="....jpg" width height loading="lazy">` |
| A3 | Segundo ancho (480 y 240) | `srcset` + `sizes` reales de la rejilla (`(max-width:640px) 45vw, 180px`) |
| A4 | Primera imagen del pliegue | `fetchpriority="high"` y **sin** `loading="lazy"`; el resto sí |
| A5 | Puerta nueva `imagenes` | falla si una miniatura pesa >40 KB o si falta el `.jpg` de respaldo |

Efecto esperado: `assets/t` de 2,3 MB a ~1,5 MB y mejor nitidez en móvil. El HTML no cambia de tamaño.

**Lo que NO haría:** CDN de imágenes (imgproxy, Cloudinary) con 500 piezas. Un build de 25 s no
justifica un servicio con estado, firma HMAC y caché que mantener. Eso se adopta a partir de miles
de piezas o de muchos clientes, no antes.

---

## 2 · Límite 2: no hay CMS

### 2.1 El mapa de 2026

| CMS | Cómo corre | Git | Licencia | Costo | Nota |
|---|---|---|---|---|---|
| **Sveltia** | app en el propio sitio (`/admin`), todo en el navegador | GitHub, GitLab, Gitea, Forgejo | MIT | gratis | reescritura de Netlify/Decap en Svelte, **lee el mismo `config.yml`** [(5)](https://decapcms.org/compare/git-based-cms/) |
| **Pages CMS** | app hospedada o self-host | GitHub | MIT | gratis; Pro desde $24-29/mes | invita colaboradores **sin cuenta de GitHub** [(6)](https://galleycms.com/compare/git-based-cms/) |
| Decap CMS | app en el sitio | 6 hosts | MIT | gratis; Turbo desde €6,90 | el estándar, UI anticuada, login necesita un proxy OAuth |
| Keystatic | código del servidor | solo GitHub | MIT | gratis; Cloud $10 | solo Astro/Next/Remix, config en TypeScript |
| Directus / Strapi | servidor + base de datos | — | — | — | sobredimensionado para 500 fichas |

Trampas que la propia comunidad documenta: los **rate limits** del host de Git cuando la colección
crece, tener que mantener un servidor OAuth para el login, y que **la vista previa del CMS no es el
sitio real** [(7)](https://decapcms.org/compare/git-based-vs-headless-vs-traditional-cms/). En Decap,
dos ediciones simultáneas se pisan sin avisar [(8)](https://www.zerocms.io/resources/comparisons/astro-cms-comparison).

### 2.2 Qué haría

1. **Nada todavía.** ALTURA FILMS son 81 fichas y las editamos nosotros; `alta.py revisar` ya da la
   lista exacta de faltantes. Un CMS aquí sería un segundo lugar donde los datos pueden estar mal.
2. Cuando entre un cliente que quiera editar solo: **Sveltia**, porque es un `config.yml` de ~120
   líneas mapeando `piezas.json` (`id`, `titulo`, `desc`, `tags`, `poster` como *image widget*), se
   sirve estático desde el propio sitio y sus commits pasan por las mismas 23 puertas. **Pages CMS**
   si el cliente no tiene GitHub y no queremos correr OAuth.
3. Regla dura: el CMS **no** escribe `casa.json`. La marca la toca el sello, no el cliente.

---

## 3 · Límite 3: el vídeo vive en Drive

### 3.1 Lo que Drive da y lo que no

Verificado en esta sesión: el endpoint `drive.usercontent.google.com/download?id=…&export=download`
responde **200 `video/mp4`**, `cors: *`, `accept-ranges: bytes`, y con `Range` devuelve **206**. Con
eso el `<video>` funciona, hay `src` y la descarga es real. Lo que no da: **una sola calidad** (un
móvil en 3G se baja el máster completo), ni HLS, ni dominio propio, ni cuota visible, ni garantía de
que un id siga vivo en dos años.

### 3.2 Alternativas, con precios de dic-2026

| Servicio | Cómo cobra | Almacenar | Entregar | Nota |
|---|---|---|---|---|
| **Bunny Stream** | GB almacenados + GB servidos | desde **$0,01/GB/mes** | **$0,005/GB** (Volume) a $0,01-0,03/GB | encoding, player y token gratis; mínimo $1/mes [(9)](https://www.premiumpress.com/blog/wordpress-video-hosting-costs/) |
| **Cloudflare Stream** | minutos almacenados + minutos vistos | $5 por 1.000 min/mes | $1 por 1.000 min | encoding gratis, bandwidth incluido [(10)](https://www.budgetforge.dev/tools/mux-pricing-2026) |
| **Mux** | igual, por resolución | $0,003/min/mes (1080p) | $0,001/min, **100.000 min gratis/mes** | frío a 90 días: $0,0012/min [(10)](https://www.budgetforge.dev/tools/mux-pricing-2026) |
| Drive | $0 | $0 | $0 | una calidad, sin control |

**El número que decide:** el catálogo entero de fresas (81 piezas × ~15-30 s ≈ 30 min) en Cloudflare
Stream cae en **un solo bloque de $5/mes**; en Bunny son centavos. El costo aparece con audiencia:
4,5 TB de tráfico (≈10.000 vistas de 10 min) son **$22,50 en Bunny** contra **$105 en Cloudflare** por
minuto [(9)](https://www.premiumpress.com/blog/wordpress-video-hosting-costs/). Para un catálogo
*premium de nicho*, ese tráfico no existe: se paga el mínimo.

### 3.2-bis Lo que mide nuestro catálogo (medido el 19-dic, `alta.py ancho fresas`)

81 piezas · 412 MB · 22,5 min · **mediana 2,67 Mbps** · mínimo 0,68 · máximo 3,50.
**75 de 81 (93 %) están por encima de 1,5 Mbps**, y 20 (25 %) por encima de 3 Mbps.

En 3G real (0,4-1,5 Mbps efectivos) eso no es «tarda»: el `<video>` se queda cargando y el visitante
se va. En 4G se ve bien. Conclusión: **el problema no es Drive, es que no hay versión móvil.** Drive
sirve un máster único; un HLS de 0,6-0,8 Mbps baja el peso a un tercio sin perder nitidez en un
teléfono. Eso confirma la urgencia de `Bunny`/HLS antes de buscar clientes nuevos, no después.

### 3.3 Qué haría

- **Ahora:** seguir en Drive. Es gratis, ya cumple CORS y Range, y el `<video>` con `poster` propio
  se ve premium. Añadir a `alta.py revisar` un chequeo de que el id responde 200 (ya está el patrón).
- **Cuando entren 2-3 clientes:** **Bunny Stream**, y el cambio en la plantilla es de una línea
  (`<source src="https://…/playlist.m3u8">` + `hls.js` de 60 kB **local**, nunca por CDN). Ahí se
  gana bitrate adaptativo, dominio propio, token por sesión y estadísticas de reproducción.
- **Nunca:** embed de YouTube o Vimeo. Mete cookies de terceros, mata la descarga directa y rompe la
  vista premium que es el producto.

---

## 4 · Límite 4: el buscador filtra en el navegador

### 4.1 Las tres familias, medidas por la comunidad

| Motor | Peso fijo | Índice | Consulta | Sirve para |
|---|---:|---|---:|---|
| **MiniSearch** | **~6 kB** | 2-5 MB JSON (o precargado) | <1-5 ms | catálogos estructurados **<~5.000 registros**, fuzzy + prefijo + ranking BM25 [(11)](https://devinthemtn.com/posts/static-site-report/) |
| Pagefind | 71-100 kB (WASM) + trozos | ~100-300 kB por consulta | 10-50 ms (red) | miles de páginas HTML; **sin fuzzy real**, toca bajar fragmentos [(12)](https://github.com/CoBrALab/bruker-catalogue/issues/5) |
| Orama | ~26 kB | 3-8 MB | <1-5 ms | facets, typo tolerance, vectores/híbrido [(11)](https://devinthemtn.com/posts/static-site-report/) |

Un benchmark independiente de 150 registros encontró MiniSearch en **5,77 kB gz, índice en 13,7 ms y
consulta en 1,5 ms**, contra Orama 21,8 kB y Fuse 25,6 ms por consulta
[(12)](https://github.com/CoBrALab/bruker-catalogue/issues/5). Para 500 piezas —lo que ya medimos—
MiniSearch es de sobra.

### 4.2 La versión que sí nos diferencia: buscar por lo que dice el vídeo

Los embeddings se pueden precalcular en el build y servir como un JSON; el navegador solo convierte
la consulta. Dos rutas reales:

- **`all-MiniLM-L6-v2` (q8, ~23 MB)** vía Transformers.js: ~18 ms por consulta, calidad alta, pero
  23 MB en la primera visita es caro para un sitio de marca
  [(13)](https://bart.degoe.de/semantic-search-in-your-browser/).
- **Tabla de consulta `potion-base-8M` (4,2 MB)**: en la medición de referencia alcanzó **81 % de la
  calidad de MiniLM** y consulta en **0,33 ms** — y el autor reporta que en su set de 30 consultas
  empató con MiniLM [(13)](https://bart.degoe.de/semantic-search-in-your-browser/).

### 4.3 Qué haría

1. **MiniSearch ahora** (medio día): indexa `titulo`, `desc`, `coleccion`, `tags`, `proyecto`;
   campo `boost` en título; el índice se genera en el build y se sirve como `.json` de ~40 kB para
   500 piezas. Se cae el `filtro` actual por `includes` y se gana tolerancia a typos («fresa» →
   «fresas», «mermelada» con una letra mal).
2. **Semántico después**, y solo si vendemos «encontrá la pieza donde se habla de X»: subtítulos con
   Whisper + embeddings precalculados. Ese es producto nuevo, no mantenimiento.

---

## 5 · Límite 5: una sola plantilla

No hay atajo de la comunidad: los generadores resuelven esto con **tokens de diseño** (variables CSS
de color, tipografía, radios, espaciado) y **composición de secciones**, y las plantillas se
distribuyen como *themes*. Lo que hace distinto a un theme no es el HTML, son los tokens y el orden
de las secciones.

Propuesta concreta, sin reescribir el motor:

```
casa.json     → "plantilla": "galeria"        # elige el diseño
marca.json    → colores/tipografía             # ya existe: son los tokens
motor/plantillas/galeria/{plantilla.html, estilo.css}
motor/plantillas/catalogo/{plantilla.html, estilo.css}
```

- `galeria` = la actual (cinematográfica, rejilla a sangre, foco en el póster).
- `catalogo` = ficha comercial: portada con el proyecto, tabla de piezas, precio/entrega a la vista.
- Cada plantilla declara qué tokens usa; el motor inyecta los mismos (`__CARDS__`, `__TIRAS__`,
  `__CLASE_REJILLA__`) y **las 23 puertas corren sobre las dos**. Ese test doble es el que evita que
  la segunda plantilla se pudra en silencio.

Costo: 2-3 días. Beneficio: cuando se revenda, «elige diseño» deja de ser «hay uno».

---

## 6 · Límite 6: sin analítica

| Herramienta | Licencia | Self-host | Peso del script | Nota |
|---|---|---|---|---|
| **GoatCounter** | EUPL | **un binario Go + SQLite** (~30 MB RAM) | ~3,5 kB | sin cookies, sin banner, detección de bots incluida [(14)](https://temps.sh/blog/7-best-plausible-alternatives-web-analytics-2026) |
| **Umami** | MIT | Node 20 + PostgreSQL (~150 MB RAM) | pequeño | eventos, embudos, retención; cloud gratis 100k eventos [(15)](https://bootstrap.build/articles/open-source-web-analytics/) |
| Plausible CE | AGPL | Docker, **2 GB RAM** | 1,3 kB | dashboard más lindo; funnels solo en la nube desde $9/mes |

Ninguna usa cookies ni identificadores persistentes: visitante único = hash con sal que rota a
diario [(16)](https://dev.to/linkbe/5-cookieless-analytics-tools-worth-looking-at-in-2026-an-honest-comparison-4i95).
Ojo con la letra chica: que sea *cookieless* no lo vuelve automáticamente legal en toda jurisdicción
[(17)](https://www.cloudspress.com/13-best-self-hosted-open-source-web-analytics-platforms-2026-guide/).

**Qué haría:** GoatCounter en el mismo VPS, en `stats.<dominio>`, y **cuatro eventos** que son los que
enseñan algo:

1. `play` (con `proyecto` y `pieza`) → qué pieza es el anzuelo real.
2. `descarga` → si la tienda sin registro sirve.
3. `ver-proyecto` → si la portada por proyectos funciona.
4. `busqueda-sin-resultado` → qué le falta al catálogo (el más valioso y el que nadie mide).

Costo: 2 horas. Riesgo: cero (script propio, sin terceros, sin banner).

---

## 7 · Lo que la comunidad tiene y nosotros no (Hugging Face)

Estos son los modelos que aplican de verdad a un estudio de vídeo, no los de moda:

1. **Elegir el póster solo.** `LAION-AI/aesthetic-predictor` (MIT): un estimador lineal sobre
   embeddings de CLIP que puntúa una imagen de 0 a 10 [(18)](https://github.com/LAION-AI/aesthetic-predictor),
   disponible como *pipeline* de `transformers` en `shunk031/aesthetics-predictor-v1-vit-large-patch14`
   [(19)](https://github.com/shunk031/simple-aesthetics-predictor). Aplicado a 10 fotogramas del vídeo
   → el póster deja de depender del ojo del cliente. Sesgo documentado: premia fotografía realista y
   pintura, castiga ilustración y pixel art; y afinar con 2.000 ejemplos propios mejora 15-20 puntos
   la correlación con el gusto humano [(20)](https://aesopacademy.org/ai-academy/modules/image-generation-models/image-generation-models-m8).
   Nuestro contexto es fotografía: el sesgo nos favorece, pero hay que calibrarlo con los 81 pósters
   que ya tenemos aprobados.
2. **Subtítulos y texto indexable.** Whisper (local, sin API) → `.vtt` por pieza. Da accesibilidad
   real, permite buscar por lo que se dice, y alimenta la descripción automática que hoy hay que
   pedirle al cliente (la puerta exige ≥25 caracteres; el modelo propone, el humano firma).
3. **Similitud entre piezas.** Los mismos embeddings de CLIP dan «parecidas a esta» sin esfuerzo, y
   con 500 piezas la similitud ya es útil de verdad.

Lo que **no** aplicaría: generación de vídeo, upscalers, detección de objetos. No es el negocio.

---

## 8 · Plan priorizado

| Cuándo | Qué | Por qué primero | Esfuerzo |
|---|---|---|---|
| **Esta semana** | AVIF + `<picture>` + `srcset` + `fetchpriority` (§1.3) | −35 % de bytes medido, sin dependencias nuevas | 3-4 h |
| **Esta semana** | GoatCounter + 4 eventos (§6) | sin datos no hay decisiones, y cuesta 2 h | 2 h |
| Después | MiniSearch (§4.3) | el filtro actual falla con typos | 4 h |
| Después | Chequeo de ids de Drive en `alta.py revisar` | una pieza muerta hoy se descubre de noche | 1 h |
| Al 2.º-3.er cliente | Bunny Stream + `hls.js` local (§3.3) | bitrate adaptativo y dominio propio | 2-3 h |
| Al 2.º-3.er cliente | Sveltia CMS con `config.yml` sobre `piezas.json` (§2.2) | el cliente edita sin tocar JSON | 1-2 días |
| Si se revende en serio | Segunda plantilla con tokens (§5) | «elige diseño» como argumento de venta | 2-3 días |
| Producto nuevo | Whisper + embeddings: buscar por lo que dice el vídeo (§4.2, §7) | diferenciador que nadie más tiene a este precio | 3-4 días |

---

## 9 · Lo que NO vale la pena (y por qué)

- **SSR / Next.js / base de datos** para 500 fichas: se cambia velocidad, hosting barato y auditoría
  por nada.
- **Algolia o Meilisearch**: un servicio con estado y una llave que rotar, para un catálogo que cabe
  en 40 kB.
- **Directus o Strapi**: resuelven el problema del CMS creando el problema del servidor.
- **DRM** ($99/mes en Bunny): el contenido es público y descargable a propósito.
- **CDN de imágenes con 500 piezas**: 25 s de build no justifican mantener imgproxy.
- **AVIF `effort` 7-9**: 5.874 ms extra para 0,7 KB, y a veces el archivo sale más grande
  [(4)](https://dev.to/dev-sahadat/avif-in-sharp-what-each-effort-level-costs-in-time-and-bytes-5042).
- **Service worker / PWA offline**: nadie vuelve a un catálogo sin red.
- **YouTube embed**: mata la descarga y la estética.

---

## 10 · Fuentes

1. Responsive Images: srcset, sizes y formatos — semicolonweb.com
2. Responsive Images Explained — openimages.app
3. Image Performance 2026: AVIF, srcset, sizes, fetchpriority — dev.to/pansuriyasagar
4. AVIF en sharp: qué cuesta cada `effort` — dev.to/dev-sahadat
5. Decap CMS vs otros CMS basados en Git — decapcms.org
6. Git-based CMS comparados — galleycms.com
7. Git-based vs API-first vs tradicional — decapcms.org
8. Los mejores CMS para Astro 2026 — zerocms.io
9. Costo de alojar vídeo (Bunny, Cloudflare, Mux, Vimeo, YouTube) — premiumpress.com
10. Mux Pricing 2026 (+ Stream) — budgetforge.dev
11. Static site report: Pagefind / MiniSearch / Orama — devinthemtn.com
12. Benchmark de búsqueda cliente en 150 registros — github.com/CoBrALab/bruker-catalogue#5
13. Búsqueda semántica en el navegador para sitios estáticos — bart.degoe.de
14. 7 alternativas self-hosted a Plausible — temps.sh
15. Analítica open source self-hosted comparada — bootstrap.build
16. 5 herramientas cookieless honestas — dev.to/linkbe
17. 13 plataformas de analítica self-hosted — cloudspress.com
18. LAION-AI/aesthetic-predictor — github.com
19. simple-aesthetics-predictor — github.com/shunk031
20. Evaluación y selección de imágenes: sesgos del predictor estético — aesopacademy.org
21. Construir búsqueda semántica con Transformers.js — machinelearningmastery.com
