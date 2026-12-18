# CEREBRO MAESTRO · Taller de vídeo + galería web (ALTURA FILMS / Fresas de Costa Rica)

**Checkpoint v1 · 17–18 de diciembre de 2026.**
Este documento es la memoria completa del sistema, al pie de la letra: qué se construyó, por
qué se decidió cada cosa, qué se rompió y cómo se arregló. Se puede leer de arriba a abajo o
buscar por síntoma. La Parte 7 son las **lecciones numeradas** tal como se escribieron durante
la producción, sin resumir.

> Regla de oro del taller: **nada que no esté comprobado**. Ni testimonios, ni cifras de
> venta, ni precios que la marca no publique, ni «dominio público» sobre material ajeno.

---

## PARTE 0 · Cómo usar este cerebro

| Si quiero… | Ir a |
|---|---|
| Entender el sistema completo en 5 minutos | Parte 1 |
| Saber dónde está cada archivo y qué comando correr | Parte 2 |
| Tocar la galería web (HTML, tokens, vídeo) | Parte 3 |
| Levantar el mismo sistema para otro cliente | Parte 4 + `white_label/` |
| Recordar los datos de la marca Fresas | Parte 5 |
| Saber qué quedó hecho y qué falta | Parte 6 |
| Aprender de los errores ya pagados | Parte 7 (37 lecciones) |
| Encontrar una llave, token o id | Parte 8 + `boveda/` |

---

## PARTE 1 · El sistema en una página

Dos máquinas conectadas:

```
   ┌────────────────────────── TALLER DE VÍDEO ──────────────────────────┐
   │  guion → placas (foto/IA) → rótulos PIL → montaje ffmpeg → auditoría │
   │  → presupuesto (MB) → archivo en Drive → catálogo (fichas)          │
   └──────────────────────────────┬──────────────────────────────────────┘
                                  │  MP4 por formato + póster JPG
   ┌──────────────────────────────▼──────────────────────────────────────┐
   │                       GALERÍA WEB (white label)                     │
   │  marca.json + piezas.json → index.html autocontenido (1,5 MB)       │
   │  parallax 2.5D · visor · descarga · hashtags · SEO · sitemap         │
   └─────────────────────────────────────────────────────────────────────┘
```

**Taller**: 20 guiones, 27 entregas, **96 archivos** en Drive, todas en PASS de auditoría,
−14 LUFS, rótulos dentro de zona segura y contraste medido. Los másters se guardan por
formato (9:16, 16:9, 4:5, 1:1, 2:3) y **nunca se borra un MP4 sin pasar por `archivar.py`**.

**Galería**: un solo `index.html` con los pósters dentro en base64 (sin CDN, sin fuentes
externas, sin llamadas a la red salvo el propio vídeo). Reproduce los MP4 en la página desde
Drive con `<video>` nativo, los descarga con su nombre y tiene tres niveles de respaldo.

**Por qué así**: el cliente quería una vitrina rápida y cinematográfica donde los vídeos se
pudieran ver y bajar sin registro. Copiar 411 MB de másters a un hosting gratuito no era una
opción; Drive sirve los MP4 con `accept-ranges` y CORS abierto, así que el navegador los
reproduce directo. El sitio queda en 1,5 MB y se sube arrastrando un zip.

---

## PARTE 2 · Mapa de archivos y comandos

### Taller (`/home/user/fresas/`)

| Archivo | Qué hace |
|---|---|
| `GUIONES_20.md` | Los 20 guiones con estado, duración y PASS/WARN |
| `CEREBRO_LO_QUE_APRENDIO.md` | Las lecciones 1–37 (Parte 7 de este documento) |
| `montar_fresas.py` | Montaje: bloques de vídeo, overlays, mezcla de voz |
| `rotular.py` | Rótulos y gráficos con PIL (zona segura, contraste, arco, Bezier) |
| `graficos_fresas.py` | Placas, sellos, carrusel, precios (`--sello --carrusel --precios`) |
| `rodar_fresas.py` | Render de tomas |
| `auditar.py` | Mide legibilidad (≥ 4,5 % del alto) y contraste |
| `presupuesto.py` | Peso del taller contra el límite (71/128 MB) |
| `archivar.py` | Sube a Drive y registra; única vía para borrar un MP4 |
| `catalogo.py` | Construye `CATALOGO.md` desde `build/catalogo_fichas.json` |
| `galeria_datos.json` | Marca + 29 destacadas + grupos de archivo (datos de la galería) |
| `galeria_web.py` | Generador de la galería de Fresas (versión con datos de marca dentro) |
| `build/archivo_drive.json` | **96 fichas: nombre → id de Drive, duración medida, MB, formato** |
| `build/catalogo_fichas.json` | 27 fichas de entrega |

### Salidas

| Ruta | Qué hay |
|---|---|
| `salidas/poster/` | 82 pósters JPG (fuente de los thumbs) |
| `salidas/fresas/` | MP4 finales que quedan en el taller (el resto está en Drive) |
| `salidas/web/` | **La galería publicable**: `index.html`, `thumbs/`, `robots.txt`, `sitemap.xml`, `DESPLIEGUE.md`, `ALTURA_FILMS_sitio.zip` |
| `salidas/fresas/CATALOGO.md` | Catálogo de 96 entregas |
| `salidas/fresas/LOTE1_HOJA.jpg` | Hoja de contactos 1764×1510, 27 fotogramas |

### Comandos que se usan de verdad

```bash
# galería
python3 fresas/galeria_web.py                      # regenera salidas/web/
cd salidas/web && zip -r ALTURA_FILMS_sitio.zip index.html robots.txt sitemap.xml thumbs/

# taller
python3 fresas/graficos_fresas.py --precios        # placas de precio
python3 fresas/auditar.py                          # legibilidad / contraste
python3 fresas/presupuesto.py                      # peso del taller
python3 fresas/archivar.py <mp4>                   # subir a Drive y registrar (obligatorio)

# catálogo
python3 fresas/catalogo.py                         # CATALOGO.md desde las fichas
```

### Repositorio

`/home/user/fabrica_ventas/` es la copia versionada (git). El estado del checkpoint es el
commit **`c53daea`** con la galería sirviendo vídeo desde Drive.

---

