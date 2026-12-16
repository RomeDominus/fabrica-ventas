# ESCALETA — tres piezas para Fresas de Costa Rica

Una biblioteca de 9 planos (rodados una vez) y tres montajes distintos. Todos los datos en
pantalla salen del sitio B2B; ver `MARCA.md`.

## Biblioteca de planos (1280×720, 4 s cada uno, sin rótulos)

| Plano | Imagen | Gesto de cámara |
|---|---|---|
| `campo` | amanecer en el campo de fresas de Poás | push-in |
| `manos` | manos recogiendo la fresa | desplazamiento lateral |
| `macro` | fresas en la caja de cosecha, macro | push-in |
| `congelada` | fresa congelada saliendo del pack de 5 kg sobre acero | push-in |
| `pulpa` | pulpa 100 % natural cayendo en la bolsa de 1 kg | push-in |
| `mermelada` | mermelada artesanal con trozos, cuchara | push-in |
| `batido` | batido de 14 oz servido en la soda | push-in |
| `entrega` | entrega en la puerta del negocio | desplazamiento lateral |
| `barra` | barra de cocina: cubeta, pulpa y licuadora | push-in |

Sin rótulos a propósito: el mismo plano entra en el vertical y en el horizontal, y el texto
se quema en el montaje (a la medida de cada formato). Así el gancho del vertical no queda
cortado al recortar, que es el error que ya cometimos con el cortometraje.

## A · Hero 15 s · 9:16 (Reels / TikTok / Stories)

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0-2,6 | macro | **FRESA TODO EL AÑO** | Fresa fuera de temporada no tiene que ser un problema. |
| 2,6-5,4 | congelada | **Pack 5 kg · ₡14.500 base** | Fresa congelada, pulpa y mermelada, al por mayor. |
| 5,4-8,2 | pulpa | **Pulpa 100 % natural · ₡13.000 base** | Pulpa cien por ciento natural, en bolsas de un kilo. |
| 8,2-11,2 | batido | **≈35 batidos de 14 oz por pack** | Un pack rinde unos treinta y cinco batidos de catorce onzas. |
| 11,2-15,0 | tarjeta | **Precio base + IVA · WhatsApp 6065 1612** | Precio base, más IVA. Le atendemos por WhatsApp. |

Gancho en el primer segundo (producto macro, sin logos), cambio visual cada 2,6-3 s,
subtítulo siempre, cierre con precio y teléfono.

## B · Spot 30 s · 16:9 (web, Facebook, YouTube)

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0-4,0 | campo | **POÁS, COSTA RICA** | En Poás, la fresa se recoge temprano. |
| 4,0-7,0 | manos | **Ruta desde Poás** | Y se congela el mismo día. |
| 7,0-10,5 | macro | **Fresa congelada · pack 5 kg · ₡14.500 base** | Fresa congelada en pack de cinco kilos. |
| 10,5-14,5 | pulpa | **Pulpa 100 % natural · ₡13.000 base** | Pulpa natural, triturada y congelada. |
| 14,5-18,5 | mermelada | **Mermelada con trozos · 2 kg · ₡7.800 base** | Mermelada artesanal con trozos. |
| 18,5-22,5 | barra | **Para sodas, cafeterías, heladerías** | Para sodas, cafeterías, heladerías y pastelerías. |
| 22,5-26,5 | entrega | **Tarifa plana por zona · mínimo 5 kg en Poás** | Entrega con tarifa plana por zona. |
| 26,5-30,0 | tarjeta | **Precio base + IVA · WhatsApp 6065 1612** | Precio base, más IVA. Le atendemos por WhatsApp. |

## C · Teaser 9 s · 9:16 (Stories, pauta corta)

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0-3,0 | macro | **FRESA CONGELADA POR MAYOR** | Fresa congelada por mayor. |
| 3,0-6,0 | congelada | **Pack 5 kg · ₡14.500 base** | Pack de cinco kilos. |
| 6,0-9,0 | tarjeta | **WhatsApp 6065 1612** | Consulta por WhatsApp. |

## Reglas de montaje

- Voz: `es-CR-JuanNeural`, ritmo pausado; la música baja 6 dB bajo la voz.
- Rótulo: crema `#FFFAF3` sobre caja roja `#BD2D42`, cuerpo grande, máximo 2 líneas.
- Marca discreta arriba a la izquierda en todo el vídeo.
- Tarjeta final: crema, banda roja, precios base y teléfono. Nunca un logo solo.
- Cierre legal: "Precios base; se agrega el IVA según factura electrónica."

---

## EDL final ejecutada (16-dic-2026)

Lo que realmente se montó, con formato y duración cerrados. Se conserva el resto del
documento como biblioteca: los planos y sus rótulos siguen disponibles para nuevos cortes.

| Pieza | Formato | Duración real | Planos (en orden) | Tarjeta |
|---|---|---|---|---|
| `FRESAS_hero_15s_9x16` | 1080×1920 | 15,2 s | macro · congelada · pulpa · batido | 4,0 s |
| `FRESAS_spot_30s_16x9` | 1280×720 | 28,8 s | campo · manos · macro · pulpa · mermelada · barra · entrega | 3,6 s |
| `FRESAS_spot_30s_9x16` | 1080×1920 | 29,2 s | el mismo spot (misma EDL, otro encuadre) | 4,0 s |
| `FRESAS_teaser_9s_9x16` | 1080×1920 | 9,6 s | macro · congelada | 4,0 s |

Reglas que quedaron grabadas en el código (no en un documento aparte):

1. Un plano de 4 s se rueda una vez y sirve a todas las piezas y a los dos formatos; el
   recorte vertical (x por plano) se guarda en `fresas/build/recortes.json`.
2. El rótulo **nunca** va en la placa: se quema en el montaje, con la medida de cada formato.
3. El rótulo entra 0,30 s después del corte y sale 0,15 s antes del siguiente.
4. La tarjeta final se maqueta dos veces (9:16 y 16:9); no se escala una para la otra.
5. Todo precio que aparezca tiene que estar en el sitio y ser precio **base**.

Medición de esta EDL: `salidas/fresas/QA_FRESAS.md` (4 piezas, 0 defectos).
