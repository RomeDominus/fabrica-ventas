# Análisis: MoneyPrinterTurbo y MoneyPrinterV2 — qué nos sirve de verdad

Fecha: 14-dic-2026. Datos leídos de la API de GitHub y de los ficheros fuente (no de blogs).

## Ficha de los dos repos

| | **MoneyPrinterTurbo** (el original) | **MoneyPrinterV2** (el «2») |
|---|---|---|
| Autor | `harry0703` | `FujiwaraChoki` |
| Estrellas | **149.184** | 32.713 |
| Licencia | **MIT** → se puede copiar código citando | **AGPL-3.0** → si lo usas en un servicio de red, debes publicar tu código |
| Tamaño | 544 MB · 734 ficheros · Python | 447 KB · 44 ficheros · Python |
| Último push | 2026-12-14 (hoy mismo) | 2026-09-15 |
| Qué hace | tema/keyword → guion (LLM) → clips de stock (Pexels/Pixabay) → voz (TTS) → subtítulos → MP4 9:16 o 16:9. API FastAPI + WebUI Streamlit | automatiza el *negocio*: genera Shorts con Selenium y los sube a YouTube, bots de Twitter, marketing de afiliados, captación por email con scraping de Google Maps |
| GPU | **no necesaria** (solo si usas Whisper local) | no necesaria |

Conclusión de licencia antes de nada: **de Turbo (MIT) se puede reutilizar código**; de **V2 (AGPL) solo ideas y patrones**, nunca ficheros, salvo que aceptemos abrir todo nuestro backend.

---

## Lo que merece la pena copiar (ordenado por retorno)

### 1. Proveedores de material de stock: Pexels y Pixabay — **lo más valioso**
Nuestro punto débil hoy: solo tenemos nuestras 105 láminas. Ellos resuelven el material de relleno legal y gratis.

- Pexels: `GET https://api.pexels.com/v1/videos/search?query=…&per_page=20&orientation=portrait`
- Pixabay: `GET https://pixabay.com/api/videos/?video_type=all&per_page=50`
- Filtros que aplican y nosotros no: **duración mínima del clip** (`duration < minimum_duration` → descartar), **orientación**, y elegir la mejor resolución del `video_files`.
- Clave: API key gratuita de Pexels (registro, sin tarjeta). Encaja en `fabrica_ventas/workers/` como `material.py`.
- **Esfuerzo: bajo (1-2 h). Licencia: MIT.**

### 2. TTS gratis con marcas de tiempo de palabra (`edge_tts` + `SubMaker`)
Su cadena de voz usa `edge_tts`, que devuelve *word boundaries*. De ahí salen los subtítulos sin transcribir nada: **cero GPU, cero coste, sin API key**.
- Eso es exactamente lo que nos falta para cerrar vídeos con voz: hoy generamos voz y los tiempos los pongo a mano.
- Nuestro edge function ya podría encadenar: guion → TTS → SRT → `drawtext`.
- **Esfuerzo: bajo. Licencia: MIT (edge-tts es de otro autor, también libre).**

### 3. Ajuste automático del tamaño de letra del subtítulo
Es el bug que arreglé ayer a mano en el tráiler vertical: el rótulo se salía del cuadro. Turbo **mide el texto** con la fuente y baja el tamaño hasta que cabe en el ancho útil (y tiene una capa aparte para alfabetos que necesitan *shaping*, con fuente de reserva si falta el glifo).
- Nos llevamos el criterio: `ancho_util / (0.58 × tamaño)` para el corte de línea + verificar cobertura de glifos (acentos, «á é í ó ú ñ ¿ ¡»).
- **Esfuerzo: muy bajo (ya lo tengo a medias en `montar_trailer.py`). Licencia: MIT.**

### 4. Contrato REST de tareas con progreso
`POST /videos` → devuelve `task_id`; `GET /tasks/{id}` → estado y `progress` 0-100; `GET /tasks` → lista; `DELETE /tasks/{id}`.
- Nuestro bot hoy responde cotización pero **no tiene trabajos**: cuando pides un vídeo, no hay nada que consultar.
- Adoptar ese contrato nos deja decir por Telegram «tu vídeo va por el 60 %» y que el frontend no cambie nunca.
- Encaja en la edge function `bot` (tabla `trabajos` en Supabase) + worker en GitHub Actions.
- **Esfuerzo: medio. Licencia: MIT (el contrato es una idea, no código).**

### 5. Caché de material por hash y orientación
`material_cache.py` evita bajar dos veces el mismo clip y **detecta si la caché mezcla orientaciones** (lo registra como error explícito). Nosotros regeneramos y resubimos láminas cada vez.
- En nuestro caso: bucket `lipsync/materiales/<hash>.<ext>` + tabla con `hash, query, orientación, duración`.
- **Esfuerzo: bajo. Licencia: MIT.**

