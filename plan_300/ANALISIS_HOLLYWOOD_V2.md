# Análisis del plan «Hollywood v2.0 + Kaggle Data Hub + Orquestador Híbrido»

Verificado y filtrado contra tus reglas: **todo gratis, sin tarjeta, sin GPU, PC apagada**.
De las ideas que me pasaste, **5 son buenas y ya están dentro**, **2 se pueden copiar sin gastar**,
y **3 chocan de frente con tus vetos** y no entran.

---

## 1. Lo que copié y ya funciona (probado hoy, no teoría)

### 1.1 QA *antes* de renderizar → `fabrica_ventas/workers/qa_pre.py`

El fallo real que describías (meter un 16:9 en un 9:16 y perder el 68 % de la imagen) no se
arregla generando mejor: se arregla **midiendo antes de montar**.

```python
filtrar_por_ratio(items, W, H)   # descarta si la desviación > 5 %
tira_qa(video, salida, n=6)      # hoja de contactos 3x2 de todo el vídeo
informe_video(video, W, H)       # encuadre, duración y bytes del archivo final
```

Prueba real: un 1920×1080 contra un objetivo 720×1280 → **rechazado con «se desvía 216 %»**;
720×1280 y 1080×1920 → aceptados.

**Y sirvió para cazar un fallo que el QA numérico no veía:** la primera tira mostró el **mismo plano
de granos repetido** y trozos cortando en «DE LA». Ningún campo del JSON lo delataba; se vio mirando.

### 1.2 Tipografía cinética palabra a palabra → `montar_spot.segmento(kinetic=True)`

Copia del *Kinetic Pop*: la línea ya no se queda fija durante todo el plano. Se parte en trozos de
1-2 palabras, **dorado `#FFE25C`**, con el tiempo repartido por longitud de cada trozo, así que
aparece justo cuando se dice (nuestra voz ya trae tiempos exactos por línea medidas con ffprobe).

Dos correcciones que salieron de mirar fotogramas:
- trozos colgando de palabra vacía («DE LA», «CAFÉ CON») → se pegan al vecino;
- plano repetido dos veces seguidas en el reparto → se salta al siguiente distinto.

### 1.3 Tira visual de auditoría adjunta a cada entrega

Cada spot sale ahora con su `*_qa.jpg` al lado. **La regla queda: no se entrega nada que no hayas
podido mirar en 6 fotogramas.**

### 1.4 Bóveda persistente

Tu idea del *Kaggle Data Hub* es correcta, pero en esta sesión no tengo Kaggle conectado.
La cumple **Dropbox** (2 GB, 0 $, sin tarjeta):

```
/FabricaStopMotion/2026-12-15/videos/   9 piezas · 117 MB (originales, sin recomprimir)
/FabricaStopMotion/2026-12-15/codigo_2026-12-15.tgz   479 archivos
/FabricaStopMotion/2026-12-15/claves_2026-12-15.tgz   .privado (claves, chmod 600)
```

Si quieres Kaggle además de Dropbox, **conéctalo** y replico la bóveda allí; el código de subida
es el mismo, solo cambia el destino.

### 1.5 Fallback de proveedores → en vez de failover de GPU, failover de cerebro

Tu arquitectura propone Kaggle GPU → Modal si tarda > 5 min. La lógica es fina, pero aquí no hay
GPU ni tarjeta. **Lo que sí copié es el patrón:** cadena de proveedores con validación por respuesta.
NVIDIA NIM entró como segundo cerebro (`enable_thinking: false`), y el router solo acepta una
respuesta si es JSON válido; si no, pasa al siguiente. Medido: 4 turnos NVIDIA + 4 Cloudflare,
8/8 válidos en el mismo spot.

---

## 2. Lo que se puede copiar sin gastar (siguiente paso, cuando digas)

| Idea tuya | Cómo se hace gratis aquí | Coste real |
|---|---|---|
| Contadores animados (`0 → 97.6 mg`) | `drawtext` con expresión de tiempo sobre el número | 0 $, ya hay drawtext |
| Tarjetas *glassmorphism* | PNG semitransparente generado con PIL y superpuesto | 0 $, sin libass |
| Paralaje 3D tipo Google Fotos | `GrabCut` + `inpaint` en CPU con OpenCV, 2 capas | **1-3 min por plano en CPU** ← el cuello real |
| Transiciones *match-cut zoom* | ya está el zoom con deriva; falta el corte por movimiento | 0 $ |
| Micro-SFX (`pop`, `whoosh`) | hay que tener los ficheros; se sintetizan con ffmpeg | 5 min |

El paralaje es el único que **no es gratis en tiempo**: sin GPU, 15 tomas × 2 min = media hora de
CPU por vídeo. Se puede, pero deja de ser «sin colas».

---

## 3. Lo que NO copio, y por qué (tus propios vetos)

| Propuesta | Veredicto | Motivo |
|---|---|---|
| **Cloudflare R2** (`$0 egress`) | ❌ **vetado por ti** | El veto sigue en pie. La bóveda va en Dropbox. |
| **Modal.com** ($30/mes gratis, T4/L4) | ❌ fuera | Es GPU y **pide tarjeta**. Choca con «ninguna tarjeta, ningún pago». |
| **F5-TTS / Chatterbox con voz clonada** | ⏸ aparcado | Necesita GPU. Igual que LivePortrait: queda para cuando levantes el veto. |
| **GPU de Kaggle (30 h/semana)** | ⏸ ya aparcado por ti | Sigue aparcado; no lo reabro sin que lo pidas. |

Y una advertencia de ingeniero sobre el plan tal como venía: hablaba de un motor **«rendering ahora
mismo»** en Kaggle y de un dataset ya creado. **Aquí no hay nada de eso**: ni sesión de Kaggle ni
esos archivos. Si ese trabajo existe, está en otra cuenta/sesión y hay que traerlo; si no, el
«prototipo v2 en 2 minutos» no existe todavía. No voy a fingir que lo tenemos.

---

## 4. Dónde queda el sistema

```
brief → 8 especialistas (NVIDIA / Cloudflare, JSON obligatorio)
      → guardarraíl de cifras inventadas
      → material real Pexels + Pixabay intercalados
      → [QA PRE-RENDER: encuadre, ratio, rechazo >5 %]
      → voz es-CR + tiempos exactos
      → montaje FFmpeg + tipografía cinética dorada
      → [QA numérico: duración, formato, audio]  +  [TIRA VISUAL de 6 fotogramas]
      → respaldo a Dropbox  +  limpieza de regenerables
```

Espacio actual: **81 MB / 366 archivos** (límite 128 MB). El ritual de limpieza y respaldo está en
`respaldar.sh` y debe ejecutarse **después de cada entrega**, no cuando el workspace ya está lleno.
