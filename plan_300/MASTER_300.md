# PLAN 300 % — Explotar al máximo lo gratis que ya tenemos
**Fecha:** 14-dic-2026 · **Autor:** agente Arena · **Ámbito:** bot de ventas + fábrica de vídeo (A-14 / lip-sync)
**Regla madre:** cero tarjetas, cero pagos, PC del usuario fuera de la ecuación.

---

## 0. Resumen ejecutivo

1. **La espera por GPU se cierra.** El kernel `a14-lipsync-latentsync` lleva ~1 h 50 en cola (`queued`). **Estar en cola no consume cuota** (279 s usados de 108 000), así que lo dejamos ahí plantado: si entra, sube solo o recogemos el resultado de `/kaggle/working`. Mientras tanto el trabajo se mueve a **CPU gratis, que es ilimitada y no tiene cola**.
2. **Tu lista de 40 plataformas tiene 11 datos caducados** (Oracle, HF Spaces, Groq, Koyeb, Fly.io, Railway, Glitch, P100, NIM, OpenRouter, WhatsApp). No es tu culpa: casi todas cambiaron entre junio y **hoy**. Corregidas en §1, con fuente y fecha.
3. **El verdadero motor gratis no es una GPU: son 20 jobs paralelos de 4 vCPU.** GitHub Actions sobre repo **público** = 4 vCPU / 16 GB / 90 GB de disco por job, **gratis e ilimitado**, 20 concurrentes, 6 h por job → **80 vCPU y 320 GB de RAM simultáneos a coste cero**. Eso es el "300 %": no un servidor más rápido, sino *muchos*.
4. **Kaggle escala bien si se usa como fábrica, no como notebook**: 1 sesión = N trabajos, pesos en Dataset (no re-descargar 5 GB), CPU de Kaggle (4 núcleos / 30 GB, **sin cuota semanal**) para pre/post, y salida por Dataset para no depender de URLs firmadas.
5. **El bot de ventas no necesita GPU**: Telegram (0 $/mensaje), Cloudflare Workers AI (10 000 neuronas/día), NVIDIA NIM (~40 rpm), OpenRouter `:free` (50/día), Supabase como estado y Sheets/Drive/Dropbox/Calendar/Gmail/WordPress/Vercel/Notion/Linear como órganos. Todo con los conectores que ya tienes encendidos.

---

## 1. Correcciones duras a la lista de 40 (verificado dic-2026)

| Lo que dice tu lista | Realidad hoy | Qué implica |
|---|---|---|
| Oracle: 4 OCPU + 24 GB ARM | **2 OCPU + 12 GB** en total desde 15-jun-2026 (aplicado desde 18-ago). Además Oracle **recupera** instancias con CPU/red/memoria < 20 % durante 7 días | Tu Oracle sirve, pero hay que **mantenerlo ocupado** y ajustado a 2/12 |
| HF Spaces CPU Basic gratis 24/7 | **Gradado.** Crear Space Gradio/Docker exige plan PRO… salvo **ZeroGPU** (2 Spaces por cuenta, 5 min GPU/día). `cpu-basic` ya no es gratis. Solo **Static Spaces** son libres | HF deja de ser backend; sigue siendo escaparate + Static Space de demos |
| Groq free "generoso" | **Hoy mismo (14-dic-2026)** Groq unifica a **10 req/min y 100 req/día** por modelo; Whisper 30 min/h y 2 h/día | Groq pasa a *último recurso* o a tareas de baja frecuencia |
| NVIDIA NIM: 1 000 créditos | **Sin créditos desde 2025**; ~40 rpm, y los términos son **solo prototipado, no comercial** | Perfecto para investigación; **no** para el bot en producción |
| OpenRouter: 25+ modelos free, 50/día | Correcto: 20 rpm, **50/día** (1 000/día solo si compras 10 $ una vez → vetado) | Útil como red de seguridad, no como motor |
| Koyeb free sin tarjeta | **Retirado**: exige tarjeta con retención de 29 $ | Veto |
| Fly.io 3 microVMs gratis | Plan nuevo (23-nov-2026): 1 $ por 7 días **sin** tarjeta, luego **5 $/mes con tarjeta** | Veto |
| Railway $5/mes | Cierto, pero **duerme a los 5-10 min** y no hay cron en el plan free | Veto para daemon; sirve para demos |
| Render 750 h | Cierto: 0,1 vCPU / 512 MB, duerme a los 15 min, **pierde el disco** al dormir | Solo para webhooks |
| Glitch | **Cerrado** (jul-2025). Heroku free murió en 2022, Cyclic y Deta también | Tachar |
| Kaggle: "T4 o P100" | **P100 retirada el 15-sep-2026**. Solo **T4 ×2** (16 GB cada una, son dos tarjetas separadas) | El código debe repartir para usar las dos |
| Google Cloud Run / GCP e2-micro "gratis" | Gratis **con cuenta de facturación** (tarjeta) | Veto salvo que ya tengas la tarjeta puesta |
| WhatsApp Cloud API | Desde 1-oct-2026 **vuelve a cobrar** las respuestas de servicio: **1 000 gratis/mes por número**, luego ~0,0077 $ (Guatemala/"resto") | Canal secundario; el primario debe ser **Telegram (0 $)** |
| **Figma** (conector) | **Desconectado** en esta conversación | Si lo quieres para diseño de creatividades, conéctalo |