## PARTE 3 · La galería web por dentro

### Flujo del generador

1. Lee `galeria_datos.json` (marca, 29 destacadas con historia y tags, grupos de archivo).
2. Cruza cada pieza con `build/archivo_drive.json` → id de Drive, duración **medida**, MB.
3. Filtra pósters inservibles (ausentes, o planos: desviación < 20 sobre gris).
4. Genera los thumbs en base64 (destacadas 360 px/q50, archivo 152 px/q44).
5. Arma tarjetas, tiras, `window.__PIEZAS__`, JSON-LD, `robots.txt`, `sitemap.xml`.
6. Escribe `salidas/web/index.html` (~1,5 MB) y `thumbs/`.

### Decisiones que no se pueden deshacer sin romper algo

- **El índice de piezas va en su propio `<script>` al final del documento.** Si se inyecta
  como token dentro de la plantilla, pisa el `window.__PIEZAS__` que lee el visor y el visor
  abre en blanco.
- **El póster no se duplica en el JSON del visor**: se toma del `<img>` de la tarjeta. Duplicar
  el base64 costaba 1,5 MB.
- **La duración es la medida (`dur`), no la del nombre.** `FRESAS_d04_30s` dura 26,4 s.
- **El respaldo de vídeo escucha `error` en el `<video>`, nunca con captura en el `<source>`.**
  Con captura, el primer source que falla tira abajo el reproductor bueno. Además hay un
  temporizador de 9 s: si no llegó nada, póster + botón «Reproducir aquí» (iframe de Drive).
- **Los pósters planos se descartan.** Pasó con `razon05–10` y `nos43–45`: el rótulo se dibujó
  a 10 px y quedaban cuadros casi vacíos. Hoy la galería tiene 81 piezas, no 91.
- **Buscador sin tildes**: «poas» encuentra «Poás» normalizando NFD y quitando diacríticos.

### Cómo se sirve el vídeo

```
<video controls playsinline preload="metadata" poster="data:image/jpeg;base64,…">
  <source src="videos/<archivo>.mp4" type="video/mp4">          ← si algún día se suben
  <source src="https://drive.usercontent.google.com/download?id=<ID>&export=download">
</video>
```

Verificado con `curl` sobre piezas al azar:

```
206 · video/mp4
accept-ranges: bytes
access-control-allow-origin: *
content-disposition: attachment; filename="FRESAS_d03_23s_9x16.mp4"
```

Eso da tres cosas gratis: **reproducción** (media elements ignoran `content-disposition`),
**seeking** (rangos) y **descarga con el nombre correcto**.

### La plantilla y sus tokens

`galeria_web.py` tiene una constante `PLANTILLA` de ~41 KB con **18 tokens** de estructura
(`__CARDS__`, `__TIRAS__`, `__PIEZAS__`, `__JSONLD__`, `__N__`, `__TOTAL__`, `__REST__`,
`__HEROP__`, `__FICHA__`, `__CARPETA__`, `__HASHTAGS__`, `{f916}`…). La versión white label
(`checkpoint_v1/white_label/plantilla.html`) reemplaza además **50 tokens de marca** `{{ASI}}`.

### Paleta y medidas

| Token | Valor Fresas | Uso |
|---|---|---|
| `--verde2` | `#0B1512` | Fondo |
| `--verde` | `#173F30` | Bloque de contraste |
| `--crema` | `#FFFAF3` | Texto |
| `--miel` | `#F4D786` | Acento, botones |
| `--rojo` | `#BD2D42` | Segunda línea del título |
| `--gris` | `#9AA79F` | Texto secundario |

Breakpoints: 860 px (manifiesto a una columna), 760 px (menú oculto, marca sin partir, tarjetas
a 4:5). Sin desborde horizontal a 390 px.

---

## PARTE 4 · White label

El sistema completo en `checkpoint_v1/white_label/`: `galeria_web.py` (no sabe de ninguna
marca), `plantilla.html` (tokens), `config/marca.json`, `datos/piezas.json`,
`FORMULARIO_DATOS.md`, `PASO_A_PASO.md`, `README.md` y pósters de ejemplo.

```bash
python3 galeria_web.py --config config/cliente.json --piezas datos/cliente.json --salida sitio_cliente/
```

**Qué cambia por cliente**: nombre, claim, sector, descripción, keywords, dominio, locale,
7 colores, logo SVG, favicon, lugar, WhatsApp, carpeta de descargas, legal, 15 textos,
hashtags y el catálogo de piezas.
**Qué NO cambia**: el motor (parallax, visor, filtros, SEO, respaldos), las reglas de
honestidad y el formato del JSON.

Probado de punta a punta con una marca inventada («ESTUDIO EJEMPLO», café de altura, paleta
distinta): genera 0,15 MB con 4 piezas, sin errores de consola, visor y filtros funcionando.

---

## PARTE 5 · Datos de la marca Fresas (referencia)

- **Marca de la galería**: ALTURA FILMS · «cine de origen» · `alturafilms.cr` (dominio supuesto)
- **Negocio**: Fresas de Costa Rica · Poás de Alajuela · invernaderos a ~1.200 msnm
- **Productos y precios** (los únicos que existen):
  - pack 5 kg ₡14.500 (frecuente ₡13.500)
  - pulpa 5 kg ₡13.000
  - mermelada 2 kg ₡7.800 (frecuente ₡7.200)
  - ≈35 vasos de 14 oz por pack ⇒ **₡414 el vaso**
- **Logística**: mínimo 5 kg en Poás / 10 kg en el resto. Tarifa plana por zona:
  Poás ₡0 · cercana ₡2.500 · Valle Central ₡4.500 · Bagaces ₡8.500 · Liberia ₡9.500
- **Contacto**: WhatsApp **6065 1612** (`https://wa.me/50660651612`)
- **Legal**: precios base + IVA · factura electrónica
- **Carpeta de Drive (pública, lector)**: `1go093nIMe2b3dhvBCFtZiS0g6aCKq13r` → 105 archivos
  (96 de catálogo + 9 de soporte)

---

## PARTE 6 · Estado del checkpoint

### Cerrado y verificado

