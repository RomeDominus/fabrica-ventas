# Cómo se usa la GPU de Kaggle (30 GB de RAM y GPU gratis)

Regla nueva de la casa: **todo lo pesado va a la GPU**. Aquí se decide qué es pesado:

| Tarea | Dónde | Por qué |
|---|---|---|
| Wav2Lip 256 (boca) | **CPU, ya funciona** | 0,28 s/fotograma · 1,5 min por corto |
| Paralaje 2.5D, GrabCut, montaje, grano | **CPU** | es OpenCV y ffmpeg, no necesita GPU |
| **SadTalker** (audio → cabeza que habla, con movimiento) | **GPU / Kaggle** | red grande, en CPU serían horas |
| **LivePortrait** (cabeceo, mirada, cejas) | **GPU / Kaggle** | pesos `.pth`, torch |
| **LatentSync / MuseTalk** (lip-sync de difusión) | **GPU / Kaggle** | sin GPU no hay |
| **Real-ESRGAN x4plus** a placa completa | **GPU / Kaggle** | en CPU son ~9 s *por cara*; una placa son minutos |

## Lo que ya está hecho en este repo

- `kaggle/fabrica_gpu.py` — kernel listo, **autosuficiente**: lleva dentro las 3 placas y
  los 3 audios en base64 (1,2 MB). No hace falta subir datasets.
- `kaggle/construir_kernel.py` — lo regenera si cambian placas o diálogos.
- `kaggle/lanzar.sh` — empuja el kernel, espera, y se baja `resultado.zip`.
- `kaggle/kernel-metadata.json` — GPU activada, internet activado, privado.

## Camino A · automático (recomendado)

Necesito **una sola cosa tuya**: el token de la API de Kaggle.

1. Entrá a Kaggle → tu foto → **Settings** → sección **API** → **Create New Token**.
2. Se baja `kaggle.json`. Dejalo en el workspace como **`.privado/kaggle.json`**
   (esa carpeta ya está fuera de Git y de los respaldos públicos).
3. Yo corro `bash kaggle/lanzar.sh` y a los pocos minutos tengo `resultado.zip`
   con las 3 caras hablando en 512×512, y las pego en el corto como ya hago con Wav2Lip.

Con eso también puedo encolar el kernel desde el autopiloto: **GPU bajo demanda**, sin
que toques nada.

## Camino B · manual (si preferís no dar token)

1. Creá un notebook nuevo en Kaggle (**File → New Notebook**).
2. Activá **Accelerator: GPU T4 x2** y **Internet: On** (internet pide teléfono verificado).
3. Pegá el contenido de `kaggle/fabrica_gpu.py` en una celda y dale **Run All**.
4. Al terminar, bajá `resultado.zip` desde el panel de salida y subilo al workspace.

## Qué devuelve y cómo se integra

`resultado.zip` trae `salida/<nombre>/*.mp4` — la cara alineada, 512×512, con la boca
movida por el audio real y un ligero movimiento de cabeza. En la fábrica se usa igual que
el parche de Wav2Lip: se pega **solo boca y barbilla** sobre la placa, con fundido, y se
devuelve el detalle de alta frecuencia para no perder el grano. El resto del plano
(paralaje, grano, subtítulos, montaje) se queda como está.

## Coste y límites

- GPU T4 · 30 h/semana gratis. Este kernel: ~4-8 min.
- Internet obligatorio (clona SadTalker y baja pesos ≈ 2 GB).
- Si SadTalker falla, el kernel reintenta sin `--enhancer` y deja el log en `resumen.json`.
  Nunca deja el trabajo sin empaquetar.
