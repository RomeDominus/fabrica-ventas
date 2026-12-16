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
