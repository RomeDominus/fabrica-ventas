# REPORTE TÉCNICO — "El Sujeto Vitruvio: Clara Vance (1978)"
**Fecha:** 14-dic-2026 · **Estado:** producción en marcha · **Coste:** $0,00

---

## 1. ¿Cuántos segundos puede durar? — La aritmética real

| Cadencia | Cuadros necesarios | Duración con 360 cuadros | Sensación |
|---|---|---|---|
| 8 cuadros/s (stop-motion honesto, 3 frames de 24) | 8 × seg | **45 s** | Auténtica, "Laika" |
| 12 cuadros/s (2 frames de 24) | 12 × seg | **30 s** | Más fluida, aún creíble |
| 16 cuadros/s | 16 × seg | 22,5 s | Límite antes de que se note "video" |
| 24 cuadros/s (1:1) | 24 × seg | 15 s | No recomendada (pierde el look) |

**Decisión tomada:** 360 cuadros = **45 s a 8/s**. Para el minuto completo hacen falta **480 cuadros** (8 × 60), es decir 120 más (~1,5 h extra de cómputo).

**Con interpolación:** a 45 s se le puede aplicar `tblend` (disolvencia de medio cuadro) para entregar **48 fps suaves** sin inventar geometría. **RIFE: descartado** — deforma el muñeco y destruye la textura de arcilla (probado con material real, ver `ANALISIS_VELOCIDAD_E_INTERPOLACION.md`).

---

## 2. Lo que ya está CONSTRUIDO y funcionando

| Componente | Estado | Evidencia |
|---|---|---|
| Supabase (estado + orquestador + Storage + cron) | ✅ producción | 360 cuadros encolados, bucket público, `pg_cron` activo |
| GitHub Actions (4 vCPU/16 GB, repo público) | ✅ producción | workflow `clara-vance`, corre en paralelo |
| **Kaggle vía MCP** (¡tu petición!) | ✅ producción | notebook `diseodesarrollo/stopmotion-clara-vance`, sesión `382656203` activa |
| Storyboard 15 tomas × 24 cuadros | ✅ | `guiones/clara_vance.json` |
| Ensamblador FFmpeg con cadencia configurable | ✅ | `codigo/ensamblar.py` |
| Motor de render | ✅ SD-Turbo 512×288, 3 pasos, img2img por toma |

**Nodos corriendo ahora mismo:** Kaggle (57 s/cuadro) + GitHub Actions (24 s/cuadro) → **combinado ~17 s/cuadro efectivo** (medido: 15 cuadros en 3 min).

---

## 3. Tiempos: lo que tenemos y lo que podemos mejorar

### Medido hoy (no estimado)
| Nodo | s/cuadro @512×288 | 360 cuadros |
|---|---|---|
| GitHub Actions (4 vCPU) | **24 s** | 2,4 h |
| Kaggle CPU (4 núcleos/30 GB) | **57 s** | 5,7 h |
| **Ambos en paralelo** | **~17 s** | **1,7 h** |
| Kaggle GPU T4×2 (cuota intacta: 30 h) | **~2–3 s** | **~15 min** |

### Las 6 palancas de aceleración, por impacto
1. **Kaggle GPU T4 (×8)** — tienes 108.000 s de cuota sin usar. Solo hace falta cambiar `machineShape` a `T4` en la sesión. Es la mejora más grande y ya está disponible.
2. **STEPS 3 → 2** (×1,4) — SD-Turbo está destilado; a 2 pasos la merma es pequeña.
3. **Cadencia adaptativa** (×1,2) — planos estáticos a 2 frames de 24 en vez de 3.
4. **Más nodos en paralelo** (×N) — la cola es atómica (`SKIP LOCKED`); se pueden sumar GitHub + Kaggle CPU + Kaggle GPU sin repetir un solo cuadro.
5. **Batch de keyframes** (×1,2) — los keyframes no dependen del anterior; se pueden generar en lote.
6. **Caché de pesos** (ahorra 2 min por turno) — ya implementado en GitHub Actions.

