# Puertas vivas — 14-dic-2026, 20:20 UTC

Estado tras conectar secretos y desplegar el webhook. Todo verificado con llamadas reales
(no hay nada "previsto": lo que sigue devolvió 200 y datos correctos).

## 1. Puerta web + motor de cotización — VIVA

https://kxmmxatmbruutheyuelm.supabase.co/functions/v1/bot

| Comprobación | Resultado |
|---|---|
| `GET /bot` (landing) | **200**, 3.615 bytes, título «Fabrica de Ventas» |
| `GET /bot/salud` | **200**, catálogo de 8 servicios y flags de secretos |
| `POST /bot/cotizar` | **200**, cotización + lead insertado (`status 201`) |
| `GET /bot/leads` con `x-api-secret` | **200**, devuelve los leads reales |
| `GET /bot/leads` sin cabecera | **401** (protección efectiva) |

### Cotizaciones reales devueltas (motor determinista + redacción IA)

| Petición | Cálculo | Rango | Redacción |
|---|---|---|---|
| 5 reels 30 s + subtítulos, 6 d | 4.000 + 200 subtítulos + 1.000 urgencia − 520 volumen = **4.680** | 4.118–5.242 | plantilla |
| video institucional 2 min, 15 d | 680 + 12×120 = **2.120** | 1.866–2.374 | plantilla |
| spot 45 s + música | 1.130 + 67,8 = **1.197,8** | 1.054–1.342 | **cf-workers-ai:llama-3.1-8b** |

En el tercer caso la IA reescribió el texto y **repitió exactamente** las cifras del motor
(1.130 / 68 / 1.198 / rango 1.054–1.342) y cerró ofreciendo la llamada de 15 min. La regla
anti-alucinación es explícita: si la salida del modelo no contiene cifras, se descarta.

## 2. Puerta Telegram — armada, esperando token

`POST /bot/telegram` validado en seco con un update real de Telegram:

```
chat_id 777001 · accion cotizar · «1 x Video institucional: 2120 USD … llamada de 15 min»
envio: { enviado: false, motivo: "falta TELEGRAM_BOT_TOKEN" } · lead_guardado: 201 insertado
```

Falta **solo** el token de @BotFather. Con él, la misma función empieza a enviar mensajes
sin tocar código (y el webhook se protege con `TELEGRAM_SECRET`, ya generado).

## 3. Depósito de resultados — VIVO (arregla la caducidad de 2 h)

`POST https://kxmmxatmbruutheyuelm.supabase.co/functions/v1/subir?nombre=X&carpeta=Y`
con cabecera `x-api-secret`. Prueba: 15 bytes subidos → URL pública **200**.
Sin cabecera → **401**. Sustituye a las URLs firmadas, que expiraban a las 2 h
(la del run en cola expiró a las 20:19 UTC: habría fallado aunque terminase).

## 4. Secretos conectados (nombres; los valores están en Supabase y en `.privado/secretos_edge.json`)

`SUPABASE_SERVICE_ROLE_KEY` (automático) · `CF_ACCOUNT_ID` · `CF_API_TOKEN` ·
`API_SECRET` · `TELEGRAM_SECRET`. Pendiente: `TELEGRAM_BOT_TOKEN`.

El token de Cloudflare **no puede desplegar Workers** (403 en `PUT /workers/scripts`),
pero **sí** ejecuta Workers AI por REST (`llama-3.1-8b-instruct` respondió). Por eso el
redactor del bot es Cloudflare y no un Worker propio.

## 5. Kaggle — diagnóstico, no solución

El kernel `a14-lipsync-latentsync` lleva **>2 h 30 min en `queued`**.
Además, el MCP no puede leer salidas: `download_notebook_output_zip` →
`Permission 'kernelSessions.get' was denied`. Es decir, aunque terminase, el vídeo
no sería recuperable por API con este token.

Mitigación preparada (sin tocar el run, para no perder la posición en cola):

- `lipsync/a14_lipsync_v3.ipynb` — idéntico a v2 salvo la celda de salida, que ahora
  sube por `/subir` y deja `resultados.json`. Requiere el secreto `API_SECRET` en
  Kaggle → Add-ons → Secrets.
- Al liberarse la cola se empuja v3 y el vídeo llega por URL permanente.

Conclusión honesta: **la cola de Kaggle no depende de mi código**. O el límite de
«2 sesiones batch GPU» sigue ocupado por los runs anteriores, o el `queued` es un
throttle de la plataforma. Nada de lo que haga en el notebook lo acelera.
