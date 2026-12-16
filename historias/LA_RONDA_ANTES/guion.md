# LA PENÚLTIMA RONDA
### precuela de «Última ronda» · 2 min 30 s · 14 planos · dos tandas

**Logline.** La noche que Tomás se muere, entra al diner creyendo que solo va a tomar
una, y el barman le sirve la penúltima mientras le explica —sin decirlo— que ya no sale.

**Tono.** Neo-noir de pueblo, húmedo, con el mismo grano y la misma paleta que
«Última ronda»: rojo de neón, verde de fluorescente muerto, negro que se come el pelo.
Nada de sustos: el miedo está en la cortesía del barman.

**Relación con la anterior.** Es *antes*. Aquí se ve cómo la camioneta llegó al
estacionamiento y por qué Mara la encuentra vacía. Los planos 11–14 enganchan
directamente con el arranque de «Última ronda» (misma barra, misma placa, mismas cajas
de boca ya calibradas: `plates2/mara_medio.jpg`, `plates/s7_barman.jpg`,
`plates2/mara_final.jpg`).

**Voz.** `es-CR-JuanNeural` (Tomás, barman) · `es-CR-MariaNeural` (Mara, solo planos 12–14).

---

## Guion técnico

| # | Plano | Placa | Mov. | Duración | Qué pasa / diálogo |
|---|---|---|---|---|---|
| 1 | Exterior del diner, noche, lluvia fina | `plates3/ext_diner.jpg` (nueva) | der | 9 s | La camioneta entra al cuadro y se apaga. Nadie baja. |
| 2 | Detalle: llave puesta, motor caliente | `plates3/llave.jpg` (nueva) | in | 5 s | — (solo gota y motor) |
| 3 | Tomás en la puerta, contraluz | `plates3/puerta.jpg` (nueva) | in | 7 s | TOMÁS: «¿Todavía abren?» |
| 4 | La barra vacía, sillas arriba | `plates/s1_dialogo.jpg` | der | 8 s | BARMAN (fuera de cuadro): «Para usted, siempre.» |
| 5 | Barman secando un vaso | `plates/s7_barman.jpg` | in | 11 s | BARMAN: «Se le hizo tarde, don Tomás.» |
| 6 | Manos de Tomás sobre la barra | `plates2/mano_gris.jpg` | fijo | 6 s | TOMÁS: «Se me hizo de noche manejando.» |
| 7 | Taza que nadie pidió | `plates2/taza.jpg` | in | 6 s | BARMAN: «Aquí no se sirve café a esta hora.» |
| 8 | Perfil de Tomás, media luz | `plates2/mara_medio.jpg` *(reuso, caja calibrada)* | in | 12 s | TOMÁS: «¿Y usted cómo sabe mi nombre?» · BARMAN: «Usted firmó, cuando entró.» |
| 9 | La camioneta, desde adentro del diner | `plates3/ventana_camioneta.jpg` (nueva) | der | 9 s | — (solo lluvia) |
| 10 | Barman sirviendo la penúltima | `plates/s7_barman.jpg` | in | 12 s | BARMAN: «Esta va por cuenta de la casa. La próxima ya no.» |
| 11 | Tomás bebe, se mira las manos | `plates2/mano_gris.jpg` | fijo | 7 s | TOMÁS: «¿Por qué no me veo las líneas?» |
| 12 | Mara entra, empapada | `plates2/mara_final.jpg` *(reuso)* | in | 10 s | MARA: «¿Viste a mi hermano?» · BARMAN: «Anoche acá no entró nadie.» (eco del original) |
| 13 | Los tres en el espejo de la barra | `plates3/espejo.jpg` (nueva) | in | 9 s | Nadie refleja a Tomás. |
| 14 | Exterior: la camioneta sola, amanece | `plates3/ext_diner_amanece.jpg` (nueva) | out | 8 s | — (motor que sigue caliente) |

**Total: 119 s de imagen + créditos (12 s) ≈ 2 min 11 s.** Con las respiraciones de
montaje queda en 2 min 30 s.

---

## Dos tandas (por qué)

La tanda 1 (planos 1–7, ~52 s) se rueda con **placas nuevas** que hay que calibrar
(caja de boca, ojos, profundidad). La tanda 2 (planos 8–14, ~67 s) reutiliza las tres
placas ya calibradas, así que su riesgo es casi cero.

Tanda 1: calibrar → render → QA con `qa/qa_perfecto.py` + `qa/qa_cine.py` → cerebro.
Tanda 2: render directo y QA conjunto.

## Lo que el pipeline ya hace bien (y hay que no romper)

- **Paralaje por profundidad** (Depth Anything V2, ONNX CPU): temblor de cámara
  0,29 → **0,06 px/cuadro²** y nitidez 186 → **269** frente al recorte GrabCut.
- **Labios**: wav2lip GAN96 con máscara desde la caja de boca, ganancia 1,30, retardo
  por plano, y **grano de la placa 2,0** (textura boca/piel 0,34 → **0,61**).
- **QA por fonemas**: 5/5 sílabas con apertura a tiempo, desfase +0 ms.

## Lo que hay que resolver en esta historia (y es nuevo)

1. **Placas nuevas**: calibrar caja de boca + ojos en cada una (el barman maquillado
   sigue sin malla facial: en sus planos no se podrá auditar fonema, solo movimiento).
2. **Plano 13 (espejo)**: el reflejo obliga a duplicar la capa con desplazamiento
   inverso. Es el único plano con riesgo técnico real.
3. **Duración**: 14 planos × ~8 s con paralaje profundo. El render en CPU tarda
   ~35 s por plano de 12 s → la tanda completa ≈ 8 min. Cabe sin GPU.
