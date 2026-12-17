# 20 guiones para redes — Fresas de Costa Rica

Escritos para la biblioteca que ya existe (`fresas/plates/`: campo, manos, macro, congelada,
pulpa, mermelada, batido, entrega, barra) y para los formatos que la gente realmente termina
de ver en 2026. Cada guion trae toma por toma: plano, rótulo y locución, con tiempos.

**Se produce con lo que ya está hecho:** `rodar_fresas.py` rueda los nueve planos una vez,
`montar_fresas.py` monta cualquier EDL y `rotular.py` quema el texto en la zona segura.
Un guion nuevo = una entrada en `PIEZAS` + agregar las líneas a este documento.

---

## Reglas que no se negocian (valen para los 20)

1. **Solo datos del sitio.** Precio base + IVA, ≈35 batidos de 14 oz por pack, tarifa plana
   por zona, mínimo 5 kg en Poás, WhatsApp 6065 1612, sin checkout. Si un dato no está en el
   sitio, no se dice: se calla.
2. **Aritmética visible.** Cuando se calcule algo (costo por batido), la cuenta va en
   pantalla: «₡14.500 ÷ 35 = ₡414». Un número sin la cuenta al lado es una promesa.
3. **Precio base, no frecuente.** El precio frecuente de la pulpa caduca el 31-dic-2026.
4. **Zona segura 2026, medida.** En 9:16 la caja de rótulo va entre y=290 y y=826 (arriba de
   la columna de iconos de TikTok, que empieza en y=840) y la marca en y=290. En 4:5 y 1:1,
   márgenes de 6 %. Fuentes: Meta Ads Guide (14 % arriba / 35 % abajo / 6 % lados), plantilla
   de TikTok In-Feed (240 / 660 + iconos x≥780 desde y=840) y plantilla vertical de Google
   (288 / 672 / 48 / 192). Se usa la unión de las tres: si sirve para una, sirve para todas.
5. **Locución a presupuesto:** ~14 caracteres por segundo, voz es-CR-JuanNeural, ritmo +10 %.
   Si una línea no cabe, se reescribe: no se acelera.
6. **Movimiento real:** ningún plano por debajo del 2 % de recorrido del ancho. Se mide con
   `fresas/qa_fresas.py` antes de entregar.
7. **Sin audio obligatorio:** todo dato importante va rotulado. El 80 % de las reproducciones
   empieza en silencio.
8. **Nada inventado sobre la empresa**: no hay clientes con nombre, ni años de trayectoria, ni
   «líderes del mercado», porque no está en el sitio.

### Duraciones 2026 (por qué estas y no otras)

| Plataforma | Formato | Dulce | Techo práctico |
|---|---|---|---|
| Reels | 9:16 · 1080×1920 | 7–30 s | hasta 3 min (más de eso no llega a nuevos) |
| TikTok | 9:16 · 1080×1920 | 15–34 s | 10 min en app |
| Shorts | 9:16 · 1080×1920 | 15–60 s | 3 min |
| Feed IG | 4:5 · 1080×1350 | 8–15 s | — |
| YouTube | 16:9 · 1920×1080 | 60–90 s | — |
| Stories / Status | 9:16 · 1080×1920 | 7–10 s por placa | 3–4 placas seguidas |

---

## Resumen

