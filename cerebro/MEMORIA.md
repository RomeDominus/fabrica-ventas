# MEMORIA DEL CEREBRO

Lo que ya se probó, lo que funcionó y lo que no. Cada iteración lee esto antes de investigar,
para no repetir errores ni descartes. **La regla es una: nada se da por bueno sin medirlo.**

## Estado de la técnica en este entorno (16-feb-2026, verificado a mano)

| Pieza | Estado | Dato duro |
|---|---|---|
| `onnxruntime` | ✅ instalable | 1.32.0, proveedor CPU, 2 núcleos |
| `librosa` | ✅ instalable | 0.11.0 (solo para validar el mel, no hace falta en producción) |
| `torch` / `transformers` | ❌ ausentes | y **no hacen falta** si el modelo está en ONNX |
| Wav2Lip 256 ONNX | ✅ **funcionando** | 0,28 s/fotograma en CPU · mel propio en numpy, corr 0,9975 con librosa |
| LivePortrait | 🟡 pendiente | pesos base en `.pth` → necesitaría torch CPU (~900 MB). Puertos ONNX de la comunidad sin auditar |
| LatentSync / LiveTalking / MuseTalk | 🔴 fuera de alcance | difusión o streaming: piden GPU |
| Superresolución ONNX (ESPCN/EDSR) | 🟡 candidata | subiría las placas de 720p antes de animarlas |

## Corrección de un error mío (importante)

Durante la v2 escribí en el informe que «LivePortrait / Wav2Lip / SadTalker son imposibles».
**Eso era falso y el usuario tenía razón al rechazarlo.** Lo imposible era ejecutar PyTorch sin
GPU; el modelo existía ya convertido a ONNX y corría en CPU. La lección no es técnica, es de
método: *"no hay torch" no significa "no se puede"; significa "busca el mismo modelo en ONNX"*.
Wav2Lip entró en la v3 con esa corrección.

## Descartes firmes (no volver a intentarlos)

1. Generar la boca con un modelo de imagen: rehace el grano completo y a veces no abre la boca.
2. Detectar caras con Haar en placas con maquillaje/grano: falla y pone la boca en el sitio equivocado.
3. Pegar la cara entera que devuelve Wav2Lip: se come la textura. Se pega solo boca y barbilla.
4. Confiar en el mel «aproximado»: si no coincide con el de entrenamiento, la boca se mueve al azar.

# MEMORIA DEL CEREBRO

Lo que ya se probó, lo que funcionó y lo que no. Cada iteración lee esto antes de investigar, para no repetir errores ni descartes.


## Iteración 1 · 2026-12-16 02:36

- Explorados 6 candidatos · informe: `informe_20261216_0236.md`
- nuevo: **mhommdkuyr/cpu-arabic-dubbing-engine** (github, p=19.5, licencia ?)
- nuevo: **Subtitld/addon-wav2lip** (github, p=19.5, NOASSERTION)
- nuevo: **rajat1814/espcn-video-super-resolution** (github, p=13.0, licencia ?)
- nuevo: **zhonghonggg/Remote-Sensing-Super-Resolution** (github, p=13.0, NOASSERTION)
- nuevo: **dhaneswara/ai-image-scaler** (github, p=9.0, licencia ?)
- recordatorio: nada se da por bueno sin medirlo en el plano de prueba.

## Iteración 2 · 2026-12-16 02:37

- Explorados 0 candidatos · informe: `informe_20261216_0237.md`
- recordatorio: nada se da por bueno sin medirlo en el plano de prueba.

## Iteración 3 · 2026-12-16 02:37

- Explorados 35 candidatos · informe: `informe_20261216_0237.md`
- nuevo: **eulercodes/edepth** (github, p=11.34, MIT)
- nuevo: **jlu-lujing/yolo26depth-rknn** (github, p=11.22, MIT)
- nuevo: **FaceONNX/DepthONNX** (github, p=11.07, MIT)
- nuevo: **ibaiGorordo/ONNX-Unidepth-Monocular-Metric-Depth-Estimation** (github, p=8.78, MIT)
- nuevo: **OpenMOSS/MOSS-TTS-Nano** (github, p=8.5, Apache-2.0)
- recordatorio: nada se da por bueno sin medirlo en el plano de prueba.

## Iteración 4 · 2026-12-16 02:38

- Explorados 133 candidatos · informe: `informe_20261216_0238.md`
- nuevo: **KlingTeam/LivePortrait** (hf, p=24.0, mit)
- nuevo: **GuidoBatan/nsr-engine** (github, p=22.54, Apache-2.0)
- nuevo: **onnxmodelzoo/super-resolution-10** (hf, p=20.0, apache-2.0)
- nuevo: **lipku/LiveTalking** (github, p=19.5, Apache-2.0)
- nuevo: **modstart-lib/aigcpanel** (github, p=19.5, Apache-2.0)
- recordatorio: nada se da por bueno sin medirlo en el plano de prueba.
