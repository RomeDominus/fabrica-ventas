# El enjambre de producción — 8 especialistas, todo en CPU y gratis

Pieza terminada: `salidas/spot_cafeteria_liberia_720x1280.mp4` · 28,1 s · 720×1280 · 30 fps ·
4,26 MB · QA **95/100 APTO** · material real de Pexels (cafetales de Costa Rica).

## Cómo está organizado

```
BRIEF (producto, público, tono, duración, CTA)
  │
  ├─ 1. GUIONISTA ......... escribe el spot (gancho → beneficio → prueba → CTA)
  ├─ 2. PSICÓLOGO ......... audita deseo / objeción / prueba social / facilidad y reescribe
  ├─ 3. DIALOGUISTA ....... deja las líneas decibles y elige voz
  │      └─ GUARDARRAÍL determinista: borra cualquier cifra comercial inventada
  ├─ 4. DIRECTOR DE ARTE .. convierte el guion en búsquedas de material filmables
  ├─ 5. DIRECTOR DE FOTO .. luz, lente, encuadre, paleta
  ├─ 6. EDITOR ............ ritmo y duración de cada corte
  ├─ 7. SUPERVISOR VFX .... grano, viñeta, zoom, color (solo lo que FFmpeg hace solo)
  │
  ├─ MATERIAL REAL ....... Pexels / Pixabay (claves gratuitas, con caché y créditos)
  ├─ VOZ ................. edge-tts, gratis y sin clave, línea a línea
  ├─ SUBTÍTULOS .......... exactos por construcción (se mide cada trozo de audio)
  ├─ MONTAJE ............. FFmpeg: 720×1280, BT.709, rótulos con ajuste automático
  │
  └─ 8. QA ............... mide el archivo y dictamina APTO/REHACER (puede ordenar repetición)
```

Cada rol es un `system prompt` con oficio real y **un respaldo determinista**: si no hay red,
el pipeline sigue y produce igual. Nunca se queda sin plan.

## Medido en la última pasada (8 turnos, todos con JSON válido)

| Rol | Proveedor | Latencia |
|---|---|---|
| Guionista | cloudflare | 1.188 ms |
| Psicólogo | cloudflare | 2.659 ms |
| Dialoguista | cloudflare | 1.371 ms |
| Director de arte | cloudflare | 2.048 ms |
| Director de fotografía | cloudflare | 1.736 ms |
| Editor | cloudflare | 1.255 ms |
| VFX | cloudflare | 1.381 ms |
| QA | cloudflare | 366 ms |

Coste: **0 USD**. Un spot completo tarda ~38 s de reloj (incluye descarga de material y encode).

## Veredicto de proveedores (probados hoy, no de oídas)

| Proveedor | Estado real | Veredicto |
|---|---|---|
| **Cloudflare Workers AI** | ✅ funciona, `llama-3.1-8b`, 200-2.600 ms | **Cerebro principal.** 10.000 neuronas/día |
| **GitHub Models** | ❌ el token actual **no está autorizado**: `models.github.ai` responde `200 text/plain "OK"` en vez de JSON | Sirve en cuanto generes un token con permiso `models:read`. Se queda como último eslabón |
| Groq | ⚠️ sin clave; 100 peticiones/día gratis | Buen respaldo por velocidad (no lo tenemos aún) |
| NVIDIA NIM | ⚠️ sin clave; el fichero que hay no contiene una `nvapi-…` válida | Pendiente de clave |
| Hugging Face Inference | ⚠️ sin token | Cuota mensual, útil para modelos concretos |
| Together AI | ❌ pide cuenta/registro con crédito | Descartado por la regla de «ninguna tarjeta» |
| PythonAnywhere | ❌ 100 s de CPU/día | Inservible para vídeo |
| Workers *deploy* (Cloudflare) | ❌ 403 al publicar scripts con este token | Por eso el webhook vive en Supabase |

