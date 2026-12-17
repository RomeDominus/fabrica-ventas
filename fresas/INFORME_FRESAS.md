# Vídeos para Fresas de Costa Rica — informe de diseño

**Fecha:** 16 de diciembre de 2026 · **Encargo:** «analiza, investiga y piensa como diseñador gráfico» · **Entrega:** 4 piezas medidas, 2 formatos.

---

## 1. Lo primero no fue producir: fue leer el sitio

Un vídeo de marca que no coincide con el sitio donde va a vivir es un vídeo que hay que rehacer. Así que antes de tocar una imagen hice tres cosas: leer el sitio real, sacar la identidad del CSS real, y decidir qué se puede decir en pantalla sin inventar un dato.

### Lo que el sitio dice (y por lo tanto lo único que se puede rotular)

| Dato | Valor en el sitio | Dónde aparece en las piezas |
|---|---|---|
| Fresa congelada | pack 5 kg · **₡14.500 base** | rótulo de plano + tarjeta final |
| Pulpa 100 % natural | SKU FCR-PULPA-1KG · bolsa 1 kg · **₡13.000 base** | rótulo + tarjeta |
| Mermelada con trozos | cubeta 2 kg · **₡7.800 base** | rótulo + tarjeta |
| Rinde | ≈ **35 batidos de 14 oz** por pack (fruta sola) | rótulo del plano 4 del hero, con el ≈ delante |
| IVA | **precios base, + IVA** | pie de la tarjeta, literal |
| Entrega | **tarifa plana por zona**, mínimo 5 kg en Poás | rótulo final del spot |
| Atención | **WhatsApp 6065 1612**, humana | tarjeta final, enorme |
| Compra | **sin checkout**: se pide por WhatsApp | pie de la tarjeta |

Nada más se rotula. No hay «envíos a todo el país», no hay «calidad premium», no hay año de fundación: si no está en el sitio, no está en el vídeo.

**Aviso de vigencia (importante):** el precio *frecuente* de la pulpa (₡11.000 hasta el 31-dic-2026, ₡12.000 desde el 1-ene-2027) cambia en dos semanas. Por eso las piezas usan el **precio base** (₡13.000), que es el que no caduca. Si quieren presumir el frecuente, hay que re-renderizar: el texto está en una sola línea de `montar_fresas.py` (y en la tarjeta).

### Identidad visual: extraída, no inventada

Paleta tomada de los colores realmente usados en el `styles.css` del sitio:

| Color | Hex | Uso en el sitio | Uso en el vídeo |
|---|---|---|---|
| Rojo fresa | `#BD2D42` | marca / acentos (4 usos) | caja de rótulo y banda de la tarjeta |
| Verde hoja | `#286444` | texto de apoyo (4) | banda de WhatsApp |
| Verde profundo | `#173F30` | títulos (4) | títulos de precio |
| Crema | `#FFFAF3` | fondo (6) | texto sobre rojo y fondo de tarjeta |
| Miel | `#F4D786` | detalle (2) | «DE COSTA RICA» y «WHATSAPP» |
| Hueso | `#E9DECF` | líneas (6) | separadores de la lista de precios |

Tipografía: el sitio no declara `@font-face`; usa una sans del sistema. Para que el vídeo no dependa de fuentes que en otra máquina no existan, se usa **DejaVu Sans Bold** (la misma que ya usa el cortometraje), con jerarquía fija: 62 px de rótulo en 1080×1920, 38 px en 1280×720.

### Los otros dos sitios

- **WordPress** (`fresasdecostarica.wordpress.com`): consultado. Es un blog editorial de recetas y pautas de montaje para pastelerías — tono didáctico, sin precios, sin paleta de marca. Confirma el público (panadería/pastelería/soda) pero **no sirve como referencia gráfica**: no tiene identidad visual que copiar.
- **GitHub Pages** (`fresasdecostarica-dot.github.io`): no respondió (error de carga en dos intentos). No se usó como referencia; queda pendiente confirmar si publica la misma hoja de estilos.