> Nota: casi todas estas cifras las publican terceros que las re-verifican cada pocas semanas (freetier.wiki, snapdeploy.dev, fastero.com, agentdeals.dev). Fechas en §10.

---

## 2. El principio: dejar de "usar todo" y empezar a **asignar por forma de trabajo**

Usar 40 plataformas a la vez es imposible y contraproducente. Lo que sí escala es clasificar cada trabajo por su **forma** y mandarlo al recurso cuya forma coincide:

| Forma del trabajo | Recurso correcto | Por qué |
|---|---|---|
| Lote paralelo, sin estado, < 6 h por pieza | **GitHub Actions (repo público)** | 20 × (4 vCPU/16 GB) gratis e ilimitado |
| Daemon/webhook siempre encendido, poco tráfico | **Oracle A1 (2 OCPU/12 GB ARM)** | Único always-on gratis real (con guardia > 20 %) |
| Cron diario/semanal | **Kaggle Scheduled run** + **Oracle cron** + **Workers Cron** | Tres relojes independientes gratis |
| GPU pesada por lotes | **Kaggle T4 ×2** (30 h/sem) | Lo único GPU gratis sin cola garantizada |
| Texto/visión de baja latencia | **Cloudflare Workers AI** (10k neuronas/día) | 300 req/min, edge, sin tarjeta |
| Texto "de calidad" puntual | **NVIDIA NIM** (40 rpm) | Modelos grandes, gratis, no comercial |
| STT/TTS | **Workers AI Whisper/MeloTTS** (~243 min/día) | Cabe una hora de audio al día sin pagar |
| Estado, colas, storage, RLS | **Supabase** (2 proyectos, 500 MB + 1 GB) | Es tu base; ya está integrada |
| Entrega pública | **Vercel Hobby + WordPress + Drive/Dropbox** | Landing, SEO y archivo |
| Interacción del usuario | Este agente (tú y yo) | Sin límites de infra, con criterio |

**Regla de oro del 300 %:** ningún trabajo crítico depende de **una** plataforma. Cada uno tiene primario, respaldo y **guardia de cuota** (ver `router.py`).

---

## 3. Tabla maestra de asignación