| # | Plataforma | Formato | Duración | Objetivo | Estado |
|---|---|---|---|---|---|
| 1 | Reels | 9:16 | 7 s | alcance (loop) | **hecho** |
| 2 | Reels | 9:16 | 15 s | guardados | **hecho** |
| 3 | Reels | 9:16 | 22 s | consultas | guion listo |
| 4 | Reels | 9:16 | 30 s | confianza | guion listo |
| 5 | TikTok | 9:16 | 34 s | retención | guion listo |
| 6 | TikTok | 9:16 | 15 s | identificación | falta placa |
| 7 | TikTok | 9:16 | 21 s | guardados | **hecho** |
| 8 | Shorts | 9:16 | 45 s | suscripciones | guion listo |
| 9 | Shorts | 9:16 | 30 s | búsqueda | guion listo |
| 10 | YouTube | 16:9 | 90 s | presentación B2B | guion listo |
| 11 | YouTube bumper | 16:9 | 6 s | recordación | guion listo |
| 12 | YouTube / web | 16:9 | 28,8 s | cabecera | **hecho** |
| 13 | Stories | 9:16 | 3×7 s | interacción | guion listo |
| 14 | Stories | 9:16 | 10 s | clics WhatsApp | guion listo |
| 15 | Feed | 4:5 | 12 s | guardados | guion listo |
| 16 | Feed | 4:5 | 12 s | venta de pulpa | guion listo |
| 17 | Feed | 1:1 | 8 s | marca | guion listo |
| 18 | Carrusel | 4:5 ×6 | 6 s + 5 placas | guardados | guion listo |
| 19 | LinkedIn | 16:9 | 45 s | contacto comercial | guion listo |
| 20 | WhatsApp Status | 9:16 | 10 s | pedido directo | guion listo |

---

## 1 · Reels 7 s — «Fuera de temporada» (loop)

**Objetivo:** alcance. Seis segundos y medio que se repiten sin que se note el corte: el
último fotograma se parece al primero, así la retención pasa del 100 % y el algoritmo lo
empuja. **Sin locución** — es un loop mudo a propósito.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–3,4 | macro (push-in) | FRESA FUERA DE TEMPORADA | — |
| 3,4–7,0 | congelada (push-in) | PACK 5 KG · ₡14.500 BASE | — |

Cierre: tarjeta no (rompería el loop). Marca arriba. **Hecho:** `salidas/fresas/FRESAS_loop_7s_9x16.mp4`
(7,0 s · sin locución, música sola · rótulos entre y=615 y y=825, dentro de la zona segura).

---

## 2 · Reels 15 s — catálogo rápido (**hecho**)

Es el `FRESAS_hero_15s_9x16.mp4` que ya está entregado: cuatro planos, cuatro datos, tarjeta
de precios. Aquí queda escrito para no volver a decidirlo.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–2,6 | macro | FRESA TODO EL AÑO | Fresa todo el año. |
| 2,6–5,4 | congelada | PACK 5 KG · ₡14.500 BASE | Congelada, pulpa y mermelada. |
| 5,4–8,2 | pulpa | PULPA 100% NATURAL · ₡13.000 | Pulpa natural, bolsa de un kilo. |
| 8,2–11,2 | batido | ≈35 BATIDOS DE 14 OZ POR PACK | Un pack rinde treinta y cinco batidos. |
| 11,2–15,2 | tarjeta | precios + WhatsApp | — |

---

## 3 · Reels 22 s — «La merma» (**hecho** · 23,3 s · 9:16 · PASS)

**Objetivo:** que un dueño de soda escriba. El enemigo no es otra marca: es la fresa fresca
que se le pudre el jueves. **Gancho:** «La fresa fresca dura 3 días» (dato de oficio, no del
sitio: por eso se dice como pregunta, no como cifra de la empresa).

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–3,6 | barra | LA FRESA FRESCA DURA POCO | La fresa fresca no aguanta la semana. |
| 3,6–7,0 | macro | CONGELADA, TODO EL AÑO | Congelada dura meses. |
| 7,0–11,0 | pulpa | PULPA 1 KG · ₡13.000 BASE | Pulpa en bolsa de un kilo. |
| 11,0–15,2 | batido | ≈35 BATIDOS DE 14 OZ | Rinde unos treinta y cinco batidos. |
| 15,2–18,0 | entrega | TARIFA PLANA POR ZONA | Le llega con tarifa plana. |
| 18,0–22,0 | tarjeta | precios + WhatsApp | — |

---

## 4 · Reels 30 s — «Del campo al pack» (**hecho** · 26,4 s · 9:16 · PASS)