**Conclusión de la investigación:** la marca vive en el sitio de Vercel. Ahí está la paleta, el tono y los únicos datos autorizados. Todo lo demás (WordPress) es contenido, no identidad.

---

## 2. La decisión de diseño

### El problema de un B2B

Fresas de Costa Rica no le vende a alguien que se antoja: le vende a una soda que necesita que el batido sepa igual en marzo que en agosto. Un vídeo aspiracional («fresas hermosas, atardecer, familia feliz») no le dice nada a un dueño de cafetería. Lo que le sirve son **tres cosas en 15 segundos**: hay producto todo el año, cuánto cuesta, y cómo se pide.

De ahí la gramática de las cuatro piezas:

1. **Plano de producto reconocible** (lo que va a recibir).
2. **Un solo dato por rótulo**, legible sin sonido, en caja roja de marca.
3. **Cierre con la lista de precios y el WhatsApp**, no con un logo. El logo no vende; el teléfono sí.

### Sistema, no vídeo suelto

Nueve planos se ruedan una vez (`fresas/rodar_fresas.py`) y se montan cuatro veces (`fresas/montar_fresas.py`). Así el catálogo crece sin volver a rodar: mañana piden «el mismo spot con la mermelada de 5 kg» y es una línea de EDL, no una producción.

| Pieza | Formato | Duración | Para qué |
|---|---|---|---|
| `FRESAS_hero_15s_9x16.mp4` | 9:16 · 1080×1920 | 15,2 s | Reels/TikTok/Stories; gancho de producto y precios |
| `FRESAS_spot_30s_16x9.mp4` | 16:9 · 1280×720 | 28,8 s | cabecera del sitio, YouTube, presentación a clientes |
| `FRESAS_spot_30s_9x16.mp4` | 9:16 · 1080×1920 | 29,2 s | el mismo spot donde el vertical manda |
| `FRESAS_teaser_9s_9x16.mp4` | 9:16 · 1080×1920 | 9,6 s | Stories/WhatsApp: dos planos y un precio |

### Detalles que se ven poco y se notan mucho

- **El rótulo se parte por segmentos, no por caracteres.** «PACK 5 KG · ₡14.500 BASE» se parte entre «PACK 5 KG» y el precio; nunca deja «BASE» huérfano en una segunda línea. Un precio partido se lee como error.
- **El rótulo respira:** entra 0,30 s después del corte y sale 0,15 s antes del siguiente. Sin aire, un vídeo con texto en cada plano parece un teleprinter.
- **Fondo del texto a 86 % de opacidad, radio 0,22 em, contraste mínimo medido 8,7:1** (WCAG pide 4,5:1). El rótulo se lee sobre cielo, sobre fresa roja y sobre acero.
- **La tarjeta final no es un logo:** es la lista de precios, el WhatsApp en 122 px y el pie legal. Dos maquetas distintas para 9:16 y 16:9 — escalar la misma deja media pantalla vacía.
- **Prenda de color:** grado limpio (saturación +6 %, contraste +5 %, viñeta suave). Nada del teal de cine del cortometraje: aquí se vende fruta y tiene que parecer fruta.
- **Música sin licencias:** marimba sintetizada (armónicos de madera sobre I–V–vi–IV a 92 ppm) generada en `fresas/musica_fresas.py`. Es un B2B costarricense; la marimba es del lugar, y no hay que pagar regalías ni acreditar a nadie.

---

## 3. Voz

Locución **es-CR-JuanNeural** (voz costarricense real, no español neutro), ritmo +10 %: la locución cabe en planos de 2,6 s sin sonar apurada. El copy no repite el rótulo, lo completa:

> «En Poás, la fresa se recoge temprano.» · «Pack de cinco kilos, catorce mil quinientos.» · «Entrega con tarifa plana por zona.»

Las 20 líneas de las cuatro piezas **caben en su plano** (factor máximo 1,02, o sea ninguna se aceleró de forma audible). Verificado, no supuesto: la primera versión tenía líneas que necesitaban 1,9× de velocidad; se reescribieron.