| Trabajo | Primario | Respaldo | Límite duro | Guardia |
|---|---|---|---|---|
| Render FFmpeg de 70 beats (A-14) | GH Actions: matriz de 20 jobs | Kaggle CPU (4c/30 GB, 12 h) | 6 h/job | partir por beat, no por película |
| Ensamblado final (concat + audio + subs) | Kaggle CPU (1 job, 12 h) | GH Actions (6 h) | 20 GB `/kaggle/working` | `-movflags +faststart`, crf 25 |
| Lip-sync por clip | Kaggle T4 ×2 | MuseTalk en Kaggle (más ligero) | 30 h GPU/sem | 1 sesión = N clips |
| Generación de imágenes (keyframes) | Cloudflare `flux-1-schnell` (~231 img/día) | NIM/OpenRouter vision, SDXL local en Kaggle CPU | 10 000 neuronas/día | lote de 40/día, no 200 |
| Transcripción | Workers AI Whisper (~243 min/día) | Groq Whisper (2 h/día) | 100 req/día en Groq | trocear a ≤ 10 min |
| TTS narración | Workers AI MeloTTS / Piper en GH Actions | Groq Orpheus (100 req/día) | 1,2 k tok/min | cachear por frase |
| LLM del bot (respuesta < 1 s) | Workers AI `gpt-oss-20b` (~379 req/día) | NIM 40 rpm | 10 000 neuronas | presupuesto por hora |
| LLM "razonamiento" | NIM (Llama 3.3 70B, 40 rpm) | OpenRouter `:free` 50/día | prototipado | nunca en ruta de cliente |
| Estado del CRM | Supabase Postgres | Google Sheets | 500 MB | índices + purga mensual |
| Archivos y vídeos | Supabase Storage (1 GB) | Drive / Dropbox | 100 MB por envío | comprimir antes de subir |
| Agenda de demos | Google Calendar | Notion | — | confirmación por Gmail |
| Landing de campaña | Vercel Hobby | WordPress (página) | 100 GB/mes, uso no comercial | estático = 0 funciones |
| Contenido SEO | WordPress | Notion → borrador | — | 1 post/día |
| Tareas y seguimiento | Linear | Notion | — | sincronía manual |
| Analítica y facturación | **no hay gratis fiable** → Sheets | — | — | exportar a Sheets |

---

## 4. Los conectores, uno por uno (verificado contra su esquema real)

Los 11 activos hoy y para qué sirven **de verdad**:

| Conector | Lo que puede hacer (confirmado) | Papel en el bot de ventas | Papel en la fábrica de vídeo |
|---|---|---|---|
| **Gmail** | buscar/leer hilos, etiquetas, borradores, enviar con adjunto ≤ 18 MB, responder en hilo, leer PDF/DOCX/XLSX adjuntos | Secuencia de prospección, respuestas en hilo, extracción de datos de adjuntos | Enviar el MP4 final (< 18 MB) o el enlace + SRT |
| **Google Sheets** | leer/escribir, `query_table` tipo SQL, formato, validación, gráficos, pestañas | **CRM ligero**: leads, estado, próxima acción, scoring. Sirve de panel | Inventario de beats, tiempos, coste por plano |
| **Google Drive** | (ya usado) subir/descargar, permisos públicos | Repositorio de propuestas y creatividades | Archivo maestro de la obra |
| **Google Docs** | documentos colaborativos | Propuestas, guiones de venta, contratos borrador | Guion de narración, dossier técnico |
| **Google Slides** | presentaciones | Deck de venta a partir de la Sheet | Storyboard |
| **Google Calendar** | eventos y disponibilidad | **Agendar la demo** tras el primer sí; recordatorios | Calendario de publicaciones |
| **Dropbox** | subir/bajar, enlaces compartidos con caducidad y contraseña, versiones, carpetas compartidas con permisos | **Entrega de material pesado** al cliente con enlace revocable | Intercambio de brutos con colaboradores |
| **Notion** | páginas y bases de datos | Base de conocimiento del producto, objeciones y respuestas | Wiki del proyecto |
| **Linear** | issues y proyectos | Cola de trabajo comercial / incidencias | Backlog técnico de la fábrica |
| **Supabase** | Postgres + Storage + Edge Functions (500 k invocaciones/mes) | **Cerebro**: leads, conversaciones, embeddings, webhooks | Estado de trabajos y colas |
| **Vercel** | proyectos, deploy desde git o ficheros, env vars, dominios, webhooks, feature flags | Landing de campaña + endpoint serverless gratis | Página de la obra / player |
| **WordPress** | posts, páginas, medios, categorías, etiquetas, comentarios | **SEO**: 1 artículo diario que capta búsquedas | Making-of, notas de prensa |
| **Figma** | ❌ desconectado | — | — |

**Combinación que nadie explota y sí funciona:** WordPress publica el artículo → Vercel sirve la landing → Supabase registra el lead → Sheets lo puntúa → Calendar agenda → Gmail confirma → Notion guarda la objeción → Linear abre la tarea. Todo gratis, todo auditable.