## Fallos reales encontrados y corregidos en esta sesión

1. **Nombre de modelo cruzado**: el router mandaba `openai/gpt-4o-mini` a Cloudflare → HTTP 400.
   Ahora hay tabla `MODELOS` por proveedor.
2. **Dos formatos de respuesta** en Workers AI (`{"response":…}` y formato OpenAI `{"choices":…}`):
   se normalizan los dos.
3. **El dialoguista devolvía una descripción** («una voz femenina, amable») en lugar de un id:
   `normalizar_voz()` la traduce contra las 45 voces `es-*` reales.
4. **El psicólogo inventó un descuento del 10 %**: ahora hay guardarraíl determinista que borra
   cifras comerciales salvo que estén literalmente en el brief. Probado con 5 casos, incluido el
   falso negativo de «dos por uno» que la primera versión dejaba pasar.
5. **`-shortest` acortaba el vídeo** a la voz (21 s en vez de 28): ahora `apad` + estirado de planos.
6. **Pexels devolvía 403** desde Python: era el *user-agent* de urllib (Cloudflare). Se envía UA propio.
7. **Rótulos fuera de cuadro** (heredado del tráiler): el tamaño de fuente se calcula del ancho útil.

## Uso

```bash
cd fabrica_ventas/equipo
python3 orquesta.py --producto "cafetería de especialidad en Liberia" \
  --publico "oficinistas y estudiantes de Liberia" \
  --tono "cálido, artesanal" --duracion 28 \
  --cta "Pasa hoy y pide el de la casa"
```

Deja el vídeo en `salidas/` y el acta completa (quién dijo qué, latencias, clips usados,
créditos y veredicto del QA) en `equipo/registros/`.

## Claves y créditos

- Clave de Pexels en `.privado/api_material.json` (fuera del repo, permisos 600).
- **Pexels y Pixabay exigen acreditar el origen**: el vídeo cierra con «Material: pexels: autor…».
- Pixabay responde pero no hay clave propia: falta crearla para tener segunda fuente.

---

## Actualización 15-dic-2026: NVIDIA NIM conectado

Clave válida por fin (`nvapi-…`, 70 caracteres). Tres cosas que hubo que descubrir a golpes:

1. **El ID no es la clave.** `ID43808a10-…` devuelve `401 Invalid JWT serialization` en chat
   (aunque `/v1/models` lo acepte, porque listar es público).
2. **El modelo `meta/llama-3.1-8b-instruct` está retirado de NIM** (`410 Gone`, 26-ago-2026).
   Los vivos disponibles para esta clave son los `nvidia/nemotron-3.5-*`.
3. **Son modelos de razonamiento**: sin más, se gastan TODO el presupuesto de tokens pensando
   (`reasoning_tokens: 900` de 900, `content` vacío; probado también con 2.000).
   La solución es `"chat_template_kwargs": {"enable_thinking": false}` → **JSON válido en 0,6 s**.

### Enrutado por rol (lo bueno de tener dos cerebros)

| Rol | Proveedor preferido | Por qué |
|---|---|---|
| Guionista, dialoguista, QA, VFX | **NVIDIA** | exigen precisión de lenguaje y criterio |
| Psicólogo, arte, fotografía, editor | **Cloudflare** | rápidos y creativos; bastan |

Última pasada medida: **4 turnos con NVIDIA + 4 con Cloudflare, 8/8 JSON válido**, spot de 24,1 s,
QA 92/100. Si un proveedor falla o devuelve algo que no es JSON, el router pasa al siguiente
solo (validador `extraer_json` dentro de `charla()`).

### Material: ahora las dos fuentes a la vez

`material.buscar()` **intercala** Pexels y Pixabay en vez de quedarse con la primera que responda.
Medido: 23 resultados para una consulta (15 Pexels + 8 Pixabay), 18 verticales.
Pixabay además ya filtra de verdad por orientación (antes colaba un 1920×1080 en un reel 9:16).
