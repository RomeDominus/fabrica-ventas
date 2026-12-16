# TANDA 1 — «Última ronda en el purgatorio» v8

**59,0 s · 1280×720 (16:9) + 1080×1920 (9:16) · 24 fps · audio −15,2 LUFS**
Archivos: `salidas/TANDA1_v8.mp4` (16,9) · `salidas/TANDA1_v8_9x16.mp4` (vertical) · `salidas/QA_CINE.json`

## Lo que se rodó

8 planos (1 de apertura nuevo), 8 réplicas, dos personajes y un barman. El plano 1 es la
placa nueva `plates3/puerta.jpg`: Tomás en la puerta del diner, sin diálogo — 5 s de pura
actuación de cuerpo (respiración, parpadeo, mirada) como *hook*.

| # | placa | s | movimiento | boca |
|---|-------|---|------------|------|
| 1 | puerta (nueva) | 5 | in | — |
| 2 | s1_dialogo | 8 | der | — |
| 3 | mara_medio | 12 | in | sí (wav2lip) |
| 4 | s7_barman | 12 | in | sí (wav2lip) |
| 5 | taza | 6 | in | — |
| 6 | mano_gris | 6 | fijo | — |
| 7 | mara_final | 10 | in | sí (wav2lip) |
| 8 | mano_gris (crédito) | 6 | fijo | — |

## Medido (qa/qa_cine.py, zonas derivadas del rodaje)

| Métrica | Antes (v6/v7) | Ahora (v8) | Norma |
|---|---|---|---|
| Temblor de cámara | 1,469 px | **0,011 px** (p95 0,033) | < 0,3 px |
| Nitidez de la cara (placa 618) | 341 | **660** | ≥ placa |
| Luma de la cara (placa 49,8) | 35,6 | **52,7** | ≈ placa |
| Textura boca / placa — Mara medio | 1,24 | **1,34** | ≥ 1,0 |
| Textura boca / placa — Barman | 0,88 | **0,91** | ≥ 1,0 |
| Textura boca / placa — Mara final | 0,92 | **0,94** | ≥ 1,0 |
| Nervios de la boca (en silencio) | 2,40 | **0,85** (0,72 / 1,01 / 0,85) | < 1,3 |
| Parpadeo | 18/min (metrónomo 3,4 s) | **18/min** con dobles y sacadas 1,1 s | 15-20/min |
| Foco inestable (mediana por plano) | 81,8 % | **21,8 %** (peor plano 47,5 %) | bajo |

## Qué se arregló (todo en `qa/REGISTRO_MEJORAS.json`)

1. **Cara borrosa en la placa nueva.** El plano de foco era fijo (D>0,7): en `puerta.jpg`
   el sujeto está a media distancia y el fondo del diner salía nítido y la cara no. Ahora
   el plano de foco se mide con la mediana de D dentro de la caja calibrada y hay elipse
   de protección en la cara. **341 → 660** de nitidez.
2. **Grado que apagaba el rostro.** `contrast 1,12` + viñeta `PI/4,6` dejaban la cara a
   luma 35,6 con una placa de 49,8. Ahora gamma 1,10 y viñeta `PI/5,6`: **cara 52,7**.
3. **Calibración automática de placas** (`cortometraje/calibrar.py`, FaceLandmarker con
   búsqueda multi-escala). `puerta.jpg` no se detectaba con una sola ventana; ahora sí, y
   las cajas se acotan a proporciones anatómicas. Se acabó calibrar a ojo.
4. **Movimiento del modelo + textura de la placa** (`wav2lip_onnx.py`): se conserva el
   movimiento de la boca que genera el modelo (suavizado 0,25/0,5/0,25) y se devuelve la
   textura estática de la placa (detalle ×2,2 + grano). Textura 0,88→0,91 y 0,92→0,94;
   nervios 1,02 / 0,85.
5. **Tres fugas de memoria** que mataban el rodaje (exit 137): el lipsync devolvía
   fotogramas completos (790 MB por plano), guardaba todo en float32 y el QA guardaba
   recortes como vistas del cuadro entero (833 MB). Ahora: sólo el parche, ventana de 3
   fotogramas, y montaje en proceso aparte (`cortometraje/montar.py`).
6. **QA honesto**: el temblor ya no cuenta los cortes, el foco se mide por plano y los
   «nervios» de la boca se miden **cuando el personaje calla** (antes se medía la
   articulación y salía 2,4×). El 9x16 se reencuadra **antes** de quemar subtítulos: el
   primer intento partía el texto («¿Viste…» → «iste…»).

## Lo que sigue abierto

- Barman y Mara final quedan en **0,91 y 0,94** de textura: falta ~6-9 % para la norma 1,0.
- `foco_peor` 47,5 % en un plano (los de mano/taza, sin cara calibrada): el desenfoque por
  profundidad respira más de la cuenta cuando no hay sujeto que fijar.
- El taller sacó **LivePortrait en ONNX-CPU** (`hpc203/liveportrait-onnxrun`) como próximo
  salto real de expresión facial; no se ha probado todavía.
