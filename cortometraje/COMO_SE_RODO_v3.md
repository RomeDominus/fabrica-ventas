# CÓMO SE RODÓ LA v3 — el día que el lip-sync dejó de ser «imposible»

## 1. El error que había que corregir

En la v2 escribí, con todas las letras, que **LivePortrait / Wav2Lip / SadTalker eran imposibles
en este entorno**. Era falso. Lo que no hay es `torch` ni GPU; el modelo ya existía convertido a
**ONNX** y `onnxruntime` corre en CPU. La lección de método:

> «No hay PyTorch» **no** significa «no se puede». Significa «buscá el mismo modelo en ONNX».

Se buscó, se encontró y se midió. Tiempo desde la duda hasta el primer fotograma con labios
neuronales: una tarde. Coste: 0 $.

## 2. La pieza que entró

**`instant-high/wav2lip-onnx-256`** — Wav2Lip convertido a ONNX, 256×256, 204 MB.

| Dato | Valor medido aquí |
|---|---|
| Plataforma | 2 núcleos, sin GPU |
| Velocidad | **0,28 s por fotograma** (3,5 fps) |
| Plano de 2,4 s de diálogo | ~57 fotogramas → 16 s |
| Tres planos con diálogo | ~1,5 min de cálculo |

El repo original usa `librosa` para el mel y `insightface` para detectar caras. Aquí:

- **mel reescrito en numpy/scipy** (`cortometraje/wav2lip_onnx.py`) con los `hparams` exactos
  (sr 16000 · n_fft 800 · hop 200 · win 800 · 80 bandas · fmin 55 · fmax 7600 · preemphasis 0,97 ·
  ref −20 dB · rango −100…0 · clip ±4). **Verificado contra librosa: correlación 0,9975.**
  Con un mel «parecido» la boca se mueve al azar; por eso se valida.
- **detector de caras**: se usa la caja de cara **medida a mano** por placa (`PLACAS[cara]`), que
  además es más fiable que Haar en placas con maquillaje y grano.
- **se pega solo boca y barbilla** (elipse al 70 % de la altura de la cara, con fundido). Pegar la
  cara entera que devuelve el modelo se come el grano y deja la cara de plástico.
- **transferencia de alta frecuencia**: se devuelve el detalle original encima del resultado del
  modelo, así la textura de película sobrevive dentro de la boca.

## 3. Cómo se integra en el montaje

```
placa → GrabCut (sujeto/fondo) → Wav2Lip por réplica propia → plano con boca animada
      → paralaje 2.5D → parpadeo con piel real → subtítulos + grado → montaje
```

`rodar2.py` genera primero los wav de cada réplica, calcula la envolvente (para el parpadeo y el
respaldo procedural) y **solo si hay ONNX disponible** llama a Wav2Lip. Si el modelo falta, el
plano sale con el método procedural de la v2: **nunca se rompe el rodaje por una dependencia**.

## 4. El cerebro (`cerebro/cerebro.py`)

Un proceso que investiga solo, no un buscador suelto:

1. **Busca** en GitHub (con token, si no hay se queda sin cuota) y en Hugging Face sobre 11 temas:
   lip-sync, talking head, LivePortrait, MuseTalk, SadTalker, reenactment, profundidad, superresolución,
   clonación de voz, interpolación.
2. **Puntúa** con los criterios de esta casa: ¿ONNX? (+6), ¿dice CPU? (+2), ¿estrellas/descargas?,
   ¿está vivo?, ¿licencia permisiva (+1) o GPL (−0,5) porque hay que venderlo?, ¿usa CUDA sin CPU? (−1).
3. **Escribe** `cerebro/informe_<fecha>.md` con ranking y siguiente paso concreto.
4. **Aprende**: `cerebro/registro.jsonl` guarda todo lo visto (no se repite) y `cerebro/MEMORIA.md`
   acumula lecciones y descartes entre iteraciones.

Resultado de la primera pasada real: **133 candidatos**, con `KlingTeam/LivePortrait`,
`lipku/LiveTalking`, `bytedance/LatentSync`, `Rudrabha/Wav2Lip`, `gfodor/lip-sync` y
`onnxmodelzoo/super-resolution` en el top.

## 5. Qué queda pendiente (y con qué coste)

| Pieza | Estado | Qué falta |
|---|---|---|
| LivePortrait (cabeceo, mirada, cejas) | 🟡 | pesos en `.pth` → torch CPU (~900 MB, va fuera del workspace) y un **vídeo conductor** propio; no es audio→cara |
| LatentSync / MuseTalk | 🔴 | difusión: pide GPU. No se promete |
| Superresolución ONNX de las placas | 🟡 | subiría 720p→1440p antes de animar: más detalle en la boca |
| Clonación de voz | 🔴 | pide GPU; la voz es-CR de `edge-tts` cumple |

## 6. Reproducir

```bash
cd /home/user/cortometraje
bash traer_modelos.sh          # baja el ONNX a /tmp (204 MB, no vive en el repo)
python3 rodar2.py              # ~10 min en CPU → salidas/ULTIMA_RONDA_v3_16x9.mp4
rm -rf build2                  # ~1,9 GB de PNG: borrar siempre
python3 ../cerebro/cerebro.py  # informe nuevo del cerebro
```
