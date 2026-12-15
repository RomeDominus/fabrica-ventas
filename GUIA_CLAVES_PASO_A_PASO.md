# Guía de claves — paso a paso, con lo que está comprobado hoy (14-dic-2026)

## 0. Resumen de lo que acabas de mandar

| Clave | ¿Sirve? | Qué pasa exactamente |
|---|---|---|
| **Pexels** `4jvazoxS…` | ✅ **sí, conectada** | Busca y descarga clips reales. Ya está en `.privado/api_material.json` |
| **Pixabay** `12750092-…` | ✅ **sí, conectada** | Devuelve 200 con resultados. Es la clave de *ejemplo* de su documentación, no tuya (funciona, pero puede caerse: mejor la tuya, ver §3) |
| **NVIDIA** `ID43808a10-…` | ❌ **no es la clave** | Ese es el **identificador** de la clave. La API responde `401 Invalid JWT serialization` en chat. Las claves reales empiezan por `nvapi-` (ver §2) |
| **GitHub Models** | ❌ **imposible** | No es un problema de permisos: **GitHub retiró el servicio el 30-jul-2026**. El `200 text/plain "OK"` es el servicio apagado (ver §1) |

---

## 1. GitHub Models — ya no se puede (y me corrijo)

Te dije antes «sirve en cuanto generes un token con `models:read`». **Eso era falso y lo retiro.**
El changelog oficial de GitHub dice: *«GitHub Models is being fully retired on July 30, 2026 —
no longer available to new customers»*. Por eso `models.github.ai` contesta `200` con la palabra
`OK` en texto plano: no hay API detrás.

**No gastes tiempo creando el token: no va a funcionar.** Ya lo dejé marcado en el router
(`equipo/proveedores.py`) con ese mensaje exacto, para que no vuelva a confundir a nadie.

Qué usamos en su lugar (gratis y vivo):
- **Cloudflare Workers AI** → ya conectado, `llama-3.1-8b`, 10.000 neuronas/día.
- **NVIDIA NIM** → 34 modelos disponibles, en cuanto pegues la clave buena (§2).
- **Groq** → 100 peticiones/día, si algún día quieres otro respaldo.

---

## 2. NVIDIA NIM — de dónde se saca la clave de verdad (5 minutos)

Lo que pegaste (`ID43808a10-5f06-4cae-afc0-9e1a78cdbf6c`) es el **ID interno** de la clave.
La clave es una cadena larga que empieza por `nvapi-` y se muestra **una sola vez**.

1. Entra en <https://build.nvidia.com/> con la misma cuenta.
2. Arriba a la derecha, clic en tu avatar → **API Keys** (o ve directo a
   <https://build.nvidia.com/settings/api-keys>).
3. Ahí verás la clave llamada **NVIDIA Build-Autogen-12**. Pulsa **Copy Key** / el icono de copiar
   (no la columna del nombre ni el ID).
4. Debe empezar por `nvapi-` y tener ~70 caracteres. Si ves solo `ID4380…`, estás copiando la
   columna equivocada.
5. Si no aparece el botón de copiar (porque ya la copiaste una vez y no se vuelve a mostrar):
   genera una **nueva** con **+ Generate API Key** y copia esa.
6. Pégamela aquí y yo la guardo en `.privado/llaves_ia.json` (permisos 600, fuera de GitHub) y la
   pruebo contra un modelo vivo. Verificado ahora mismo: el modelo `meta/llama-3.1-8b-instruct`
   **está retirado (HTTP 410)**; los vivos son `nvidia/nemotron-3.5-lightning-30b-a3b`,
   `nvidia/nemotron-3.5-bolt-e4b`, etc. Ya dejé configurado el primero.

Comprobación que haré al recibirla:

```bash
curl https://integrate.api.nvidia.com/v1/chat/completions \
  -H "Authorization: Bearer nvapi-…" -H "Content-Type: application/json" \
  -d '{"model":"nvidia/nemotron-3.5-lightning-30b-a3b","messages":[{"role":"user","content":"di ok"}],"max_tokens":8}'
```

Si devuelve `choices`, está buena.

---

## 3. Pixabay — tener clave propia en vez de la de la documentación

La que pegaste es la del ejemplo de sus docs; funciona hoy (la probé: 200, 20 resultados) pero la
comparte medio internet y puede agotarse. La tuya tardas 1 minuto:

1. Entra en <https://pixabay.com/> y crea cuenta (gratis, con email; no pide tarjeta).
2. Con la sesión abierta, ve a <https://pixabay.com/api/docs/>.
3. Arriba del todo, en la línea que empieza por **«Your API key:»**, está **tu** clave
   (formato `NNNNNNNN-XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX`).
4. Cópiala y pégamela. Yo la sustituyo en `.privado/api_material.json`.

Nota: su límite es 100 peticiones por 60 s y **exigen cachear 24 h**; nuestro `material.py` ya
cachea por id en disco, así que cumplimos.

---

## 4. BotFather — el token de Telegram (3 minutos)

Sin esto el bot está armado pero mudo (la puerta `/telegram` ya responde y guarda el lead; solo
falta que pueda enviar el mensaje).

1. Abre Telegram y busca **@BotFather** (el verificado, con la marca azul).
2. Escríbele: `/newbot`
3. Te pide **nombre visible**: escribe por ejemplo `Fábrica de Ventas`.
4. Te pide **usuario**: debe ser único y **terminar en `bot`**. Ejemplo: `FabricaVentasCR_bot`.
   Si está cogido, prueba `FabricaVentasCR2026_bot`.
5. Te responde con algo así:
   ```
   Use this token to access the HTTP API:
   8765432109:AAH-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```
   **Ese es el token.** Cópialo entero (números, dos puntos, guion y letras).
6. Pégalo aquí. Yo hago el resto:
   - lo guardo como secreto `TELEGRAM_BOT_TOKEN` en Supabase (cifrado, nunca en GitHub);
   - registro el webhook con `TELEGRAM_SECRET` (ya generado) para que nadie más pueda llamarlo;
   - te digo el `@usuario` para que le escribas `/start` y comprobamos que contesta con cotización.

Opcional, si lo quieres en un grupo: en BotFather `/setjoingroups` → `Enable`, y `/setprivacy` →
`Disable` (así lee todos los mensajes del grupo, no solo los que empiezan por `/`).

---

## 5. Estado real de las conexiones (comprobado, no supuesto)

| Pieza | Estado | Dónde vive |
|---|---|---|
| Cerebro (LLM) | ✅ Cloudflare Workers AI | secreto en Supabase + `.privado` |
| Material de vídeo | ✅ Pexels y Pixabay | `.privado/api_material.json` |
| Voz + subtítulos | ✅ edge-tts (gratis, sin clave) | — |
| Leads | ✅ tabla `leads` en Supabase | `kxmmxatmbruutheyuelm` |
| Web | ✅ landing + `/cotizar` + `/salud` | edge function `bot` |
| Telegram | ⚠️ armado, falta token | §4 |
| Segunda IA (NVIDIA) | ⚠️ clave mal copiada | §2 |
| GitHub Models | ❌ retirado por GitHub | §1 |

Con las tres claves (§2, §3, §4) el sistema queda completo: pides un spot por Telegram, el
enjambre lo produce y te devuelve el enlace.
