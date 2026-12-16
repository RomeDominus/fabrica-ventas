# QA VISUAL

`qa_visual.py` mira el vídeo y dice qué se ve falso. Tres capas:

1. **Métricas deterministas** por zona y por fotograma: nitidez (varianza del laplaciano),
   grano (desviación del detalle fino), jitter de la boca, luminancia (flicker), fotogramas
   congelados y negros aplastados.
2. **Modelo de visión** (NVIDIA Nemotron VL) que ve fotogramas clave y contesta en JSON
   sobre boca, piel, ojos y luz.
3. **Reparación** que solo se aplica donde la métrica lo pide.

## Lo aprendido midiendo (importante)

- El **score del modelo de visión no es fiable**: dio 0/10 a un plano sin cara y 5/10 al mismo
  tipo de plano con otro encuadre. Sirve como segunda opinión cualitativa, **no** como nota.
- Reparar en post (mezcla temporal, grano sintético, unsharp sobre el vídeo ya codificado)
  **baja la nitidez**. Por eso el arreglo de verdad se hace **en el render**, no aquí.
- Los negros aplastados de este corto son estética, no defecto: el pelo negro hacía saltar
  la métrica al 58 %. Se cambió a mediana de la zona (si es < 8, sí es un problema real).

## Efecto medido del QA sobre el corto (v3 → v5)

| zona | nitidez v3 | nitidez v5 |
|---|---|---|
| mara_medio | 100,3 | **107,4** |
| barman | 697,6 | **720,6** |
| mara_final | 97,2 | **99,4** |

Consecuencia directa del informe: fundido del parche de 41 → 75 px, inyección de detalle
1,0 → 1,10 y unsharp 1,10 dentro del parche.

---

# QA de boca y fonemas (16-dic-2026) — el que faltaba

El QA anterior decía "boca rígida" sin poder probarlo. Ahora hay **medición**:

## Cómo se mide

`qa/qa_perfecto.py` usa `FaceLandmarker` de MediaPipe (malla de 478 puntos) sobre cada
fotograma de las réplicas y saca:

- **MAR** = distancia labio superior–inferior / ancho de boca. Placa quieta ≈ 0,03;
  vocal abierta ≈ 0,25–0,60. Es la medida que dice si la boca **abre**.
- **jawOpen / mouthFunnel / mouthPucker** (blendshapes) para separar tipos de visema.
- Clasificación por fotograma: `silencio`, `bilabial/cerrada`, `estrecha i/u`,
  `media e/o`, `abierta a` → eso es "qué vocal o consonante dice la boca".
- Del audio: envolvente RMS, centroide espectral, ataques y **núcleos silábicos**.
- **Sílabas con boca a tiempo**: por cada núcleo silábico se busca un pico de apertura
  dentro de ±100 ms. Da un porcentaje, no una impresión.
- **Desfase** por correlación cruzada ±10 fotogramas (resolución 41,7 ms a 24 fps).

## Lo que encontró (y por qué el vídeo "se veía mal")

| defecto medido | valor | causa raíz | arreglo |
|---|---|---|---|
| modelo de labios casi mudo | MAR med **0,012** (¡menos que la placa quieta, 0,029!) | el ONNX de 256 (`instant-high/wav2lip-onnx-256`) devolvía casi la imagen de entrada: 2,8/255 de diferencia media, y con mel a cero o real la salida cambiaba 3,6/255 | cambiado a **wav2lip_gan 96** (`bluefoxcreation/Wav2lip-Onnx`) → MAR med **0,085** |
| boca que abre poco | MAR p90 0,131 | máscara de fundido mal centrada y movimiento sin ganancia | máscara calculada **desde la caja de boca de cada placa** + **ganancia 1,30** sobre la diferencia con la placa → p90 **0,219** |
| boca adelantada al sonido | −83 ms (2 fotogramas) | el modelo mira una ventana de mel de 200 ms **hacia delante** | `retardo_frames` por plano: +2 en mara_medio, −2 en barman y mara_final → desfase ≈ 0 |

Consecuencia: el máster pasa de MAR med 0,019 a **0,082** en mara_medio y de 0,177 a
**0,169 con p90 0,238** en mara_final, y las **5/5 sílabas** de cada réplica tienen
apertura de boca a tiempo.

## Límites honestos

- El **barman** (maquillaje + grano) no lo detecta la malla facial: 0–1 % de los cuadros.
  Ahí solo se mide energía de movimiento de la caja de boca contra el audio (corr +0,40 a
  +0,52). **No se afirma qué fonema dice**: falta un detector robusto en cara oscura.
- La correlación MAR↔RMS tiene el pico ancho (±1 fotograma = ±42 ms), así que no se puede
  afirmar nada por debajo de eso.
- Un desfase residual de ±42 ms está dentro de tolerancia (ITU-R BT.1359: el audio puede
  adelantarse hasta 45 ms y retrasarse hasta 125 ms).

# El ingeniero de imagen

`qa/ingeniero.py` lee `salidas/QA_PERFECTO.json`, traduce cada defecto a un diagnóstico,
busca en **Hugging Face, GitHub y arXiv** quién resolvió lo mismo y escribe
`salidas/INGENIERO.md`. Los arreglos que ya se aplicaron y se midieron quedan en
`qa/REGISTRO_MEJORAS.json` con su antes → después (nada de promesas sin número).

```bash
python3 qa/ingeniero.py                       # diagnóstico del día + investigación
python3 qa/ingeniero.py --aplicar "ganancia 1,3" --antes 0.131 --despues 0.219 \
    --unidad "MAR p90" --nota "mara_medio, placa"
```