- **27 entregas**, **96 archivos** en Drive, **27 PASS · 0 WARN · 0 FAIL**, −14 LUFS.
- Taller en **71 MB / 128 MB (56 %, verde)** tras borrar 128 intermedios con control.
- Catálogo de 96 piezas + hoja de contactos de 27 fotogramas.
- **Galería publicable**: 81 piezas (29 destacadas + 52 de archivo), 1,54 MB, vídeo
  reproduciéndose desde Drive, descarga con nombre, SEO completo.
- White label probado con marca inventada.
- Repo `fabrica_ventas` en `c53daea`.

### Pendiente (con nombre y apellido)

1. **9 carteles con rótulo diminuto** (`razon05–10`, `nos43–45`): hay que re-renderizarlos con
   el cuerpo de letra correcto y volver a subirlos. Están fuera de la galería a propósito.
2. **Publicar**: la galería está lista en `salidas/web/` pero no subida. El zip se arrastra en
   Netlify/Cloudflare; Vercel necesita desactivar *Deployment Protection*.
3. **`videos/` vacío**: los MP4 viven en Drive. Si el tráfico crece o Google limita, bajarlos
   (82 archivos, ~411 MB) y publicarlos con el sitio; el HTML ya los prefiere.
4. **Dominio `alturafilms.cr`**: supuesto, hay que comprarlo y actualizar `canonical`, `og:url`
   y `sitemap.xml`.
5. **Lote siguiente (guiones 21–31)**: «Que no falte» y la serie RAZÓN están producidas; falta
   decidir si se ruedan las piezas nuevas del guion 21 en adelante.

---

## PARTE 8 · Bóveda: dónde viven las llaves

**Nada se borró.** Las credenciales y los identificadores están consolidados en
`checkpoint_v1/boveda/` con su índice en `INVENTARIO_SECRETOS.md` y sus hashes en
`boveda/manifiesto_sha256.txt`.

Reglas de la bóveda:

1. La bóveda **no se publica, no se sube y no se comparte**. Vive solo en este equipo.
2. Las credenciales de terceros (Supabase, Cloudflare, Kaggle, GitHub, NVIDIA) son de **otros
   proyectos** del mismo workspace: se guardan por pedido explícito, no se usan acá.
3. Los **ids de Drive de las 96 piezas** viven en `fresas/build/archivo_drive.json` y hay copia
   en `boveda/fresas/`. Son la única forma de que el visor reproduzca: no se tocan.
4. Si se rota una llave, se actualiza el archivo original **y** su copia en la bóveda, y se
   regenera `manifiesto_sha256.txt`.

---

# PARTE 7 · LAS 37 LECCIONES (texto original, sin resumir)

# Lo que el cerebro del taller aprendió a escribir para Fresas de Costa Rica

No es una lista de buenas intenciones: es lo que salió de medir 18 piezas terminadas, de romper
el proceso siete veces y de corregir sobre el archivo, no sobre la idea. Cada regla de aquí
tiene un número o un defecto detrás.

---

## 1. La evidencia que tenemos

| Qué se midió | Dato |
|---|---|
| Piezas terminadas y auditadas | 18 (8 de la primera ronda + 10 de la serie RAZÓN) |
| Defectos abiertos | **0** (recorrido ≥ 2 %, contraste ≥ 4,5:1, audio −14 LUFS, pico ≤ −1 dBTP, zona segura 2026) |
| Guiones escritos en cartera | 31 → **61** con esta entrega |
| Veces que el proceso se rompió | 9 (ver §3) |
| Correcciones hechas sobre el archivo final | 27 |

Escribir para esta marca no es escribir bonito: es escribir algo que **sobreviva a la medición**.
Un rótulo precioso que cae debajo de los botones de TikTok es un rótulo que no existe.

---

## 2. Diez reglas de escritura que ahora se aplican solas

### 2.1 La objeción primero, el producto después

La primera ronda escribía desde la marca: «Fresa congelada de primera calidad».
Eso no lo busca nadie. La serie RAZÓN se escribe desde la boca del cliente:

> *Antes:* «Conozca nuestra pulpa 100 % natural».
> *Ahora:* «¿Cuánto tiempo pierdo limpiando?» → **LLEGA LISTA**.

Cada pieza arranca con la frase que la persona diría en voz alta si estuviera incómoda. La marca
contesta con un hecho. Nunca con un adjetivo.

### 2.2 La aritmética va en pantalla, completa

₡14.500 ÷ 35 = ₡414. Si el número aparece sin la cuenta, es una promesa; con la cuenta, es un
dato. Se aprendió mirando el comentario típico de la primera ronda («¿y eso cuánto es por vaso?»):
la gente no desconfía del precio, desconfía del cálculo escondido.

### 2.3 Precio base + IVA, siempre, incluso cuando duele

El sitio lo dice y el vídeo lo repite aunque alarga la frase. La tentación de decir «₡414» a
secas se rechazó: es exactamente el tipo de mentira pequeña que arruina la atención humana.
En pantalla va «₡414 · base, más IVA» en 29 px, dos líneas como máximo.

### 2.4 «Sin checkout» es un argumento de venta, no una aclaración

Al principio se escribía como nota legal al final. Ahora es titular: **SIN / CHECKOUT**. En un
país donde pedir por WhatsApp es lo normal y llenar un formulario es sospechoso, decir que no hay
carrito es decir «aquí te contesta una persona». La ficha 09 de la serie existe solo para eso.

### 2.5 Dos voces, una pregunta y una respuesta

Cliente (mujer, es-CR) pregunta; marca (hombre, es-CR) contesta con una frase que **cabe en el
tiempo del plano**. Ese diálogo se escribió primero como texto y después se ajustó al presupuesto
de voz (≈14 caracteres por segundo). Regla de oro: si no cabe, se reescribe; **nunca se acelera
más del 15 %** —la voz acelerada se oye como anuncio de feria.

### 2.6 El gancho no puede depender del sonido

El 80 % de las reproducciones empieza en silencio. Todo lo que sostiene la pieza —pregunta,
titular, dato, teléfono— está escrito en pantalla. La voz acompaña; no carga.

### 2.7 Un solo dato por pieza

La primera ronda metía precio, rendimiento, envío y factura en el mismo cierre. Nadie retiene
cuatro datos. La serie RAZÓN dejó **un** dato por pieza y una cola de contacto fija
(WhatsApp, sitio, base + IVA). La consecuencia: se pueden ver las diez seguidas sin cansancio.