---

## 5. Bot de ventas: arquitectura gratis, con presupuestos

### 5.1 Canales por coste real
| Canal | Coste | Veredicto |
|---|---|---|
| **Telegram Bot API** | **0 $**, ~30 msg/s | **Canal primario** |
| WhatsApp Cloud API | 1 000 servicios/mes gratis, luego ~0,0077 $ | Secundario (solo leads calientes) |
| Gmail | gratis, cuidado con límites de envío | Prospección y cierre |
| Web (Vercel + Supabase) | gratis | Formulario y catálogo |

### 5.2 Cadena de decisión (todo en `router.py`)
```
mensaje entrante
  → Supabase: ¿contacto existe? ¿estado? (nuevo / interesado / demo / perdido)
  → Workers AI gpt-oss-20b  ← 80 % del tráfico (barato y rápido)
       └ si 429 / cuota agotada → NVIDIA NIM 40 rpm
             └ si 429 → OpenRouter :free (50/día)
                  └ si todo falla → respuesta plantilla + ticket en Linear
  → si intención = "demo": Calendar (huecos) → propone 2 franjas
  → si intención = "precio": Sheet de tarifas (query_table)
  → si intención = "material": Dropbox shared link con caducidad
  → todo se registra en Supabase + resumen diario a Sheets
```

### 5.3 Presupuestos diarios que hay que respetar (si no, el bot se queda mudo a media tarde)
| Recurso | Presupuesto | Reparto sugerido |
|---|---|---|
| Neuronas Cloudflare | 10 000/día | 70 % chat (≈265 respuestas), 15 % imágenes, 15 % reserva STT |
| NIM | ~40 rpm, sin tope diario publicado | solo picos y razonamiento |
| OpenRouter | 50 req/día | último recurso |
| Groq | 100 req/día (nuevo) | tareas programadas, no chat |
| Supabase DB | 500 MB | texto + embeddings; **no** guardar vídeo |
| Supabase Storage | 1 GB | solo material de entrega, con purga a Drive |

### 5.4 Lo que hay que evitar
- Poner **NIM** en la ruta del cliente: sus términos son **prototipado, no producción**.
- Usar **HF Spaces `cpu-basic`** como backend: ya no es gratis para crear.
- Guardar los MP4 en Supabase Storage: 1 GB se llena con dos entregas.
- Depender de **Vercel Functions** para cargas largas: Hobby + uso no comercial.

---

## 6. Escalar Kaggle a nivel profesional (lo que hace la comunidad, verificado)

### 6.1 Lo que la comunidad hace distinto a nosotros
| Práctica | Nosotros ahora | Nivel profesional |
|---|---|---|
| Tipo de kernel | notebook con celdas | **script kernel** (`kernel-metadata.json`) → un push, un resultado, sin estado oculto |
| Lanzamiento | `save_notebook` + sesión interactiva | `kaggle kernels push -t 7200` (timeout duro puesto de antemano) |
| Guardia de cuota | ninguna | **rechazar nuevos pushes al 80 %** de cuota y matar kernels de más de 2 h |
| Pesos del modelo | descarga 5 GB cada vez | **Dataset privado** con los pesos → 0 s de descarga, sin depender de HF |
| Salida | URLs firmadas (caducan en 2 h) | **ficheros en `/kaggle/working` + Dataset de salida** → descarga con `kaggle kernels output` cuando quieras |
| Uso de la GPU | 1 clip por sesión | **1 sesión = cola de N trabajos** (ya lo hacemos con `jobs.json`: mantenerlo) |
| Uso de las 2 T4 | solo una | partir el lote en 2 procesos con `CUDA_VISIBLE_DEVICES=0/1` → 2× |
| CPU | desaprovechada | **CPU de Kaggle: 4 núcleos / 30 GB, 12 h, SIN cuota semanal** → ahí va FFmpeg, escalado, ensamblado |
| Horario | cuando toca | empujar en madrugada UTC (02:00-06:00) → colas cortas |
| Sesiones | interactivas abiertas | **nunca dejar una sesión interactiva abierta**: consume cuota a 1 h/h aunque no ejecutes nada |