Nivel de mezcla medido: **−14,5 a −15,5 LUFS** integrado y **pico −1,45 dBTP** (norma de redes: −14 LUFS, techo −1 dBTP). La música va a 0,16 de la voz: se entiende el precio sin subir el volumen. La ganancia que falta hasta −14 no se puede meter sin pasar el techo de pico; el limitador ya está trabajando ahí.

---

## 4. Lo que se midió, y lo que se arregló

No declaro calidad: la mido con `fresas/qa_fresas.py`, que aplica las mismas normas que dejó la autopsia del cortometraje.

| Norma | Umbral | Resultado |
|---|---|---|
| Recorrido de cámara (por plano) | ≥ 2,0 % del ancho | mínimo **1,95 % → 2,7 %**; media 6,6 % (16:9) y 24–27 % (9:16) |
| Foco estable | ≤ 0,30 | máximo **0,027** |
| Parpadeo de luz | ≤ 0,02 | máximo **0,0039** |
| Cuadro duplicado | 0 | **0** |
| Contraste del rótulo | ≥ 4,5:1 | mínimo **8,7:1** |
| Negros tapados | +5 pts sobre la placa | **0 excesos** |

**Autopsia final: 4 piezas, 0 defectos.** Informe completo: `salidas/fresas/QA_FRESAS.md`.

### Los cuatro defectos reales que aparecieron (y cómo se cerraron)

1. **`drawtext` mataba el proceso en vertical.** Siete cajas de texto sobre 1080×1920 en una máquina de 1,9 GB: el codificador moría con SIGKILL. Se cambió a rotulado con PIL fotograma a fotograma por tubería (`fresas/rotular.py`). Ahora hay cajas redondeadas, medidas exactas del texto y cero muertes.
2. **Un plano no recorría** (`barra`, 1,95 % vs. 2,0 %). Un plano general mueve menos píxeles que un macro con el mismo gesto. Se cambió el gesto a lateral y se subió la intensidad por plano: **1,95 % → 14,8 %**.
3. **La voz no cabía** en 5 de 7 planos del spot (hasta 1,9× de aceleración = ininteligible). Se reescribió el copy a presupuesto de ~14 caracteres por segundo y se subió el ritmo a +10 %: **7 de 7 caben**.
4. **Las piezas sonaban bajito.** `loudnorm` en una sola pasada adivina: la primera tanda salió a **−16,5, −16,8 y −19,7 LUFS** (medido, no supuesto). Se pasó a two-pass con los valores medidos, se puso un compresor suave antes del normalizador y una segunda pasada de corrección: **−14,5 a −15,5 LUFS**, pico −1,45 dBTP.
5. **Los rótulos verticales caían debajo de la interfaz.** Se midieron las zonas seguras
   publicadas para 2026 (Meta: 14 % arriba, 35 % abajo, 6 % por lado; TikTok: 240 px arriba,
   660 abajo y una columna de iconos desde y=840; Shorts: 288/672/48/192) y la caja de rótulo
   estaba en y≈1344 sobre 1920: justo donde el pie del post la tapa. Ahora la caja se apoya en
   y=826, la marca de agua baja a y=290 y todo se centra en x=500, porque la franja libre no
   está centrada en el cuadro. El QA comprueba la geometría de cada caja, plano por plano.
6. **Falso positivo de «negros tapados»:** el QA comparaba el recorte vertical contra el cuadro entero de la placa y acusaba al grado de tapar negros que ya estaban en la foto. Se corrigió la referencia para que compare **el mismo recorte**: 0 defectos, y la norma sigue viva.

Todo el antes→después está en `fresas/REGISTRO_FRESAS.json`.

---

## 5. Cómo usarlas en los tres sitios

- **Cabecera del sitio (Vercel):** `FRESAS_spot_30s_16x9.mp4`. Si el hero es de fondo, usar `autoplay muted loop playsinline` — el vídeo **se entiende sin sonido** porque todo dato va rotulado.
- **Móvil / redes:** `FRESAS_hero_15s_9x16.mp4` (15 s, gancho + precios) y `FRESAS_teaser_9s_9x16.mp4` (9 s, para Stories y para mandar por WhatsApp).
- **Presentaciones y cotizaciones:** `FRESAS_spot_30s_9x16.mp4` si el cliente lo ve en el teléfono; el 16:9 si es en pantalla.
- **Peso:** 3,3–11 MB por pieza, H.264 con `+faststart` (reproduce mientras descarga). Nada de 4K: no hay plano que lo aguante y sí hay clientes con datos móviles.
- **Precios:** si cambia la lista, re-renderizar. Los precios están en **un solo lugar** de `montar_fresas.py` (la EDL y la tarjeta), no repartidos por el código.