### 2.8 El cierre es precio + WhatsApp, no logotipo

> *Antes:* tarjeta con logo, «síganos», y el número en 24 px.
> *Ahora:* número en 240 px dentro del cierre, teléfono en 92 px, y una línea que dice cómo se
> pide. El número es el protagonista; la marca es el marco.

### 2.9 Escribir para el pulgar, no para el ojo

Frases de 5-8 palabras, titulares de dos líneas máximo, mayúsculas solo en la primera. En 1080 px
de ancho, 760 px útiles: cualquier línea de más de 24 caracteres se parte y deja de leerse.

### 2.10 Lo que no está en el sitio, no se escribe

Ni años de trayectoria, ni clientes con nombre, ni «el más fresco del país», ni horarios de
atención que nadie confirmó. Se descartaron 41 frases por eso. La marca gana más callando un
dato que inventándolo.

---

## 3. Lo que aprendimos rompiéndonos (los nueve errores)

| # | Error | Qué enseñó sobre escribir |
|---|---|---|
| 1 | 13 rótulos fuera de zona segura (caja hasta x=880) | La columna de botones de TikTok vive en x ≥ 780 desde y = 840. **El texto termina en 760.** Se escribe para 760 px, no para 1080. |
| 2 | «Negros tapados» en 5 carteles | El QA comparaba contra el plano equivocado. Moraleja: **el criterio se escribe antes que la pieza**; si el criterio está mal, la pieza buena parece mala. |
| 3 | `₡` salía como cajón «?» | FreeSans no trae el colón. Ahora hay fuente alternativa por glifo. Moraleja: **verificar el alfabeto antes de escribir el titular** — el símbolo de la moneda es el carácter más importante de esta marca. |
| 4 | 7 cajas de texto en 1080×1920 mataron el proceso | Menos capas, menos cajas, menos adornos. La economía visual también es economía de máquina. |
| 5 | Dos pasadas de *loudness* mal hechas (−19,7 LUFS) | El audio «bajito» no se arregla escribiendo más fuerte: se arregla midiendo. −14 LUFS integrado, pico ≤ −1. |
| 6 | Subtítulos un plano tarde en la historia | La EDL se arma contando fotogramas. El ritmo se escribe con números, no con sensaciones. |
| 7 | Plano de barra con 1,95 % de recorrido | Norma propia: **≥ 2 % de recorrido**. Un plano quieto se percibe como error de montaje. |
| 8 | Comparar el cartel con el plano rodado para medir negros | Referencia válida = el mismo plano sin gráficos. Se generaliza: **una medición sin referencia válida es ruido.** |
| 9 | Pieza 36 salió con el titular invisible (crema sobre crema) y el teléfono oscuro sobre foto oscura | El color del texto no se elige por el diseño, se elige por **luminancia de la franja donde cae**. Ahora el bloque de contacto mide la foto y el número pasa a miel si el acento no contrasta. Se detectó mirando la hoja de contacto, no el QA: **el QA mide contraste del rótulo, no legibilidad del dato** — hay que verlo. |
| 10 | El taller llegó a 233 MB y 21 archivos no se guardaron | El espacio es parte del guion: si la pieza no cabe en el presupuesto, no existe. Ahora hay `fresas/presupuesto.py` y regla de archivo en Drive. |

---

### 2.11 El color se decide por luz, no por gusto

Un cartel de fondo claro (crema) pide tinta; uno oscuro pide crema. Y si el acento de la marca
no contrasta con la foto que hay debajo, el número va en miel. Eso ahora está en el código
(`col_foto` y `col_tel`), no en el ojo del que miró.

## 4. Lo que aprendimos del público costarricense (y se nota en cómo escribimos)

1. **Aquí se pide por WhatsApp.** El canal no es un detalle de producción: es la llamada a la
   acción. Por eso el número va grande y no un botón.
2. **La factura electrónica es confianza, no burocracia.** Decirla sube el estatus de la marca:
   «esto es un negocio, no un chat de vecina».
3. **«Mae», «vos», «ñor»** funcionan en boca de personaje, nunca en boca de marca. La marca habla
   claro y neutro; el cliente habla como la gente.
4. **El precio se respeta.** En un mercado donde la fresa sube y baja, decir base + IVA y explicar
   la cuenta es más seductor que un precio redondo falso.
5. **La neblina de Poás es imagen, no eslogan.** Sirve como plano, como metáfora y como prueba de
   origen. No se escribe «frescura de montaña»: se muestra la niebla y se dice el nombre del lugar.
6. **La soda, la barra y el congelador son escenografía nacional.** Escribir para esos espacios
   (en vez de cocinas de revista) hace que la marca se sienta de aquí.

---

## 5. Las cinco cosas que todavía no sabemos

1. Si la serie cartel (8 s, una objeción) retiene mejor que el formato historia (62 s) **en frío**.
   Falta medir retención real en la plataforma, no solo el QA técnico.
2. Si el cierre a 2,0 s es suficiente para que alguien anote un número, o hay que subir a 2,6 s.
3. Si conviene decir «Poás» en el primer segundo de cada pieza o reservarlo para el final.
4. Si la voz de marca debe ser hombre o mujer de forma consistente, o alternar por audiencia.
5. Cuántas piezas soporta la marca por semana sin que el feed la lea como publicidad.

Estas cinco se convierten en experimentos cuando haya plataforma conectada; hoy se escriben como
hipótesis, no como verdad.

---

## 6. La lista de chequeo que ahora se aplica antes de escribir una línea

1. ¿Cuál es la objeción literal del cliente? (Escribirla como se diría en voz alta.)
2. ¿Cuál es el **único** dato que la contesta? ¿Está en el sitio?
3. ¿Cabe la respuesta en el tiempo del plano con voz a ritmo normal?
4. ¿Todo se entiende sin sonido?
5. ¿El texto cabe en 760 px en dos líneas?
6. ¿Los números llevan su cuenta al lado?
7. ¿Dice «base, más IVA» donde toca?
8. ¿El cierre tiene número, canal y cómo se pide?
9. ¿Hay algún adjetivo que se pueda cambiar por un hecho?
10. ¿Hay algo que no esté en el sitio? Entonces se borra.
11. ¿La pieza se sostiene sola si se ve sin las otras nueve?
12. ¿Cabe en el presupuesto de espacio y de máquina? (Sí: 2,4-3,5 MB por pieza de 8 s.)