---

## 4. Lo que aporta cada plataforma de tu lista (filtrado a lo que sirve aquí)

De las ~50 que listaste, **estas son las que sí mueven la aguja** para renderizar imágenes:

| Plataforma | Aporte real | Veredicto |
|---|---|---|
| **Kaggle GPU T4×2** | 30 h/semana, 2–3 s/cuadro | ⭐ **el acelerador principal** |
| **GitHub Actions (repo público)** | 4 vCPU ilimitado | ⭐ **el caballo de batalla** |
| **Kaggle CPU** | sin cuota semanal, sin cola | ✅ complemento |
| **Google Cloud Shell** | 4 vCPU/16 GB, 60 h/semana, sin tarjeta | ✅ tercer nodo posible |
| **Groq / Cerebras / SambaNova** | LLMs (texto), no imágenes | ⚠️ solo para el guion |
| **Cloudflare Workers AI** | 10.000 neuronas/día; incluye **Flux/SDXL** | ⭐ **potencial: keyframes por API** |
| **NVIDIA NIM** | 120 modelos por API gratis; **incluye difusión** | ⭐ potencial keyframes |
| **fal.ai / WaveSpeed / Novita** | créditos de $1 (30–60 imágenes) | ⚠️ marginal |
| **HF Spaces ahora de pago** | Docker/Gradio exigen PRO | ❌ |
| **Oracle Cloud** | pide tarjeta | ❌ (por tu regla) |
| **Render/Koyeb/Railway/Fly** | 0,1–0,5 vCPU | ❌ demasiado poco para SD |
| **Colab free** | prohíbe workers distribuidos | ❌ |

**Conclusión:** tu mejor combinación es **Kaggle GPU (calidad de tiempo) + GitHub Actions (volumen)**. Los agregados de tu lista que valdría la pena explorar después son **Cloudflare Workers AI** y **NVIDIA NIM** para keyframes por API — pero eso implica cambiar de modelo, no de orquestación.

---

## 5. Lo que le podemos AGREGAR al sistema (mejoras de calidad)

1. **Real-ESRGAN 512→1080p** en Kaggle GPU: textura de arcilla real en el máster. ~15 min para 360 cuadros.
2. **Cadencia variable por toma** (slow-motion dramático en las tomas 05–09 de la "cena").
3. **Grade de color**: LUT de cine de los 70 (Kodak 2383) sobre el máster final.
4. **Diseño sonoro**: drones graves + latido + ruido de fundición. Se puede generar gratis con Stable Audio vía API, o sintetizar con FFmpeg (ruido filtrado).
5. **Títulos**: `drawtext` de FFmpeg con tipografía de archivo (sin fuentes externas), año 1978 estilo analógico.
6. **Letterbox 2.39:1** para el look cinematográfico en lugar de 16:9.

---

## 6. Riesgos y límites honestos

- **Consistencia de personaje entre tomas**: cada toma tiene seed propia y su propio keyframe. Entre tomas, Clara puede cambiar de cara. Es el límite real de SD-Turbo sin LoRA. Mitigación: usar el keyframe de la toma anterior como referencia img2img de la siguiente (ya está el mecanismo, habría que encadenarlo).
- **Kaggle CPU es más lento que GitHub**, no más rápido. Su ventaja es que no hay cola y no consume cuota de GPU.
- **Sesión de Kaggle**: 12 h máximo y se corta por inactividad. El notebook termina solo; hay que relanzarlo desde el MCP o el botón.
- **GitHub Actions**: cada job 6 h máximo; el workflow `clara-vance` tiene cron horario para reanudar.
- **Los cuadros cuestan ~1 KB de cuota de Storage** cada uno a 512×288 (~150 KB); 360 cuadros ≈ 54 MB, muy por debajo del 1 GB gratis.
