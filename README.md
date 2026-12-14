# Fábrica de ventas · servicios creativos y audiovisuales

Bot de ventas multicanal + fábrica de entrega. **Coste de infraestructura: 0.**
Ninguna pieza depende de una sola plataforma; todas tienen respaldo y presupuesto.

```
cliente ──► Telegram / WhatsApp / Web / Email
                │
                ▼
        canales/adaptadores.py      ← normaliza y decide (determinista)
                │
        ┌───────┴────────┐
        ▼                ▼
 nucleo/flujo.py    nucleo/cotizador.py    ← estado, score, precio auditable
        │                │
        └───────┬────────┘
                ▼
        nucleo/router_llm.py       ← redacta con presupuesto: CF → NIM → OpenRouter
                │
                ▼
   Supabase (estado) + Sheets (CRM) + Calendar (demo) + Gmail (cierre)
                │
                ▼ (si se gana)
   workers/render_pieza.py  →  GitHub Actions: 20 jobs × 4 vCPU  =  80 vCPU gratis
```

## Qué está probado

```bash
python3 -m unittest discover -s pruebas -v     # 24 pruebas, sin red, sin claves
python3 demo.py                                 # conversación real por las 4 puertas
python3 workers/render_pieza.py --manifiesto entrega.json --id pieza-01
```

Las 24 pruebas cubren: catálogo y búsqueda tolerante, cotizador (urgencia,
volumen, rango, avisos), máquina de estados, extracción de presupuesto/plazo/
duración, las 4 puertas, la degradación del router ante 429 y el caso de
**presupuesto insuficiente → recorte de alcance**.

## Decisiones de negocio que están en el código (no en el prompt)

| Regla | Dónde | Por qué |
|---|---|---|
| El bot da **rango**, nunca precio cerrado | `cotizador.MARGEN_RANGO` | el cierre lo hace una persona |
| Plazo corto **encarece** (hasta +60 %) | `cotizador.RECARGO_PLAZO` | protege producción |
| 3+ piezas **descuentan** (hasta −15 %) | `cotizador.DESCUENTO_VOLUMEN` | empuja paquetes |
| Presupuesto < 70 % del precio → **recorta metraje** | `adaptadores.UMBRAL_PRESUPUESTO` | no se pierde el lead |
| Queja → **siempre humano** | `flujo.aplicar_mensaje` | no se negocia con un bot |
| El LLM **redacta, no decide** | `flujo.siguiente_accion` | cero alucinaciones de precio/plazo |
| Cupo agotado → **baja de proveedor** | `router_llm.responder` | el bot nunca se queda mudo |

## Las 4 puertas

| Canal | Entrada | Coste real | Nota |
|---|---|---|---|
| **Telegram** | `adaptadores.telegram(payload)` | 0 $ | canal primario, ~30 msg/s |
| **WhatsApp** | `adaptadores.whatsapp(payload)` | 1 000 mensajes/mes gratis | el adaptador devuelve `consumo_servicio` para el contador |
| **Web** | `adaptadores.web(payload)` | 0 $ | formulario de Vercel → Supabase Edge |
| **Email** | `adaptadores.email(payload)` | 0 $ | Gmail: hilos, adjuntos ≤18 MB |

## Presupuestos diarios (los que no se pueden pasar)

| Proveedor | Cupo | Se agota → |
|---|---|---|
| Cloudflare Workers AI | 10 000 neuronas/día (~380 respuestas) | pasa a NIM |
| NVIDIA NIM | ~40 rpm, sin tope diario publicado | pasa a OpenRouter |
| OpenRouter `:free` | 50 req/día | plantilla + ticket en Linear |

`router_llm.presupuesto()` devuelve el consumo del día. El estado se guarda en
`cupo.json` (ignorado por git) o en la tabla `cupo_diario` de Supabase.

## Puesta en marcha (30 minutos)