### 6. Concatenar con FFmpeg **una sola vez**, con latido y tiempo límite
Su `_run_concat_with_heartbeat()` lanza un hilo que informa del progreso y **mata el proceso si excede `ffmpeg_concat_timeout_seconds`**. También pasa `-nostdin` porque si no, FFmpeg lee teclas de la consola («q» corta el vídeo).
- Esto es **exactamente** el fallo que nos bloqueó ayer: un job colgado en GitHub Actions paró la cola en silencio. Ellos lo resuelven con timeout + heartbeat.
- **Esfuerzo: muy bajo. Licencia: MIT.**

### 7. Etiquetado de color BT.709 al codificar
Aplican un filtro fijo de metadatos (`_BT709_VIDEO_FILTER`) para que el color no se desplace al recomprimir.
- Nuestros MP4 salen en `yuvj420p / bt470bg` (lo vi en el `ffprobe` del máster): **estamos fuera de norma**. En móviles y televisores eso se nota como colores lavados o verdes.
- **Esfuerzo: trivial. Licencia: MIT.**

### 8. Parámetros de ritmo que no tenemos
`max_clip_duration` (por defecto **5 s** por clip), modo de concatenación `random`, y modos de transición. También `clip_speed` (acelerar el clip en vez de recortarlo).
- Nuestro Ken Burns es fijo. Estos parámetros dan variedad sin cambiar el motor.
- **Esfuerzo: bajo. Licencia: MIT.**

### 9. Variantes en lote (A/B)
Generan N vídeos del mismo tema en una pasada para elegir el mejor. Para nosotros = N ganchos distintos del mismo spot; con GitHub Actions en matriz (20 jobs en paralelo gratis) sale a coste cero.
- **Esfuerzo: bajo (ya tenemos matriz en `render.yml`). Licencia: MIT.**

### 10. De V2 (solo ideas, por AGPL): el embudo de captación
Su `Outreach` hace: nicho → scraper de Google Maps → extraer emails de webs → correo personalizado por LLM. Su `AFM` hace: producto → ficha → *pitch* → publicar.
- Nuestro «puerta email» está vacía de leads. El patrón (nicho → scraping → email personalizado) es el que nos falta, **pero hay que reescribirlo**, no copiarlo.
- Alternativa legal y más limpia: usar el conector de Gmail que ya tienes + un CSV de prospectos (Google Sheets) en vez de scraping agresivo.

---

## Lo que NO conviene copiar

| Cosa | Por qué no |
|---|---|
| Subida a YouTube por **Selenium** (V2) | Se rompe con cada cambio de la web, necesita navegador y perfil Firefox, y va contra los términos de YouTube. Nosotros usaríamos la YouTube Data API. |
| Sus **149.184 estrellas / 544 MB** tal cual | El repo creció hasta 34 servicios de vídeo de terceros (LoomLoom, Volcengine, Modelflare…) que aquí no podemos pagar. Nos quedamos con el núcleo, no con el ecosistema. |
| El paquete PyPI **`MoneyPrinterTurbo`** | El oficial es `mpt`; el otro lo mantiene un tercero. Riesgo de suministro. |
| `kittentts` (V2) | TTS local minúsculo y gratis, pero pensado para inglés; en español la calidad no da para cliente. |
| Su WebUI Streamlit | Nosotros servimos la landing desde la edge function; montar Streamlit es peso muerto. |

---

## Plan de adopción propuesto (todo CPU, gratis)

**Fase 1 — material y voz (2-3 h).** `workers/material.py` con Pexels/Pixabay (filtros de duración y orientación) + caché por hash en Supabase; `workers/voz_subtitulos.py` con `edge_tts` → SRT con tiempos de palabra → rótulo quemado con ajuste automático de tamaño.
*Necesita: una API key gratuita de Pexels (registro con email, sin tarjeta).*

**Fase 2 — trabajos consultables (2 h).** Tabla `trabajos` en Supabase + `POST /videos`, `GET /tasks/{id}` en la edge function `bot`; el worker de GitHub Actions reporta progreso por etapa (guion 10 %, material 30 %, voz 50 %, subtítulos 70 %, encode 90 %, subida 100 %).

**Fase 3 — calidad de salida (1 h).** BT.709, `-nostdin`, timeout + heartbeat en el concat, `max_clip_duration` aleatorio, y 3 variantes por pieza.

Con eso el sistema pasa de «cotiza y te enseño el tráiler» a **«pide un vídeo por Telegram y recíbelo»**, que es la pieza que falta en la fábrica.