### 6.2 Arimética honesta de la cuota
- 30 h/semana de T4 ×2 ≈ **4,3 h/día**.
- LatentSync 1.5 a 20 pasos en T4: ~0,6-1,2 s de vídeo por segundo de proceso para clips de 6-9 s (medido en el smoke: 159 s de GPU para 2 clips de ~6 s, incluida carga de pesos). Presupuesto realista: **300-500 clips cortos por semana** si se hace batching; **≈40** si se abre una sesión por clip.
- Conclusión: el factor 300 % en GPU **no es más GPU, es menos arranques**.

### 6.3 Plan de escalado en 4 saltos
1. **Salto 1 (hoy):** pesos a Dataset privado + salida a Dataset. Elimina los dos fallos más frecuentes (descarga y URLs caducadas).
2. **Salto 2:** convertir el notebook en **script kernel** y lanzarlo por REST (`kernels/push`). Ya no dependes del MCP ni de guardar versiones.
3. **Salto 3:** **cola única**: un `jobs.json` con 50 clips, una sesión, dos GPUs en paralelo → mismo coste de cuota, 2× rendimiento.
4. **Salto 4:** **orquestador en GitHub Actions** que (a) preprocesa en 20 jobs, (b) empuja el kernel de GPU cuando la cola está vacía, (c) recoge el Dataset, (d) ensambla en Kaggle CPU, (e) publica en Drive/Vercel/WordPress. Coste: 0.

---

## 7. Los 6 multiplicadores concretos (el "300 %")

| # | Multiplicador | Cómo | Ganancia estimada |
|---|---|---|---|
| M1 | **Paralelismo masivo** | GH Actions matriz de 20 jobs (repo público) | 20× en render CPU |
| M2 | **Batching** | 1 sesión GPU = N clips | 5-10× en GPU |
| M3 | **Cache de artefactos** | pesos/venv/plantillas en Dataset y en cache de Actions | -5 GB y -30 s por arranque |
| M4 | **Reciclar residuos** | CPU de Kaggle sin cuota + GPU de Kaggle para pre/post | +12 h/día de cómputo gratis |
| M5 | **Enrutado por presupuesto** | `router.py` con guardias y degradación | el bot no se queda mudo nunca |
| M6 | **Reutilización de assets** | 105 PNG → beats + carrusel + artículos WP + deck | 1 render, 6 piezas de marketing |

---

## 8. Vetos técnicos (no volver a intentarlos)

1. Cola de GPU como camino crítico → **si hay cola, se cambia de recurso**, no se espera (hoy: 1 h 50).
2. URL firmada como canal de retorno → caduca en 2 h; usar Dataset/`kernels output`.
3. Sesión interactiva de Kaggle abierta → quema cuota.
4. HF Spaces CPU como backend → gradado.
5. NIM en producción → incumple términos.
6. Groq para chat de volumen → 100 req/día desde hoy.
7. Koyeb / Fly / Railway como always-on → tarjeta o hibernación.
8. Oracle sin carga → te lo reclaman a los 7 días.
9. Ficheros > 100 MB por conector → no pasan (ya nos pasó con Drive).
10. Vídeo sin `-movflags +faststart` → no se reproduce en el visor.

---

## 9. Hoja de ruta 72 h

| Bloque | Entregable | Plataforma | Verificación |
|---|---|---|---|
| H1-4 | Repo público `fabrica` con matriz de 20 jobs para render | GH Actions | 20 jobs verdes, artefactos subidos |
| H4-8 | Pesos LatentSync como Dataset privado + script kernel | Kaggle | descarga en 0 s, `kernels output` con 2 MP4 |
| H8-12 | Cola única de 50 clips, 2 T4 en paralelo | Kaggle | cuota consumida / clips = mínimo |
| H12-24 | Bot Telegram + router con presupuestos | Oracle + Supabase + Workers AI | 200 mensajes sin agotar neuronas |
| H24-36 | CRM en Sheets + agenda Calendar + secuencia Gmail | Conectores | lead → demo agendada end-to-end |
| H36-48 | Landing Vercel + 3 artículos WordPress | Vercel + WordPress | indexable, sin funciones de pago |
| H48-72 | Ensamblado final A-14 con lip-sync | Kaggle CPU | MP4 720p faststart reproducible |