1. **Supabase**: SQL Editor → pegar `supabase/schema.sql` → ejecutar.
2. **Secretos** (Settings → Secrets → Actions, nunca en el repo):
   `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `CF_ACCOUNT_ID`, `CF_AI_TOKEN`,
   `NVIDIA_API_KEY`, `OPENROUTER_API_KEY`, `TELEGRAM_TOKEN`, `WHATSAPP_TOKEN`.
3. **Telegram**: hablar con @BotFather → `/newbot` → token → `setWebhook` a la
   Edge Function de Supabase.
4. **Landing**: `vercel` con el formulario apuntando a la misma Edge Function.
5. **Fábrica**: subir `entrega.json` al repo → el workflow renderiza en 20 jobs
   y deja `entrega_final.mp4` como artefacto.

## Estructura

```
catalogo.csv              precios: única fuente de verdad
nucleo/catalogo.py        carga + búsqueda tolerante a acentos y guiones
nucleo/cotizador.py       cálculo puro y auditable
nucleo/flujo.py           estados, score, siguiente acción
nucleo/router_llm.py      LLM con presupuesto y degradación
canales/adaptadores.py    4 puertas + sesiones
workers/render_pieza.py   render de una pieza (lo llama la matriz de Actions)
.github/workflows/render.yml   20 jobs en paralelo + ensamblado
supabase/schema.sql       tablas, trigger, vista de embudo, RLS
pruebas/                  24 pruebas offline
demo.py                   conversación demostrativa
```

## Lo que este repo NO hace

- No guarda secretos (ni en el código ni en los `entrega.json`).
- No promete precios ni plazos sin humano.
- No usa modelos `:free` para datos sensibles: los proveedores gratuitos pueden
  registrar prompts (ver la nota de privacidad de OpenRouter).
- No vende datos: los leads viven en tu Supabase.

## Licencia

MIT para el código. El catálogo y los precios son tuyos.

---

## Puertas vivas (desplegado el 14-dic-2026)

Servicio desplegado como **Supabase Edge Function** `bot` (Deno), proyecto `kxmmxatmbruutheyuelm`,
`verify_jwt: false` (el webhook lo llama Telegram, no un usuario).

| Ruta | Qué hace | Probado |
|---|---|---|
| `GET  /functions/v1/bot` | Landing HTML autocontenida (formulario → cotiza) | ✅ |
| `GET  /functions/v1/bot/salud` | Estado, secretos presentes (booleanos), catálogo | ✅ |
| `POST /functions/v1/bot/cotizar` | `{mensaje, canal?, contacto?, nombre?}` → rango + lead | ✅ 4 cotizaciones reales |
| `POST /functions/v1/bot/telegram` | Update de Telegram → responde por Bot API | ✅ en seco (falta token) |
| `GET  /functions/v1/bot/leads` | Últimos 20 leads (cabecera `x-api-secret`) | ✅ |

Base: `https://kxmmxatmbruutheyuelm.supabase.co/functions/v1/bot`

### Secretos (en Supabase → Edge Functions → Secrets; NUNCA en el repo)

| Nombre | Para qué | Estado |
|---|---|---|
| `SUPABASE_SERVICE_ROLE_KEY` | insertar leads | puesto (automático) |
| `CF_ACCOUNT_ID`, `CF_API_TOKEN` | redactar con Workers AI (`llama-3.1-8b`) | puestos |
| `API_SECRET` | proteger `/leads` | puesto |
| `TELEGRAM_SECRET` | validar cabecera del webhook | puesto |
| `TELEGRAM_BOT_TOKEN` | responder de verdad en Telegram | **falta** (BotFather) |
| `NVIDIA_API_KEY` | redactor alternativo (NIM) | opcional |

### Regla anti-alucinación de precios

El importe SIEMPRE lo calcula el motor determinista (`nucleo/cotizador.py` ↔ `edge/nucleo.js`).
La IA solo reescribe el texto: si la respuesta del modelo no contiene cifras, se descarta y se
usa la plantilla. Verificado: spot 45 s + música → subtotal 1.130 + 67,8 → total 1.197,8
(rango 1.054–1.342) y el texto del modelo repitió exactamente esas cifras.

### Activar la puerta de Telegram (2 minutos, gratis)

1. En Telegram, hablar con **@BotFather** → `/newbot` → nombre y usuario → copiar el token.
2. Pegar el token como secreto `TELEGRAM_BOT_TOKEN` en Supabase.
3. Registrar el webhook:
   ```bash
   curl "https://api.telegram.org/bot<TOKEN>/setWebhook" \
     -d "url=https://kxmmxatmbruutheyuelm.supabase.co/functions/v1/bot/telegram" \
     -d "secret_token=<TELEGRAM_SECRET>"
   ```
   No hay que tocar código: la misma función empieza a enviar mensajes al detectar el token.

## Enjambre de producción (8 especialistas)

Ver **`EQUIPO_ENJAMBRE.md`**. Resumen: `equipo/orquesta.py` coordina guionista, psicólogo,
dialoguista, director de arte, director de fotografía, editor, supervisor de VFX y QA;
`workers/material.py` trae material real de Pexels/Pixabay con caché; `workers/voz_subtitulos.py`
genera voz gratis (edge-tts) y subtítulos exactos; `workers/montar_spot.py` monta con FFmpeg.
33 pruebas en verde (`python3 -m pytest pruebas/ -q`).