---

## Lección 11 · La caché de profundidad vive en `/tmp`, no en el taller
`cortometraje/profundidad.py` guardaba un `.npy` de **3,7 MB por placa** dentro de
`cortometraje/profundidad/`. Cada tanda de rodaje lo repoblaba y el taller se iba a
**133 MB** (techo 128) sin que ningún registro lo avisara: parecía «un demonio», y era el
propio `rodar_fresas.py` escribiendo su caché. Ahora va a `/tmp/fresas_profundidad/`.
*Regla:* todo lo que sea caché se escribe fuera del taller; dentro solo quedan entregables.

## Lección 12 · Si se borra el MP4, la pieza desaparece del panel
`panel.py` montaba la ficha solo si el archivo existía en disco. Al archivar en Drive y borrar
para liberar espacio, **35, 38 y 41 se cayeron de la vitrina** (30 → 27 piezas) aunque sus
datos seguían en `archivo_drive.json`. Ahora la ficha se crea desde `montaje.json` sin exigir
el MP4, y las archivadas salen con su póster y su enlace de Drive.
*Regla:* el registro manda sobre el archivo; borrar un intermedio no puede borrar una pieza.

## Lección 13 · Los formatos de feed se montan, no se recortan del máster
El pipeline solo sabía 9:16 y 16:9. Para 1:1 y 4:5 se añadieron tres cosas: `crop` centrado
desde el máster 720p (`720×720` y `576×720`), `ZONA` propia en `rotular.py` (margen del 8 %,
sin barra de iconos) y una tarjeta de cierre nueva (`tarjeta_feed`) con todo por fracción del
alto — la primera versión dejaba el 40 % inferior vacío y parecía un banner sin terminar.
*Regla:* cada formato tiene su zona segura y su tarjeta; el texto nunca se hereda de otro
encuadre. Y el QA de la casa **todavía no mide 1:1 ni 4:5**: ahí se comprueba la geometría
(`*_rotulos.json` contra `ZONA`) y se mira a ojo.


---

## Lección 14 · Las puertas de calidad que no teníamos (investigación 18-dic-2026)
Buscando en GitHub aparecieron tres pipelines que publican a diario y que codifican lo que a
este taller le faltaba. Se adoptaron **todas** en `fresas/auditar.py`:

| De dónde | Puerta | Qué caza |
|---|---|---|
| `DangTruong96/shorts-qc` | probe con aspect obligatorio | una pieza exportada al formato equivocado |
| | banda de loudness | piezas 1,5 dB abajo («suena bajito») |
| | **dead-air** (silencio > 2,5 s) | el hueco de música que tenían los POV |
| | borde casi-blanco (15 % exterior) | bordes quemados que se ven sucios |
| `kajisho5/ffmpeg-skill` | suelo de legibilidad **4,5 % del alto** | subtítulos de 56 px en 1080×1920 (2,9 %) |
| | negro / congelado / destello | planos muertos y fades mal puestos |
| `skeptical-agency/shorts-factory` | safezone del pulgar | el gancho que no se ve en la rejilla |
| `jasoncookdesign/video-pipeline` | QC de zona contra polígono, no intuición | rótulos en la interfaz de la app |
| **de la casa** | **contraste medido sobre el píxel** | crema sobre crema (pieza 36) y números ilegibles |

Resultado de la primera pasada honesta: **19 piezas, 19 PASS**, y tres defectos reales que el
QA viejo no veía (abajo).

## Lección 15 · La música no cubría la pieza
`musica.wav` medía **12,5 s** y se reutilizaba en piezas de 18,7 y de 26,8 s: la cola quedaba
muda. En la versión larga eran **4,3 s de silencio** entre 14,0 y 18,3 s, justo donde va el
cierre. Lo cazó la puerta de dead-air, no el oído. Ahora `montar_fresas.py` mide la pista y
**la regenera si es más corta que la pieza**.

## Lección 16 · `alimiter` con `level=true` sube la señal (y el lazo de ganancia no se rinde)
Dos fallos encadenados en el mismo sitio:
1. Con la música continua, el pico quedaba pegado al techo y el lazo de normalización hacía
   `g = min(falta, margen)`: con margen negativo **se rendía** y la pieza salía a −15,5 LUFS.
   Ahora, si el pico bloquea la ganancia, se **comprime y se limita** en vez de renunciar.
2. `alimiter` trae `level=true` por defecto, que **compensa el nivel y sube todo**: la
   corrección dejó las piezas a −11,6 LUFS con true peak +1,1 dBTP. Ahora va `level=false`.
   *Regla:* al limitar, `level=false`; y el pico se mide **en el MP4 ya codificado**, porque
   el AAC y los picos inter-muestra suben lo que el WAV daba por bueno.

## Lección 17 · El contraste se mide, no se declara
`_dibujar_sub` pintaba un velo fijo al 132/255. Sobre el macro de fresa escarchada eso daba
**1,96:1** (mínimo legible 3:1) y el gancho no se leía. Ahora el velo se calcula con la
**luminancia media de la franja** y el tamaño mínimo sube al 4,5 % del alto (86 px en 1080×1920,
antes 56). El auditor mide el cociente WCAG sobre el fotograma real: hoy las 19 piezas están
entre **9:1 y 19:1**.


---

## Lección 18 · Una puerta que nunca ha fallado no es una puerta
`fresas/prueba_auditor.py` rompe a propósito **tres piezas** (silencio en medio, 9:16 con
nombre de 1:1, audio +8 dB) y exige que el auditor las cace **y devuelva código 1**.
Resultado hoy:

```
✓ prueba_silencio_9x16: FAIL detectado · «silencio de 6.5 s entre 4.5 y 11.0»
✓ prueba_aspecto_1x1:   FAIL detectado · «resolución 1080x1920 ≠ 1080x1080»
✓ prueba_pico_9x16:     FAIL detectado · «pico 6.69 dBTP»
✓ código de salida 1 · PRUEBA DEL AUDITOR: PASA
```
*Regla:* cada vez que se añada una puerta, se añade su defecto de prueba. Si la prueba no
falla cuando debe, la puerta es decoración.

