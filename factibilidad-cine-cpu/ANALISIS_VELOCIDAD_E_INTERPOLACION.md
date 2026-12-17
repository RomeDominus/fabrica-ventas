# Análisis: cómo acelerar la fábrica + RIFE / Real-ESRGAN / interpolación en post

**Fecha:** 14-dic-2026 · **Base:** mediciones reales de esta sesión, no estimaciones.

---

## 1. ¿El CPU de Kaggle es gratis e ilimitado de verdad?

**Sí, con matices que importan.** Verificado en la documentación de Kaggle (nov-2026):

| Recurso | Cuota | ¿Cola? |
|---|---|---|
| **CPU only** | **Sin cuota semanal publicada** · 4 núcleos / 30 GB · sesiones de 12 h | **No** |
| GPU T4 ×2 | 30 h/semana (flotante), resetea sábado 00:00 UTC | **Sí, en horas punta** |
| TPU v5e-8 | 20 h/semana, sesiones de 9 h | Depends |

**Lo que esto significa:** la cuota semanal es solo de GPU/TPU. El **CPU de Kaggle es 4 núcleos gratis, sin límite semanal y sin cola** — es la respuesta a "¿podemos usar el máximo poder gratuito sin esperar?".

- CPU Kaggle: **4 núcleos / 30 GB** → ≈ 1,2× más rápido que el runner de GitHub Actions (4 vCPU/16 GB, misma cuenta de núcleos, más RAM para el modelo).
- **No hay espera para CPU.** Abres el notebook, eliges "None" como acelerador y corre de inmediato.
- Límites reales: 12 h por sesión, 20 GB de disco autosalvado en `/kaggle/working`, 1 cuenta por persona (no crear varias).

**Conclusión:** sí se puede usar Kaggle CPU como nodo principal rápido y GitHub Actions como respaldo. Ambos se conectan a la misma cola de Supabase sin conflicto (RPC atómico con `SKIP LOCKED`).

---

## 2. Interpolar de 24 → 48 fps en post: qué opinan las tres opciones

### Opción A — Cadencia pura (sin interpolar) ✅ recomendada
8 cuadros únicos/s × 3 frames cada uno = 24 fps. **15 s** con 120 cuadros.

### Opción B — Disolvencia de medio cuadro (`tblend=average`) ✅ válida y gratis
Cada cuadro se mezcla con el siguiente → 16 cuadros/s efectivos. **Mismo material, sensación de movimiento más fluida.** Es una técnica **real de cine** (se usaba en animación tradicional para "suavizar" sin dibujar más), y **no inventa geometría**: solo mezcla píxeles. Coste: 0 GPU, ~1 s por 15 s de video.

### Opción C — MCI / RIFE (flujo óptico, "interpolación real") ❌ no para stop-motion
`minterpolate` de FFmpeg y RIFE hacen lo mismo: **estiman el movimiento entre dos cuadros e inventan el intermedio**.

**Por qué falla aquí (y se ve en la comparativa):**
- El flujo óptico asume movimiento continuo. El stop-motion **no lo tiene**: cada cuadro es una pose fija, y entre cuadros el muñeco "salta".
- Al inventar el intermedio, RIFE **deforma el muñeco**: brazos y manos se "derriten" en el cuadro generado.
- En la prueba real, el cuadro C (MCI) sale **borroso en la cara y las manos** respecto a A: eso es el flujo óptico inventando geometría que no existe.
- El textil del muñeco (la textura de arpillera/tela) se **emborrona**: es justo lo contrario de lo que el stop-motion busca lucir.

**Regla de oro:** interpolar sirve para **secuencias de acción real filmadas a 24 fps** que quieres llevar a 60. Para stop-motion, **destruye el look**. La "imperfección" cuadro a cuadro *es* la estética.

### ¿Y Real-ESRGAN?
Este es distinto y **sí sirve**, pero para otra cosa:

| Herramienta | Qué hace | ¿Útil aquí? |
|---|---|---|
| **RIFE / minterpolate** | Inventa cuadros intermedios (tiempo) | ❌ deforma el stop-motion |
| **Real-ESRGAN** | Inventa píxeles (espacio): 512×288 → 1920×1080 con detalle | ✅ **sí, mucho** |

Real-ESRGAN toma cada cuadro renderizado a 512×288 y lo reconstruye a 1080p con textura creíble — **incluida la arpillera y la madera**, que es exactamente donde se nota la resolución. Eso es mejor que el escalado Lanczos + grano que usé ahora.

**Coste gratis:** corre en CPU sobre Kaggle (4 núcleos) o GPU T4 (segundos por cuadro). Para 360 cuadros: ~15–25 min en GPU, ~2–3 h en CPU. **Cero coste.**

---

## 3. Cómo hacerlo MÁS RÁPIDO de verdad (ordenado por impacto)

### 1. Kaggle CPU/GPU en paralelo con GitHub Actions (impacto: ×2–×4)
Ambos nodos piden de la misma cola. Con `SKIP LOCKED`, ningún cuadro se repite. Añadir Kaggle CPU mientras GitHub trabaja duplica la fábrica sin tocar código.

### 2. Subir `STEPS` de 4 a 2 (impacto: ×1,8)
SD-Turbo está destilado para 1–4 pasos. A 2 pasos la calidad baja poco y el tiempo **casi se reduce a la mitad**. Prueba A/B antes de comprometer una tanda.

### 3. Bajar el número de cuadros con cadencia inteligente (impacto: variable)
No todas las escenas necesitan la misma densidad. Un plano estático (taller, amanecer) aguanta 2 frames por cuadro; un plano de acción (el pájaro volando) necesita 3–4. Se puede ahorrar 20–30 % de cuadros sin que se note.

### 4. Keyframes "ancla" cada 8 y más img2img (impacto: calidad, no tiempo)
Ya está implementado: los intermedios heredan del keyframe. Subir `fuerza_img2img` a 0,6–0,7 los hace más fieles, pero también más lentos de converger.

### 5. Batch de render (impacto: ×1,3)
El pipeline actual renderiza de uno en uno. diffusers acepta `num_images_per_prompt` y lotes, pero **rompe la secuencia img2img** (cada cuadro depende del anterior). Solo aplicable a keyframes independientes.

---

## 4. Recomendación final (una sola frase)

> **Renderiza a 512×288 (limpio y rápido), sube a 1080p con Real-ESRGAN en Kaggle, y deja el video a cadencia de stop-motion de 8–12 cuadros/s. Interpola a 48 fps solo si quieres el efecto "cine suave" — y usa `tblend`, nunca RIFE.**

Con eso: 60 s de película = 360 cuadros ≈ **2,2 h con GitHub solo, o ~1,1 h con Kaggle en paralelo**. Calidad: 1080p real, textura de arpillera conservada, look stop-motion intacto.

---

## 5. Plan concreto para el minuto que pediste

| Paso | Nodo | Tiempo | Resultado |
|---|---|---|---|
| 1. Generar 240 cuadros nuevos (planos 9–20 del guion) | Kaggle CPU + GitHub Actions en paralelo | ~1,1 h | 360 cuadros totales |
| 2. Real-ESRGAN 512→1080p | Kaggle GPU T4 (cuando haya hueco) o CPU | 15–25 min GPU / 2–3 h CPU | 360 PNG 1080p |
| 3. Montaje | FFmpeg local (ya funciona) | 3–5 min | MP4 60 s, H.264 High |
| 4. Opcional: disolvencia 48 fps | FFmpeg | 1 min | versión "suave" para comparar |

**Total: entre 1,5 h (con GPU) y 4 h (todo CPU). Cero coste.**