---

## 5bis. La historia: «Que no falte»

Las cuatro piezas de arriba venden. Esta cuenta por qué vale la pena comprar, y se produjo
después, con la misma norma de medición: **62 s, 16:9 y 9:16 por separado** (el vertical no es
un recorte del horizontal: se recompone plano por plano), subtítulo en lugar de caja de precio
y una sola tarjeta al cierre. La tesis va en la última línea y en la tarjeta: *que no falte,
porque la mesa se llena entre todos*.

- `salidas/fresas/FRESAS_historia_60s_16x9.mp4` · 62,1 s · 11,7 MB · −14,8 LUFS · 0 defectos
- `salidas/fresas/FRESAS_historia_60s_9x16.mp4` · 62,1 s · 20,2 MB · −14,8 LUFS · 0 defectos
- Escaleta, decisiones y medidas: `fresas/ESCALETA_HISTORIA.md`

Tres cosas que sólo se pueden hacer en una pieza de marca y no en un anuncio: (1) el primer
plano es un vacío, no un producto; (2) la voz es impersonal, habla de una costumbre del país y
no de la empresa; (3) el precio aparece **una vez**, cuando la historia ya terminó.

---

## 6. Límites, dichos sin adornos

- **Los planos son placas generadas**, no rodaje: no hay cámara en Poás ni manos reales de la empresa. Se animan con paralaje por profundidad (Depth Anything V2) y movimiento de cámara real. Sustituirlas por material propio es cambiar `fresas/plates/*.jpg` y volver a correr los dos scripts — el resto del sistema no se toca.
- **No hay gente hablando a cámara ni testimonios**: no tengo clientes reales ni permiso para inventarlos. Inventar un dueño de soda contento sería exactamente el «se ve falso» que ya nos costó una ronda en el cortometraje.
- **GitHub Pages no se pudo revisar** (no respondió). Si publica otra identidad, hay que decirlo antes de poner estos vídeos ahí.
- **La tarjeta muestra precio base, no el frecuente.** Es deliberado: el frecuente de la pulpa caduca el 31-dic-2026.

---

## Archivos

| Archivo | Qué es |
|---|---|
| `salidas/fresas/FRESAS_hero_15s_9x16.mp4` | pieza A |
| `salidas/fresas/FRESAS_spot_30s_16x9.mp4` | pieza B |
| `salidas/fresas/FRESAS_spot_30s_9x16.mp4` | pieza B vertical |
| `salidas/fresas/FRESAS_teaser_9s_9x16.mp4` | pieza C |
| `salidas/fresas/FRESAS_historia_60s_16x9.mp4` | historia de marca, horizontal |
| `salidas/fresas/FRESAS_historia_60s_9x16.mp4` | historia de marca, vertical |
| `salidas/fresas/QA_FRESAS.md` | medición plano por plano (8 piezas) |
| `fresas/ESCALETA_HISTORIA.md` | escaleta y decisiones de la historia |
| `fresas/MARCA.md` | paleta, tipografía, tono, datos autorizados |
| `fresas/ESCALETA.md` | biblioteca de planos y montajes |
| `fresas/rodar_fresas.py` · `montar_fresas.py` · `rotular.py` · `musica_fresas.py` · `qa_fresas.py` | la fábrica |
| `fresas/REGISTRO_FRESAS.json` | antes → después de cada reparación |
| `salidas/PANEL_VIDEOS.html` | panel de seguimiento: todo lo rodado, medido y con su estado |
| `fresas/GUIONES_20.md` | 20 guiones por formato y plataforma, toma por toma |
| `fresas/guiones20.json` | los mismos 20, en formato legible por la fábrica |