**Objetivo:** confianza en el proceso (lo que ninguna foto de producto cuenta).
**Gancho:** amanecer en Poás, 1,5 s de campo sin texto.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–4,0 | campo | POÁS, COSTA RICA | En Poás, la fresa se recoge temprano. |
| 4,0–7,5 | manos | SE CONGELA EL MISMO DÍA | Y se congela el mismo día. |
| 7,5–11,0 | macro | FRESA CONGELADA · PACK 5 KG | Pack de cinco kilos. |
| 11,0–15,0 | congelada | ₡14.500 BASE | Precio base catorce mil quinientos. |
| 15,0–19,0 | mermelada | MERMELADA 2 KG · ₡7.800 | Y mermelada con trozos. |
| 19,0–23,0 | entrega | TARIFA PLANA POR ZONA | Entrega con tarifa plana por zona. |
| 23,0–30,0 | tarjeta | precios + WhatsApp | — |

---

## 5 · TikTok 34 s — «3 errores al comprar fresa congelada» (**hecho** · 32,4 s · 9:16 · PASS)

**Objetivo:** retención. Formato de lista: cada error es un corte, y el rótulo numerado
mantiene el ojo. **Gancho:** «3 errores» dicho en el rótulo, no en la voz (en TikTok el
primer segundo se ve, no se escucha).

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–3,0 | macro | 3 ERRORES AL COMPRAR FRESA | Tres errores al comprar fresa congelada. |
| 3,0–9,0 | congelada | 1 · COMPRAR POR PESO SIN SABER QUÉ RINDE | Uno: comprar por peso sin saber qué rinde. |
| 9,0–15,0 | batido | UN PACK RINDE ≈35 BATIDOS DE 14 OZ | Un pack rinde treinta y cinco batidos. |
| 15,0–21,0 | pulpa | 2 · CREER QUE LA PULPA ES MERMELADA | Dos: creer que la pulpa es mermelada. |
| 21,0–27,0 | mermelada | PULPA ₡13.000 · MERMELADA ₡7.800 | Son cosas distintas y precios distintos. |
| 27,0–30,0 | barra | 3 · NO PREGUNTAR LA RUTA | Tres: no preguntar por la ruta. |
| 30,0–34,0 | entrega | TARIFA PLANA POR ZONA | Hay tarifa plana por zona. |

---

## 6 · TikTok 15 s — POV soda en hora pico (**hecho** · versión B, 15,5 s · 9:16 · PASS)

**Objetivo:** identificación. «POV: son las 6 de la tarde y hay ocho batidos en la comanda».
**Estado:** se produjo la **versión B** que el propio guion autoriza —`barra` + `batido`, sin
locución— y está entregada. Sigue faltando el rodaje de barra con gente y prisa real para la
versión A; no se inventa una comanda ni un cliente.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–2,0 | barra (nueva) | POV: 6 PM, OCHO BATIDOS | — |
| 2,0–8,0 | barra (nueva) | LA FRESA NO PUEDE FALTAR | — |
| 8,0–12,0 | batido | UN PACK = ≈35 BATIDOS | — |
| 12,0–15,0 | entrega | WHATSAPP 6065 1612 | — |

Sin locución: POV se lee.

---

## 7 · TikTok 21 s — «¿Cuánto cuesta un batido?» (la cuenta en pantalla)

**Objetivo:** guardados. Es el formato que más se guarda en B2B: el que hace la cuenta.
**Aviso:** ₡414 por batido es aritmética sobre datos del sitio (₡14.500 base ÷ 35 batidos de
14 oz, fruta sola, sin IVA). La cuenta se muestra; no se esconde.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–3,0 | batido | ₡14.500 ÷ 35 = ? | ¿Cuánto cuesta un batido de fresa? |
| 3,0–7,0 | macro | PACK 5 KG · ₡14.500 BASE | El pack de cinco kilos cuesta catorce mil quinientos. |
| 7,0–11,0 | batido | RINDE ≈35 BATIDOS DE 14 OZ | Y rinde unos treinta y cinco batidos. |
| 11,0–15,0 | batido | ≈₡414 POR BATIDO | Son unos cuatrocientos catorce por batido. |
| 15,0–18,0 | pulpa | PRECIO BASE + IVA · SOLO FRUTA | Precio base, más IVA, y es solo la fruta. |
| 17,0–21,0 | tarjeta | WhatsApp 6065 1612 | — |

