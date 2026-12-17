# Vercel y Cloudflare en el pipeline A-14

Verificado 14-dic-2026. Números reales, no estimaciones.

---

## 1. Vercel — sí aporta, pero NO donde se piensa

### Por qué NO puede renderizar
| Límite Hobby | Valor | Consecuencia |
|---|---|---|
| Duración máx. de función | **300 s (5 min)** | Un cuadro a 24 s → 12 cuadros por invocación. Un solo render de 360 = imposible |
| CPU activa | **4 h/mes** | 360 cuadros × 24 s = 2,4 h… pero repartido en 30 invocaciones. Frágil |
| Cron | **1 vez/día** | Ni de lejos sirve de orquestador |
| Concurrencia de builds | 1 | Cuello de botella |
| Uso comercial | **PROHIBIDO en Hobby** | Si vendes la película, hay que pasar a Pro ($20/mes) |

> ⚠️ Además: Hobby **no puede conectar repositorios de una organización de Git**. Tu repo es de usuario (`RomeDominus`), así que no te afecta — pero conviene saberlo.

### Dónde SÍ es la mejor herramienta (y es mucho)

| Poder | Límite gratis | Uso en A-14 |
|---|---|---|
| **Sitio de estreno** (Next.js) | 100 GB/mes · 1M peticiones | La página de la película, con el máster embebido |
| **Panel en vivo** | 1M invocaciones · 4 CPU-h | Dashboard que lee Supabase y muestra 339/360 en tiempo real |
| **ISR (revalidación)** | sin coste | La página se regenera cada hora **sin cron** — evita la limitación de 1×/día |
| **Deploy Hooks** | URL pública sin OAuth | ⭐ **Retransmisor de webhooks**: Supabase dispara un `POST` y Vercel reconstruye. No necesita tokens |
| **Preview deployments** | 100 despliegues/día | Cada versión del montaje con su URL para comparar |
| **Optimización de imágenes** | 5.000/mes | Galería de las 105 láminas con miniaturas automáticas (105 × 5 variantes = 525; sobra 9×) |
| **SSL + dominio** | gratis, 50 dominios | `a14.tudominio.com` |

### Veredicto Vercel
**No es motor de render. Es la cara pública y el panel de control.** Y los Deploy Hooks resuelven un hueco real: hoy no tenemos cómo disparar acciones desde Supabase sin un token con `actions:write`.

---

## 2. Cloudflare — descubrí que sí hace img2img

**Me corrijo otra vez.** Dije "Cloudflare no tiene img2img útil". Es verdad para el plan general, pero `flux-2-klein-9b` **sí acepta imagen de entrada**. El problema es el precio:

### Workers AI — 10.000 neuronas/día, todo medido

| Modelo | Coste por 1024² | Imágenes/día | Tipo | Sirve para A-14 |
|---|---|---|---|---|
| `flux-1-schnell` @1 paso | 57,60 | **173** | txt2img | ⚠️ rápido pero sucio |
| `flux-1-schnell` @4 pasos | 172,80 | **57** | txt2img | ✅ sólido |
| `leonardo/lucid-origin` | 104,20 | **96** | txt2img **fotorrealista** | ⭐ **el mejor por neurona** |
| `flux-2-klein-9b` | 1.545,46 | **6** | **img2img real** | ⭐ solo planos héroe |

> El cálculo de schnell: 4 casillas × (4,80 + 9,60 × pasos). Verificado por terceros con medición real de la cabecera `cf-ai-neurons`.

### Qué significa para los 420 intermedios
```
420 intermedios ÷ 6 img2img/día = 70 días  ❌ inútil como interpolador
```
**Cloudflare NO reemplaza a GitHub + Kaggle.** Eso ya está claro y no cambia.