---

## 10. Fuentes (fechadas)

- Kaggle — cuota GPU ~30 h/sem, T4 ×2, P100 retirada 15-sep-2026, CPU 4c/30 GB sin cuota, 2 sesiones batch (reportado por la comunidad): fastero.com/blog/kaggle-gpu · fastero.com/blog/kaggle-notebooks · nandigamharikrishna.substack.com · docs de Kaggle "Efficient GPU Usage".
- GitHub Actions — 4 vCPU/16 GB, gratis e ilimitado en repos públicos, 20 jobs concurrentes, 6 h/job: docs.github.com/actions/reference/limits · sengi.run · superci.dev.
- Cloudflare Workers AI — 10 000 neuronas/día, 41,14 neuronas/min de Whisper, flux-1-schnell ~231 img/día: developers.cloudflare.com/workers-ai/platform/pricing (12-nov-2026).
- NVIDIA NIM — sin créditos, ~40 rpm, solo prototipado: build.nvidia.com FAQ · klymentiev.com/blog/nvidia-nim-free-credits (28-nov-2026).
- OpenRouter — 20 rpm, 50/día: openrouter.ai/pricing · betterclaw.io (10-dic-2026).
- Groq — 10 rpm / 100 rpd desde **14-dic-2026**: klymentiev.com/blog/groq-api-free-tier.
- Oracle — Always Free ARM 2 OCPU/12 GB, recuperación por inactividad: infoq.com/news/2026/07/oracle-cloud-free-tier-limits · dev.to (21-ago-2026).
- HF Spaces — cpu-basic gradado, ZeroGPU 2 Spaces/5 min día: huggingface.co/docs/hub/spaces-overview (9-nov-2026).
- Fly/Railway/Render/Koyeb/Glitch — estado real: snapdeploy.dev/state-of-free-hosting (3-dic-2026).
- WhatsApp Cloud API — 1 000 mensajes de servicio gratis/mes desde 1-oct-2026: reflektlab.ai (7-dic-2026) · medium/@hessy6432 (10-dic-2026).
- Modelos de lip-sync — LatentSync 1.5 8 GB / 1.6 18 GB; MuseTalk 4 GB, MIT; Wav2Lip **no comercial**: sadtalker.ai/open-source-lip-sync-models (2-dic-2026) · forgepc.co.uk · tomodahinata.com.

---

*Documento vivo. Se actualiza cuando una plataforma cambie su letra pequeña, que es cada 3-6 semanas.*

---

## 11. Comprobado en vivo (14-dic-2026, 19:44–20:06 UTC)

El multiplicador M1 dejó de ser teoría. Repo público **`RomeDominus/fabrica-ventas`**,
workflow `Fábrica · render paralelo`, ejecución real:

| Métrica | Valor medido |
|---|---|
| Jobs en paralelo | **6 render + preparar + ensamblar = 8** (el tope del plan es 20) |
| Duración por job | 27–50 s (incluye arranque de runner y `setup-python`) |
| Run completo | ~5 min de punta a punta |
| Coste | **0 USD**, repositorio público |
| Salida | `entrega_final.mp4` · 29 s · 1280×720 · 24 fps · 819 KB · 7 artefactos |
| Pruebas unitarias | **24/24 en verde** |

**Dos fallos reales encontrados y corregidos en el proceso** (quedan documentados en el repo):
1. Un job se quedó colgado >8 min en `sudo apt-get update` → sustituido por el wheel
   `imageio-ffmpeg` (segundos, sin sudo) + `timeout-minutes`.
2. El `concurrency` con `cancel-in-progress: false` hacía que un run colgado
   **bloqueara la cola en silencio** y los siguientes esperaran sin avisar →
   cambiado a `true`. Lección general: en workflows gratis, un `concurrency`
   mal puesto cuesta más tiempo que el propio render.

`workflow_dispatch` devuelve **403** con este token (falta permiso de Actions);
el disparo por **push** a `entrega.json` funciona y es suficiente.