**Hecho:** `salidas/fresas/FRESAS_cuenta_21s_9x16.mp4` (21,0 s · cinco líneas de voz, todas
caben: factor máximo 0,99 · QA 0 defectos).

---

## 8 · Shorts 45 s — «Cuánto rinde un pack» (**hecho** · 43,3 s · 9:16 · PASS)

**Objetivo:** suscripciones y búsqueda. Los Shorts aguantan 45 s cuando el contenido es
instructivo. Tono de manual, no de anuncio: qué entra, qué rinde, qué se guarda.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–4,0 | congelada | CUÁNTO RINDE UN PACK DE 5 KG | Cuánto rinde un pack de cinco kilos. |
| 4,0–10,0 | macro | ≈35 BATIDOS DE 14 OZ | Rinde unos treinta y cinco batidos de catorce onzas. |
| 10,0–16,0 | pulpa | PULPA: BOLSA DE 1 KG · ₡13.000 | La pulpa viene en bolsa de un kilo. |
| 16,0–22,0 | mermelada | MERMELADA: CUBETA DE 2 KG · ₡7.800 | La mermelada, en cubeta de dos kilos. |
| 22,0–28,0 | batido | SOLO FRUTA: EL AZÚCAR ES SUYA | El rendimiento es de fruta sola: el azúcar y la leche los pone usted. |
| 28,0–34,0 | entrega | MÍNIMO 5 KG EN POÁS | El mínimo en Poás son cinco kilos. |
| 34,0–40,0 | barra | PARA SODAS, CAFETERÍAS, HELADERÍAS | Para sodas, cafeterías y heladerías. |
| 40,0–45,0 | tarjeta | precios + WhatsApp | — |

---

## 9 · Shorts 30 s — «Por qué se congela el mismo día» (**hecho** · 29,8 s · 9:16 · PASS)

**Objetivo:** aparecer en búsquedas de «fresa congelada Costa Rica». Contenido explicativo
corto, sin venta hasta el final.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–4,0 | campo | POÁS · FRESA DE ALTURA | En Poás la fresa madura despacio. |
| 4,0–9,0 | manos | SE RECOGE TEMPRANO | Se recoge temprano. |
| 9,0–14,0 | congelada | SE CONGELA EL MISMO DÍA | Y se congela el mismo día. |
| 14,0–19,0 | macro | SIN DESCONGELAR Y VOLVER A CONGELAR | Sin romper la cadena de frío. |
| 19,0–24,0 | pulpa | PULPA 1 KG · ₡13.000 BASE | Pulpa natural en bolsa de un kilo. |
| 24,0–30,0 | tarjeta | WhatsApp 6065 1612 | — |

---

## 10 · YouTube 90 s — institucional B2B (**hecho** · 83,13 s · 16:9 · PASS)

**Objetivo:** el vídeo que se manda por correo cuando alguien pregunta «¿ustedes qué hacen?».
Ritmo más lento que TikTok: el espectador aquí sí escucha. Voz a ritmo normal (no +10 %).

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–6,0 | campo | — | (sin voz, solo campo y ambiente) |
| 6,0–16,0 | campo | FRESAS DE COSTA RICA · POÁS | Somos fresa de Poás, congelada para que dure. |
| 16,0–26,0 | manos | RECOGIDA Y CONGELADA EL MISMO DÍA | Recogemos y congelamos el mismo día. |
| 26,0–38,0 | macro | FRESA CONGELADA · PACK 5 KG · ₡14.500 BASE | Fresa congelada en pack de cinco kilos, precio base catorce mil quinientos. |
| 38,0–50,0 | pulpa | PULPA 100% NATURAL · 1 KG · ₡13.000 | Pulpa natural, bolsa de un kilo, trece mil. |
| 50,0–60,0 | mermelada | MERMELADA CON TROZOS · 2 KG · ₡7.800 | Mermelada con trozos, cubeta de dos kilos. |
| 60,0–72,0 | barra | PARA SODAS, CAFETERÍAS, HELADERÍAS | Trabajamos con sodas, cafeterías y heladerías. |
| 72,0–84,0 | entrega | TARIFA PLANA POR ZONA · MÍNIMO 5 KG | Entregamos con tarifa plana por zona. |
| 84,0–90,0 | tarjeta | precios + WhatsApp | Precios base más IVA. Se pide por WhatsApp. |