## Lección 19 · Real-ESRGAN en CPU: sirve para placas, no para vídeo
Probado con `RealESR_Gx4_fp16.onnx` (2,4 MB, Hugging Face `Zakyrie/best-image-upscale-models`,
BSD-3-Clause) en `onnxruntime` con `CPUExecutionProvider`:

| | Dato medido |
|---|---|
| Tesela 512² → 2048² | **8,9 s** |
| Nitidez a 2048² (varianza del laplaciano) | Lanczos **2,5** · Real-ESRGAN **21,8** |
| Placa completa a 2× (2160×2700, 30 teselas) | **67 s** · 0,68 MB |
| Costuras | ninguna visible; con fundido lineal en el solape |

**Dos trampas de esta máquina:**
1. **Memoria**: con teselas de 512 el proceso moría (exit 137) a la segunda tesela — hay
   ~945 MB libres y una salida 2048² float32 pide ~50 MB con la arena de onnxruntime
   creciendo. Solución: tesela de **256**, `enable_cpu_mem_arena=False` y lienzo final
   directo (nunca un lienzo 4× de 4320×5400, que son 70 MB).
2. **`level=true` otra vez**: el upscaler no lleva limitador, pero la lección 16 aplica al
   revisar el resultado: lo que se mide es el archivo final, no el intermedio.

**Veredicto de uso:** SÍ para placas, pósters y miniaturas (1 minuto por imagen). **NO** para
vídeo: 445 fotogramas × 30 teselas ≈ 8 horas por pieza de 18 s. El máster se queda en 720p
y no se inventa un 1080p que no existe.


---

## Lección 20 · El bloque de contacto también se mide (y el rectángulo no es el texto)
La geometría que iba al auditor solo tenía la **caja del titular**. El dato y el teléfono se
apoyan en la foto y nadie los medía: en la 43 el número caía sobre una zona clara y a ojo se
perdía. Ahora `carteles.geometria()` exporta **dos cajas** —titular y contacto— y el auditor
mide contraste en las dos (hoy: titular 14–19:1, contacto 13,4–19:1).

Dos cosas que salieron de ahí:
1. **`col_tel` estaba sesgado**: si el acento no contrastaba, caía siempre en MIEL, y sobre
   foto clara el miel es invisible. Ahora elige, entre miel, crema y tinta, **el que más
   contraste da** contra la luminancia medida de la franja.
2. **El rectángulo que se mide no es el texto**: la primera estimación del bloque de contacto
   (`+122 px`) se salía 44 px por debajo de la zona segura y el auditor marcó «fuera de zona».
   El texto acababa en y≈1240, dentro. *Regla:* el rectángulo se calcula con el tamaño real
   de la fuente, no a ojo; y el pie de contacto no está sujeto al suelo de legibilidad del
   4,5 % (ese suelo es para rótulos y datos).


---

## Lección 21 · El pico que mide el auditor no es el pico que limita el limitador
Las dos piezas de 15 s del bloque D salieron **−0,86 y −0,81 dBTP**, por encima del techo de
plataforma (−1,0) que marca `auditar.py`, aunque `ajustar_mp4()` las daba por buenas. La
causa no era el mezclador: `alimiter=limit` limita el **pico de muestra**, y el AAC genera
picos **inter-muestra** que suben hasta 1,5 dB por encima. El margen que había (1,0 dB)
más el redondeo del codificador dejaba el archivo final por encima del techo.

**Arreglo:** margen de **2,0 dB** entre el techo y el limitador (`lim = 10**((tp_max-2)/20)`)
y **5 vueltas** de lazo en vez de 3. Las dos piezas quedaron en −1,81 dBTP (medido en el MP4,
no en el wav) sin perder loudness: −14,17 y −14,15 LUFS.

**Regla que queda:** si el número que mide el auditor y el que controla el proceso no son el
mismo número, la pieza puede pasar el proceso y fallar la puerta. El lazo se cierra siempre
sobre el archivo codificado.

## Lección 22 · El rótulo se escribe para el hueco (y el 4,5 % va sobre la tinta)
El rótulo «TRES INGREDIENTES» forzaba al rotulador a bajar a **83 px = 4,3 %** del alto y el
auditor lo marcaba en las dos primeras vueltas. No era un fallo del rotulador: en 9:16 con
zona segura de 760 px, a cuerpo completo solo caben **~7 letras por línea** («INGREDIENTES»
son 8,3 em y no entra de ninguna manera).

1. **Se cambia la copia, no el suelo.** Ahora dice `FRESA / LECHE / HIELO`: tres palabras
   cortas, más concretas que la palabra larga, y entra a 99 px (5,2 %).
2. **El suelo de 4,5 % se mide sobre la tinta**, no sobre el cuerpo de fuente: «Ág» mide
   ~1,16 em, las mayúsculas ~0,72 em. Poniendo el cuerpo a 0,045·H la tinta salía a 4,3 % y
   la puerta —con razón— pitaba. El cuerpo mínimo del subtítulo pasa a **0,052·H** (99 px en
   1080×1920) y el rótulo se escribe sabiendo cuántas letras caben.
3. **Corte de línea a mano:** `rotular.partir()` ahora respeta el `\n` además del `·`, para
   poder partir «CUCHARADAS / POR VASO» sin que el envoltorio deje un «3» huérfano solo.

**Herramienta nueva:** `fresas/hoja_qa.py` saca la hoja de contacto de la tanda tomando los
fotogramas de **la mitad de cada rótulo declarado** (no al azar): es la imagen donde se juzga
el contraste real sobre la foto, y es lo que se mira antes de subir nada.

---

## Lección 23 · Un vídeo que no dice cómo se pide está a medias
Las piezas de la serie salían con el titular y el precio, pero **el teléfono vivía solo en el
pie del post**, y el pie del post no lo abre casi nadie. Las de 15 s (bloque D) ahora llevan
un **pie de contacto dentro del cuadro**: `PEDIDOS: WHATSAPP 6065 1612`, a 40 px, debajo del
último rótulo, con velo medido y dentro de la misma zona segura.