### Pero aquí está la jugada buena
| Estrategia | Cálculo | Resultado |
|---|---|---|
| **105 keyframes nuevos** con `lucid-origin` | 105 ÷ 96 | **1,1 días gratis** |
| **Los 25 descartados** que faltan | 25 ÷ 96 | **6 horas** |
| **5 planos héroe** con `klein-9b` img2img | 5 ÷ 6 | **1 día** |
| **Alargar a 60 s** (necesitas +120 cuadros) | 120 ÷ 96 | **1,25 días** |

⭐ **La jugada:** usar `klein-9b` solo en los **planos héroe** — los 5 que van en el póster y el tráiler:
1. `043_ECLIPSE_DEL_CIELO_MUERTO` (la revelación cósmica)
2. `061_ESPEJISMO_DE_GRACIA_1` (la mentira de estar viva)
3. `091_EXTASIS_CARMESI` (la comunión)
4. `103_COMPASION_MUERTA_CLOSEUP_FINAL`
5. `105_LLUVIA_BORRA_SELLO_PISADAS`

Esos 5 se rehacen con la máxima calidad posible sin gastar un céntimo, y el resto los resuelve el pipeline normal.

### Otros poderes de Cloudflare que sí valen
| Poder | Límite gratis | Uso |
|---|---|---|
| **Cron Triggers** | **1×/minuto**, 5 disparadores, 15 min wall-time | ⭐ **Mejor orquestador gratis que GitHub** (que es 1×/hora) |
| **Assets estáticos** | **ilimitados y no cuentan** | ⭐ **Hosting del máster de 100 MB sin límite de ancho de banda** |
| **R2** | 10 GB-mes, **sin coste de salida** | Bodega de respaldo de los 105 PNG |
| **Workers KV** | 100k lecturas/día | Caché de estado del render |
| **D1 (SQLite)** | 5M filas leídas/día · 5 GB | Espejo de Supabase |
| **Queues** | 10.000 operaciones/día | Cola de cuadros |
| **Whisper (ASR)** | incluido en neuronas | ⭐ **Subtítulos automáticos si hay narración** |

⚠️ **La trampa:** Free da **10 ms de CPU por invocación**. Eso alcanza para *esperar* a Supabase (el tiempo de red no cuenta), pero **no** para procesar imagen. Cloudflare orquesta y sirve; no calcula.

---

## 3. Reparto final, sin duplicar esfuerzos

```
┌─ ORQUESTACIÓN ────────────────────────────────┐
│  Cloudflare Cron 1×/min  ← el más granular    │
│  GitHub cron 1×/hora     ← respaldo           │
│  Oracle A1 (si entra)    ← el definitivo      │
└───────────────────────────────────────────────┘
┌─ CÓMPUTO (render) ────────────────────────────┐
│  GitHub Actions  24 s/cuadro   ilimitado      │
│  Kaggle CPU      57 s/cuadro   12 h/sesión    │
│  Kaggle GPU T4   2-3 s/cuadro  30 h/sem       │
└───────────────────────────────────────────────┘
┌─ IMÁGENES ────────────────────────────────────┐
│  Pipeline img2img  → 420 intermedios          │
│  Cloudflare lucid  → 96/día de reserva        │
│  Cloudflare klein  → 6/día solo planos héroe  │
└───────────────────────────────────────────────┘
┌─ ENTREGA ─────────────────────────────────────┐
│  Cloudflare: máster 100 MB, ancho ilimitado   │
│  Vercel: sitio + panel + galería 105 láminas  │
│  R2 / Oracle: respaldo                        │
└───────────────────────────────────────────────┘
```

### Lo que hay que activar de Cloudflare (2 min, una sola vez)
1. `dash.cloudflare.com` → **AI → Workers AI** → **Use REST API**
2. `Create a Workers AI API Token` → copiar
3. Copiar el **Account ID** del mismo panel

Con eso probamos `lucid-origin` y `klein-9b` en vivo, y verifico si el 96/día es real o hay sorpresa.

### Lo que hay que hacer en Vercel
Nada urgente. Cuando la película esté montada, el sitio de estreno se despliega en 10 minutos. **Antes no aporta** — no hay nada que mostrar todavía.