---

## 11 · YouTube 6 s — bumper (**hecho** · 5,5 s · 16:9 · PASS)

**Objetivo:** recordación. Seis segundos, sin voz, con un solo mensaje: marca + precio.
Entra antes de un vídeo largo o como anuncio no saltable.

| t | plano | rótulo |
|---|---|---|
| 0,0–2,5 | macro (corte seco) | FRESAS DE COSTA RICA |
| 2,5–6,0 | tarjeta recortada | PACK 5 KG · ₡14.500 BASE · WHATSAPP 6065 1612 |

---

## 12 · YouTube / web 28,8 s — spot (**hecho**)

`FRESAS_spot_30s_16x9.mp4`, ya entregado. Siete planos, tarjeta final con lista de precios.

---

## 13 · Stories 3 × 7 s — encuesta (**hecho** · 3×7 s · 9:16 · 3 PASS)

**Objetivo:** interacción (la encuesta es el único formato de Stories que sube alcance).
Las tres placas se publican seguidas, con sticker de encuesta en la primera y de enlace en la
tercera. **Nada de cifras inventadas:** la pregunta no afirma un precio, pregunta.

| placa | plano | rótulo | sticker |
|---|---|---|---|
| 1 (7 s) | macro | ¿CUÁNTO PAGÁS EL KILO DE FRESA EN ENERO? | encuesta: «mucho / demasiado» |
| 2 (7 s) | campo | DESDE POÁS · TARIFA PLANA POR ZONA | — |
| 3 (7 s) | tarjeta | PACK 5 KG · ₡14.500 BASE + IVA | enlace a WhatsApp 6065 1612 |

---

## 14 · Stories 10 s — precios de hoy (**hecho** · 10 s · 9:16 · PASS)

**Objetivo:** clics a WhatsApp. Tarjeta animada (zoom lentísimo sobre la lista) para que no
parezca una foto fija. Es el único formato que se puede publicar tres veces por semana sin
gastar el feed.

| t | plano | rótulo |
|---|---|---|
| 0,0–10,0 | tarjeta 9:16 (zoom) | 3 precios + WhatsApp 6065 1612 + «precios base + IVA» |

---

## 15 · Feed 4:5 12 s — congelada (**hecho** · 11,58 s · 4:5 · PASS)

**Objetivo:** guardados en feed. 1080×1350, **sin voz** (el feed se ve mudo): el dato va en
rótulo a 4,5:1 de contraste mínimo.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–5,0 | macro | FRESA CONGELADA | — |
| 5,0–12,0 | congelada | PACK 5 KG · ₡14.500 BASE | — |

---

## 16 · Feed 4:5 12 s — pulpa (**hecho** · 11,58 s · 4:5 · PASS)

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–5,0 | pulpa | PULPA 100% NATURAL | — |
| 5,0–12,0 | batido | 1 KG · ₡13.000 BASE · ≈35 BATIDOS POR PACK | — |

---

## 17 · Feed 1:1 8 s — sello de marca (**hecho** · 8 s · 1:1, 9:16, 16:9, 4:5 y 2:3 · 5 PASS)

**Objetivo:** marca. 1080×1080, sin producto: solo el sello sobre crema con marimba. Sirve
para cerrar cualquier carrusel y para el avatar del perfil.

| t | plano | rótulo |
|---|---|---|
| 0,0–8,0 | sello (gráfico nuevo) | FRESAS DE COSTA RICA · DEL CAMPO A SU COCINA |