Cómo se hizo, por si vuelve a hacer falta:
1. **El pie se maqueta ANTES que el rótulo grande**, porque su altura decide cuánto sitio
   queda. La primera versión lo colgó debajo y el bloque completo se salió por arriba
   (rect y0=270 < zona 290): el auditor lo marcó en las piezas 48 y 50. Ahora el grupo se
   sube y, si no cabe, el rótulo baja de cuerpo solo.
2. **Se exporta como caja aparte con `pie=True`**, igual que el contacto de los carteles: se
   mide su contraste (17,4-18,9:1) y no se le exige el suelo de 4,5 %, que es para rótulos
   grandes.

## Lección 24 · La media de la franja no es lo que hay detrás de las letras
En la pieza 51 el dato salió en tinta sobre pulpa oscura: **ilegible, y con PASS del auditor**
porque el dato no estaba declarado en la geometría. La causa: el color se elegía por la
**media** de la franja, y esa franja mezclaba una bolsa blanca con pulpa negra — media clara,
texto oscuro, fondo oscuro.

1. **Percentil 75, no media.** Se mide la parte clara que de verdad va a quedar detrás de las
   letras; si pasa de 70 se pone un **velo oscuro medido** (alfa calculado, no fijo) y se
   escribe siempre en crema. Aplicado al dato y a la pregunta.
2. **La pregunta y el dato ahora se declaran y se miden** (`pulpa · pregunta` 17,5:1,
   `pulpa · dato` 17,9:1). Es la lección 20 por tercera vez: lo que no se declara, no se mide,
   y lo que no se mide acaba saliendo mal en la hoja de contacto.
3. **El hueco de 6 px entre las dos barras del titular** dejaba ver la foto: sobre una bolsa
   blanca se leía como una línea brillante partiendo el cartel. El ritmo de dos barras se
   queda; el hueco se cierra con el mismo color.

**Regla:** cuando el color se elige midiendo, se mide **donde va la letra**, no el promedio de
la zona. Y toda caja que lleve texto se declara en la geometría, aunque sea letra pequeña.

---

## Lección 25 · Los carteles no cerraban el lazo de sonido (y se quedaban 2,5 dB bajos)
Las piezas 54 y 55 salieron a **−16,7 y −16,6 LUFS**: fuera de la banda de plataforma
(−15,5 a −13,0) y con FAIL del auditor. El montaje sí cerraba el lazo sobre el MP4
(`ajustar_mp4`), pero **`carteles.py` se quedaba en `normalizar()`**, que trabaja sobre el wav
y se queda corta cuando la voz entra tarde sobre la música.

**Arreglo:** `carteles.montar()` termina con `ajustar_mp4(final)`, igual que los montajes: se
mide el archivo codificado y se corrige con `-c:v copy`. Las dos piezas quedaron en −14,26 y
−14,18 LUFS sin volver a renderizar imagen.

**Regla:** cualquier camino que produzca un MP4 termina en el mismo lazo cerrado. Si hay dos
caminos (cartel y montaje), el lazo se comparte, no se copia.

---

## Lección 26 · El formato se elige en el NOMBRE del archivo (o el auditor mide con la regla equivocada)
Al abrir los cinco formatos, tres piezas horizontales dieron **FAIL de contraste** con «caja
fuera de cuadro». No era la pieza: `auditar.geo_de()` buscaba la geometría por **subcadena**
y «FRESAS_d47_15s_16x9» caía en la geometría del 9:16 — el pie de contacto se medía con
coordenadas de 1920 de alto en un cuadro de 720. Un FAIL falso es tan caro como un PASS falso:
las dos veces se para la línea por nada.

**Arreglo:** la geometría se elige por **formato**, no por subcadena (`<clave>_<formato>_rotulos.json`,
y en los carteles `cartelNN` para el horizontal / `cartelNN_v` para el vertical).

## Lección 27 · Un recorte que no se aplicó = ruido a 33 Mb/s
El 2:3 se montó sin el recorte nuevo (`_corte` se quedó en la rama 16:9) y salieron 32 MB de
**ruido** en vez de 4 MB de vídeo: PIL leía los bytes de un fotograma de otro tamaño. Dos
cosas quedan:
1. **Guarda en `quemar()`**: si el clip de entrada no mide lo que pide el formato, se aborta
   con un mensaje claro. Treinta segundos de comprobación ahorran veinte minutos de basura.
2. **Los parches se verifican**: cuando un `str.replace` no encuentra su ancla no falla —
   calla. Ahora cada parche de este taller lleva `assert s != antes` y `py_compile`. Tres
   veces hoy el parche «entró» sin entrar.

## Lección 28 · Un rótulo VACÍO es un rótulo: el plano de apertura no se maqueta
El institucional de 90 s abre con un plano a negro sin texto. `rotular.quemar` pasó la cadena
vacía a `_maquetar`, `partir("")` devolvió una lista vacía y `max()` reventó con
`ValueError: max() iterable argument is empty` — a los dos minutos de render, cuando ya había
gastado el montaje entero. **Arreglo:** un rótulo vacío se maqueta a `None`, no se dibuja, y
la geometría lo omite (`if maquetas[i]`). Cualquier lista de bloques puede traer un respiro
mudo: el rotulador tiene que aceptarlo, no suponer que todos los bloques hablan.

## Lección 29 · El mismo rótulo no vuelve a entrar por segundo intento (y está bien)
Los tres WARN de cuerpo (79 px = 4,1 %, 71 px = 3,7 %, 83 px = 4,3 %) se re-parchearon
partiendo el texto en tres líneas y **volvieron exactamente iguales**: el autoajuste del
rotulador ya había agotado el sitio de la zona segura. La conclusión que queda escrita:
**partir el texto no sube el cuerpo**. Para subirlo hay que cambiar el guion (menos texto) o
el formato de la pieza; el número no se negocia con un `replace`.

## Lección 30 · La zona segura del 9:16 NO está centrada en el cuadro
`ZONA["9x16"]` va de x=120 a x=880 (el raíl de iconos corre la caja 40 px a la izquierda del
centro geométrico 540). El sello se maquetó centrado en `W//2` y el auditor lo cazó al primer
render: `rótulo fuera de zona segura [160, 462, 920, 733]`. **Regla:** el centro de la caja es
`(zona.left + zona.right) // 2`, nunca `ancho // 2`. Vale para todo lo que se componga a mano,
no solo para lo que pasa por `_maquetar`.

