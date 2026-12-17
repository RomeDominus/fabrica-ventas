# A-14 · «El Evangelio de la Carne Vacía» — ENTREGA FINAL

**Obra terminada: 14 de diciembre de 2026, 11:56 UTC · 100 % en la nube.**

## Archivos entregables

| Archivo | Ruta | Detalle |
|---|---|---|
| **PELÍCULA (entregable)** | `salidas/A14_EL_EVANGELIO_DE_LA_CARNE_VACIA_720p.mp4` | **13:05,13** · 1280×720 · 24 fps · H.264 High · AAC 160 k estéreo 48 kHz · subtítulos mov_text (spa) incrustados · 80,4 MB · `+faststart` (moov al byte 36) · decodificación íntegra sin errores |
| Máster | `build/MASTER_A14_FINAL.mp4` (excluido del snapshot) | 13:05,21 · 1920×1080 · 24 fps · 5,02 Mb/s · AAC 256 k · 519 MB |
| Subtítulos | `a14/subtitulos.srt` | 67 entradas, tiempos exactos del montaje |
| Guion | `a14/guion_narracion.md` | texto completo: El Archivista + susurros de Elena, 5 actos, citas y cartelas |
| EDL | `a14/edl.py` | 67 segmentos de voz · 70 beats · 105 láminas · 8 cartelas |
| En Drive | `A14_EL_EVANGELIO_DE_LA_CARNE_VACIA_PELICULA_720p.mp4` (público con enlace) | https://drive.google.com/file/d/1H9IIFJ8XbpJVRpEdLt0KofdSNVWnIa4d/view · SRT: `1oUnnPr6_l4Vrc03GO8NR8W9FLRyRmlPZ` |

## Cómo se hizo (todo gratis, sin PC, sin colas)

1. **Texto** — guion original en español: 3 epígrafes, 5 actos (I. La mesa · II. La liturgia del círculo · III. Las manos · IV. El rostro · V. La carne viva → la podredumbre → el cerebro · Cierre), 67 segmentos de narración, cartelas de acto.
2. **Imagen** — 105 láminas 16:9 (2560×1440) montadas sobre movimiento lento tipo stop-motion: zoompan + grade (`eq contrast 1.07 / sat 0.90 / brightness −0.012`) + grano (`noise alls=5`) + viñeta (`PI/4.6`); paneles verticales y scope con tratamiento de marco. 70 beats renderizados con FFmpeg (CRF 20, 1920×1080, 24 fps; keyint 48). Beats multi-imagen compuestos con xfade en árbol binario.
3. **Voz** — TTS neuronal en español: **El Archivista** (`es-ES-AlvaroNeural`, −10 % ritmo, −4 Hz) y **Elena** (`es-AR-ElenaNeural`, −18 %, −3 Hz). Susurros de Elena (`a2_12` «Estoy viva. Estoy limpia. Estoy aquí.» y `a5_5` «Tú creías ser el observador seguro…») procesados con **reverb** (highpass 170 Hz + aecho 0.8/0.92 a 70·145·230 ms). Duración de voz: 656,1 s en 67 clips.
4. **Música** — partitura original sintetizada (score.wav, 785 s, 48 kHz estéreo): pads, latido desde el Acto I hasta V4, lluvia desde V8, whooshes en las cartelas, campanas de acto, saturación tanh. La música **baja sola** cuando entra la voz (sidechaincompress thr 0.04 · ratio 7 · attack 50 · release 400).
5. **Mezcla** — voz 1.7× + música con ducking → alimiter → `loudnorm I=−16 LUFS, TP=−1.5 dB, LRA=11`. Medido: **media −15,8 dB · pico −1,5 dB**.
6. **Montaje** — timeline determinista (785,2 s); validación de los 70 clips contra el timeline: suma 785,2 s = 785,1 s, **0 desviaciones**; concat `-c copy`; mux AAC, `+faststart`.

## Hitos de la obra

| Tiempo | Hecho |
|---|---|
| 0:05 | Epígrafe (E.A. Poe) |
| 0:20 | Título: EL EVANGELIO DE LA CARNE VACÍA |
| 0:50 | **ACTO I** — La mesa del expediente |
| 4:07 | **ACTO II** — La liturgia del círculo (giro ritual, halo, «Estoy viva», 5:06) |
| 6:25 | **ACTO III** — Las manos |
| 8:19 | **ACTO IV** — El rostro |
| 10:03 | **ACTO V** — La carne viva (latido, susurro de Elena en 11:01, lluvia) |
| 12:53 | **FIN** — «Nadie las vio. Nadie las llora. El expediente queda cerrado.» |

## Verificación de reproducción

- Contenedor: MP4, moov antes de mdat (`moov` offset 36) → arranca al instante en streaming.
- Pistas: `[0]` H.264 1280×720 High yuvj420p 24 fps · `[1]` AAC LC 48 kHz estéreo · `[2]` mov_text spa.
- `ffmpeg -v error -i … -f null -` → **exit 0, sin mensajes** (decodifica los 18 843 fotogramas y todo el audio).
- Vista previa en el visor: 14 fotogramas extraídos a lo largo de la película, revisados.