---

## 18 · Carrusel 4:5 × 6 — guía de rendimiento (**hecho** · placa 1 vídeo 6 s + 5 placas fijas)

**Objetivo:** guardados y compartidos (el carrusel es el formato que más se guarda).
Placa 1 es vídeo (6 s, el único que se mueve), las otras cinco son fijas: así pesa poco y se
desliza.

| placa | contenido |
|---|---|
| 1 | vídeo 6 s · batido terminado · rótulo «≈35 BATIDOS DE 14 OZ POR PACK» |
| 2 | still macro · «FRESA CONGELADA / PACK 5 KG / ₡14.500 BASE» |
| 3 | still pulpa · «PULPA 1 KG / ₡13.000 BASE» |
| 4 | still mermelada · «MERMELADA 2 KG / ₡7.800 BASE» |
| 5 | mapa de tarifas planas por zona (gráfico nuevo: Poás, Grecia, Alajuela, Heredia…) |
| 6 | tarjeta WhatsApp 6065 1612 · «precios base + IVA · sin checkout» |

---

## 19 · LinkedIn 45 s — abastecimiento estable (**hecho** · 47,13 s · 16:9 · PASS)

**Objetivo:** contacto comercial (no likes). Aquí el argumento no es el sabor, es la
previsibilidad: mismo producto en marzo y en agosto, factura electrónica, tarifa plana. Tono
sobrio, sin música de TikTok.

| t | plano | rótulo | voz |
|---|---|---|---|
| 0,0–6,0 | campo | ABASTECIMIENTO QUE NO DEPENDE DE LA TEMPORADA | (silencio 2 s) |
| 6,0–14,0 | congelada | CONGELADO EL MISMO DÍA | Congelamos el mismo día de la recolección. |
| 14,0–22,0 | macro | MISMO PRODUCTO EN MARZO Y EN AGOSTO | El producto es el mismo en marzo y en agosto. |
| 22,0–30,0 | pulpa | PULPA Y MERMELADA · PRECIOS BASE | También pulpa y mermelada, a precio base. |
| 30,0–38,0 | entrega | TARIFA PLANA POR ZONA · FACTURA ELECTRÓNICA | Con tarifa plana por zona y factura electrónica. |
| 38,0–45,0 | tarjeta | WhatsApp 6065 1612 | Se pide por WhatsApp: atención humana. |

---

## 20 · WhatsApp Status 10 s — pedido directo (**hecho** · 9,63 s · 9:16 · PASS)

**Objetivo:** pedido. Se ve en la lista de chats, en pantalla pequeña y con el pulgar encima:
tipografía grande, tres precios, el teléfono enorme. Sin voz.

| t | plano | rótulo |
|---|---|---|
| 0,0–3,0 | macro | PRECIOS DE HOY |
| 3,0–10,0 | tarjeta | ₡14.500 · ₡13.000 · ₡7.800 base + IVA · 6065 1612 |

---

## 21 · Pieza narrativa — «Que no falte» (**hecho**)

No es un guion de los 20: es la pieza de marca que los 20 alimentan. Tesis explícita —**las
fresas deben estar en la mesa de cada costarricense**— contada en 62 s, en 16:9 y 9:16, con
subtítulo en vez de caja de precio y una sola tarjeta al final. Escaleta completa, decisiones
y medidas en `fresas/ESCALETA_HISTORIA.md`.

| | |
|---|---|
| Plataforma | YouTube (16:9) · Reels/TikTok (9:16, versión propia, no recorte) |
| Duración | 62,1 s |
| Objetivo | marca: que «fresa» deje de ser ingrediente de temporada y pase a ser costumbre |
| Gancho | una mesa con las sillas encima y un plato vacío (el hueco, no el producto) |
| Cierre | **QUE NO FALTE.** + WhatsApp 6065 1612 + los tres precios base |
| Métrica | retención a 15 s y a 45 s; guardados; consultas que dicen «la mesa» |