## Lección 31 · El interletraje cuenta en la medición, no solo en el dibujo
El titular del cierre en 16:9 se dio por bueno a 55 px y salió **cortado** contra el borde: la
medición era con `textlength()` y el dibujo con +6 % de tracking. Cuando `fit` y `draw` no
usan el mismo ancho, el que manda es el que se ve. **Arreglo:** `_fit(..., track=)` suma el
interletraje a la medida antes de aceptar el cuerpo.

## Lección 32 · Un cierre de marca no se estira: se compone por formato
El primer intento escaló el sello del 1:1 a los cinco formatos y el resultado fue malo por los
dos lados: en 9:16 el titular quedaba al 3,4 % del alto (el auditor avisó, y tenía razón) y en
16:9 quedaban dos franjas muertas. Lo que sí funciona:
1. **Horizontal**: medallón a la izquierda, tipo a la derecha (lockup), no centrado.
2. **Vertical con la banda de 550 px de Stories**: no cabe un cierre completo con tipo
   legible. Ahí el sello va sin arco, el nombre en **dos líneas** y **sin pie de contacto**:
   el número va en el post, no en el vídeo. Decidirlo es dirección de arte, no un `if` de
   último minuto.
3. El arco del medallón solo se dibuja si el radio da para leerlo (R ≥ 150 px); por debajo es
   una mancha y se quita.

## Lección 33 · `registrar.py --prune` no es un catálogo
Podar el registro de las piezas ya archivadas deja `montaje.json` en 4 fichas y **pierde
duración, loudness y auditoría** de las 80 que viven en Drive. El id de Drive sobrevive en
`archivo_drive.json`, la ficha técnica no. **Arreglo:** `catalogo.py` cruza
`archivo_drive.json` (la verdad del archivo) + `montaje.json` (voz y rótulos de lo que está en
disco) + `catalogo_fichas.json` (lo medido a mano) y emite `build/catalogo.json` y
`salidas/fresas/CATALOGO.md`. El registro del taller es para montar; el catálogo es para
entregar.

## Lección 34 · Lo que sube el cuerpo de un rótulo es decir menos, no partir más
Los tres WARN de la tanda anterior (79, 71 y 83 px) se arreglaron con la única palanca que
quedaba: **quitar texto**. «PULPA ₡13.000 / MERMELADA / ₡7.800» → «PULPA NO ES MERMELADA»;
«¿CUÁNTO PAGÁS EL KILO?» → «¿A CÓMO EL KILO?» (que además es como se pregunta en Costa Rica);
«DESDE POÁS / TARIFA / PLANA POR ZONA» → «TARIFA PLANA POR ZONA». Los tres dieron **PASS**.
La regla, ya sin excepciones: tres líneas no son una solución, son un síntoma.

## Lección 35 · La tarjeta de archivo no sirve para Stories (y hay que maquetarla aparte)
`montar.tarjeta()` sangra hasta el borde: su tipo arranca en x=72, y la zona segura del 9:16
empieza en x=120. Reutilizarla para el guion 14 habría dado un FAIL de zona en once cajas.
Se maquetó `graficos_fresas.tarjeta_precios()` con todo el tipo dentro de la zona (x 140…760),
el CTA arriba de y=1248 y ornamento —marca de agua, silueta— fuera de la zona, que es lo único
que puede sangrar. Dos detalles que costaron un render cada uno:
· el **push-in del 3,5 %** desplaza todo respecto al centro, así que el rect que se declara al
auditor se calcula **ya zoomeado** (`_zoom_rect`), no con las coordenadas del diseño;
· el bloque de contacto se apila **de arriba abajo**: se declara el alto real y se comprueba
contra el pie antes de renderizar, no después.

## 36 · Galería web: cuatro cosas que costaron tiempo

- **El índice de piezas va al final del documento.** Si el `<script>` principal corre antes,
  `window.__PIEZAS__` llega vacío y el visor abre en blanco. Se lee al usarlo, no al cargar.
- **No duplicar el base64.** Meter el póster en las tarjetas y otra vez en el JSON del visor
  costaba 1,5 MB de más; el visor toma la imagen del `<img>` de su propia tarjeta.
- **Un póster plano no es un póster.** Desviación < 20 sobre gris = el rótulo no se dibujó
  (pasó en razon05-10 y nos43-45: texto a 10 px). Se filtran: mejor 82 piezas buenas que
  91 con nueve cuadros vacíos. La causa está en el cuerpo de letra del cartel, pendiente.
- **La duración del nombre miente.** `d04_30s` dura 26,4 s. En la vitrina manda la duración
  medida (`dur` de `archivo_drive.json`), no la etiqueta de diseño.

## 37 · Los MP4 que no hacen falta copiar

- **Drive sirve el MP4 directo.** `https://drive.usercontent.google.com/download?id=<id>&export=download`
  responde `206 · video/mp4`, con `accept-ranges: bytes`, `access-control-allow-origin: *` y
  `content-disposition: attachment; filename="…"`. Con eso el navegador reproduce en la
  página con un `<video>` normal **y** descarga con el nombre bueno. 411 MB que no hay que
  subir a ningún hosting.
- **La carpeta tiene que estar pública**: `make_public` con rol `reader` sobre la carpeta
  alcanza para los 96 archivos de adentro.
- **`archivo_drive.json` mentía a medias**: 24 fichas no tenían id y otras lo guardaban como
  `"Drive 1QPM…"`. El id se peluza con regex `[A-Za-z0-9_-]{20,}` y los que faltaban se
  recuperan listando la carpeta y cruzando por nombre.
- **`<source>` vs `<video>`**: el respaldo por error **con captura** se disparaba al primer
  source que falla y tiraba abajo el reproductor bueno. Escuchar `error` en el `<video>` y
  además dejar un temporizador de 9 s.
- **El navegador del sandbox no tiene internet** (solo `bash`/curl). Para probar
  reproducción: página de prueba con un MP4 local (dio `readyState 4`, 8,5 s, 1080×1920);
  y las URLs reales se verifican con `curl` (206 + rangos), no con Playwright.
