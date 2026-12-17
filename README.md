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

## Regla de casa: el taller no pasa de 128 MB

La copia de la sesión tiene techo: 128 MB y 10.000 archivos. El 17-dic-2026 el taller llegó a
233 MB y **21 archivos se quedaron sin guardar** — se descubrió al ver el aviso de «workspace
over budget», no antes. Desde entonces:

1. **Medir antes de rodar**: `python3 fresas/presupuesto.py --detalle`. Si pasa de 115 MB, no
   cabe una tanda nueva.
2. **Lo entregado y pesado vive en Drive**, con miniatura local y enlace en la vitrina. Pasos en
   `ARCHIVO_DRIVE.md`; el registro está en `fresas/archivo_drive.json`.
3. **Los intermedios no se guardan**: `*_fondo.mp4`, `*_mudo.mp4`, `shot_*.mp4`, los WAV de
   mezcla y `placa_*.png` se regeneran con el pipeline en minutos.
4. La vitrina sabe enseñar una pieza que no está: tarjeta con miniatura, etiqueta «archivada en
   Drive» y botón a Drive, sin reproductor. Nada se cae de la página.