Texto por plano (locución = subtítulo, palabra por palabra): ver la escaleta. En una línea:
*un puesto vacío · la fruta que falta · se recoge en Poás con neblina · se congela el mismo
día · llega a la soda, a la mesa, a la panadería, a la heladería · que no falte.*

---
## 22-31 · Serie «RAZÓN» — diez carteles (**hecho**)

Diez piezas de 8,4 s, un plano cada una, producidas y medidas. No son una variación de los 20
guiones: son otro sistema —**cartel suizo en movimiento**— y responden, una por una, las
objeciones reales del cliente. Cada pieza es un diálogo de dos voces es-CR: la pregunta la hace
el cliente (mujer), la contesta la marca (hombre), y las dos están escritas en pantalla.

| # | Objeción | Respuesta | Plano |
|---|---|---|---|
| 22 | ¿Y si no es temporada? | SE CONGELA EL MISMO DÍA | congelada |
| 23 | ¿Cuánto cuesta un batido? | ₡414 POR BATIDO | batido |
| 24 | ¿Y lo que se me madura? | LA MERMA NO SE SIRVE | barra |
| 25 | ¿Cuánto tiempo pierdo limpiando? | LLEGA LISTA | pulpa |
| 26 | ¿Cuánta le echo al vaso? | 14 ONZAS SIN ADIVINAR | macro |
| 27 | ¿Y para el pan? | MERMELADA DE TROZOS | mermelada |
| 28 | ¿De dónde viene? | DE POÁS CON NEBLINA | manos |
| 29 | ¿Cuánto es el envío? | TARIFA PLANA POR ZONA | entrega |
| 30 | ¿Cómo lo pido? | SIN CHECKOUT | heladeria |
| 31 | ¿Por qué fresas? | QUE NO FALTE | campo |

Escaleta, sistema de diseño, guiones con diálogo y ficha técnica: `fresas/SERIE_RAZON.md`.
Las diez llevan el bloque de contacto (WhatsApp 6065 1612 · sin checkout) en la zona segura.

---
## Qué falta para producirlos

| Pieza | Necesita | Se resuelve con |
|---|---|---|
| 6 (POV soda) | placa de barra con gente y prisa real | rodaje propio o placa nueva generada |
| 7 y 8 | montaje de la cuenta en pantalla y del rendimiento | EDL nuevo con los planos que ya existen |
| 12 y 14 | spot 28,8 s y Stories de precios | ya hay placa y precios; falta montar |
| 10 (institucional) | un plano de voz de la empresa | rodaje: no se puede inventar |
| 21 (historia) | versiones de 15 s y 30 s para pauta | cortar de la propia escaleta: los planos 1+2 (15 s) y 1-4 (30 s) ya existen |
| Todos | aprobación de precios vigentes | revisar el 1-ene-2027 (cambia el frecuente de la pulpa) |

## Plan de publicación (2 semanas, 1 pieza diaria)

| Día | Pieza | Por qué en ese orden |
|---|---|---|
| 1 | 1 (loop 7 s) | el loop compra alcance barato |
| 2 | 13 (encuesta) | la encuesta trae respuestas, no solo vistas |
| 3 | 3 (merma) | primer mensaje de venta, ya con audiencia tibia |
| 4 | 15 (feed congelada) | el feed necesita producto |
| 5 | 5 (3 errores) | TikTok premia lista, no anuncio |
| 6 | 14 (precios) | sábado: la gente pide |
| 7 | 18 (carrusel) | domingo: se guarda |
| 8 | 7 (la cuenta) | el que más se guarda del set |
| 9 | 9 (por qué se congela) | contenido de búsqueda |
| 10 | 16 (feed pulpa) | empuja la segunda presentación |
| 11 | 4 (del campo al pack) | confianza a mitad de camino |
| 12 | 20 (status) | recordatorio directo a contactos |
| 13 | 8 (cuánto rinde) | Shorts largo, sábado |
| 14 | 19 (LinkedIn) | lunes: decisores en LinkedIn |
