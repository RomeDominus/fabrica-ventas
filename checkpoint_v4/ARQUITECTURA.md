# Blueprint · cómo funciona y cómo se mejora

**Qué es.** Un compilador de catálogos: entran dos archivos JSON y una carpeta de pósters, sale un
sitio estático de una sola página que reproduce, filtra y descarga vídeo sin backend. Alrededor del
compilador hay un auditor con 17 puertas y una memoria de 39 lecciones.

**Qué no es.** No es un CMS, no tiene base de datos, no sirve contenido, no sabe de ninguna marca.
No hay servidor propio: el sitio es un `index.html` de 1,63 MB que se puede subir a cualquier host
estático y funciona igual.

**Los cinco números de hoy** (medidos el 19-dic, después de la v2):

| Métrica | Hoy |
|---|---|
| Tiempo de compilación | **12 s** (81 piezas → 89 páginas, 405 imágenes escritas) |
| Salida | **1,65 MB** de `index.html` · `assets/t` 2,2 MB · `assets/og` 3,6 MB · 8,3 MB en total |
| Auditoría | **23 puertas**, cada una probada con una rotura · código 1 si hay falla |
| Memoria | **42 lecciones** · 4 formas de cumplirlas |
| Código | 2.227 líneas: motor 770 · plantilla 701 · auditor 504 · tests 252 |

---

## 1 · Vista de pájaro

```
        DATOS                        MOTOR                          ENTREGABLE
  ┌──────────────────┐   ┌──────────────────────────────┐   ┌────────────────────┐
  │ marca.json       │   │  galeria.py                  │   │ index.html 1,63 MB │
  │  marca/colores   │──▶│   fundir()      DEFECTOS     │──▶│ thumbs/*.jpg x29   │
  │  textos/lugar    │   │   normalizar()  contrato      │   │ robots.txt         │
  │  contacto        │   │   poster_util() mide          │   │ sitemap.xml        │
  ├──────────────────┤   │   thumb()       base64        │   └─────────┬──────────┘
  │ piezas.json      │──▶│   tokens()      50 huecos     │             │
  │  81 piezas       │   │   tarjeta/tira  HTML          │             ▼
  ├──────────────────┤   │   indice()      __PIEZAS__    │   ┌────────────────────┐
  │ posters/*.jpg 81 │──▶│   jsonld()  seo/sitemap       │   │ navegador          │
  └──────────────────┘   └──────────┬───────────────────┘   │  filtros · visor   │
                                    │                       │  <video> desde     │
                                    │ audita                │  Drive (Range)     │
                                    ▼                       └────────────────────┘
                          ┌──────────────────────────────┐             ▲
                          │ aprende.py · 17 puertas      │             │
                          │  reglas.json   39 lecciones  │      GET 206│partial
                          │  historial.json 50 corridas  │             │
                          └──────────────────────────────┘      drive.usercontent
```

El diagrama dibujado está en `arquitectura.svg`.

**Cuatro capas, cada una con una sola responsabilidad:**

1. **Datos** — JSON + JPG. No hay lógica. Si un cliente quiere otra cosa, se cambian los datos.
2. **Motor** — Python, sin red, determinista. Lee datos, escribe archivos. Nada más.
3. **Entregable** — archivos estáticos. Se pueden servir desde un bucket, un CDN o un `file://`.
4. **Memoria** — reglas y corridas. Es la única capa que crece con el tiempo.

---

## 2 · Capa de datos: el contrato

### Lo que el motor promete leer

`marca.json` — 7 bloques, 25 textos en `textos`, 8 colores.
`piezas.json` — lista de objetos con 13 campos por pieza.
El detalle campo por campo está en `motor/README.md`.

### Cómo se valida hoy (y dónde está el hueco)

```
piezas.json ──▶ normalizar()  ── valores por defecto, tipo forzado, formato corregido
marca.json  ──▶ fundir(DEFECTOS, cfg) ── fusión profunda: lo que falte se rellena
```

El diseño es *permisivo*: el motor nunca truena por un dato faltante, lo rellena. Eso está bien
para arrancar y es un agujero para producción, por dos motivos:

1. **Un texto faltante pasa la auditoría.** `DEFECTOS` mete frases neutras que no son marcas de
   agua, así que `r_plantilla` no las ve. Un cliente sin `textos` publica un sitio correcto con
   copy genérico y la puerta dice OK.
2. **Un texto con comillas rompe el HTML.** Comprobado hoy: una pieza con el título
   `Fresa "premium" <img src=x onerror=alert(1)>` produce **6 apariciones del `onerror` en el
   `index.html`** y la auditoría responde **17 OK · 0 AVISO · 0 FALLA**. El `data-buscar` de
   `tarjeta()` (motor/galeria.py:131) y los `innerHTML` del visor (plantilla.html:603-660) escriben
   el dato del cliente sin escapar. No hay una sola llamada a `html.escape` en las 1.351 líneas.

Esto no es un detalle: el motor se vende a varios clientes y los datos vienen del cliente. Es la
deuda **P0** del sistema. Arreglo: escapar en el borde (`html.escape` en `tarjeta`, `tira`,
`jsonld`) y **una puerta 18** que busque `<script`, `on*=` y `javascript:` en el HTML generado.
Cuesta media hora y convierte una vulnerabilidad en un test.

---

## 3 · El motor: el pipeline, paso a paso

`galeria.py` es una función pura con efectos: `generar(cfg, piezas, salida) -> dict`. Nueve pasos:

| # | Paso | Función · línea | Qué hace | Por qué así |
|---|---|---|---|---|
| 1 | Fusionar | `fundir` · 70 | defectos de base, config encima | el kit arranca sin config y no truena |
| 2 | Normalizar | `normalizar` · 105 | formato, tipos, alias `cola/coleccion` | el cliente no tiene que saber el esquema |
| 3 | Medir póster | `poster_util` · 95 | desviación ≥ 20 sobre gris, a 160×160 | un póster plano es un rótulo que no se dibujó (lección 17) |
| 4 | Miniatura | `thumb` · 82 | JPEG LANCZOS en base64, 360 px destacadas / 152 archivo | 87 imágenes caben en 1,4 MB |
| 5 | Indexar | `indice` · 155 | el array que lee el visor | el visor no depende del DOM |
| 6 | Rellenar | `tokens` · 197 | 50 huecos `{{ASI}}` desde los datos | la plantilla no sabe de marcas |
| 7 | Componer | `tarjeta`/`tira` · 127/148 | 29 tarjetas + 52 tiras | dos maquetas, no una estirada (lección 35) |
| 8 | Sustituir | `generar` · 307 | `str.replace` por token | 1,63 MB de texto en 40 ms |
| 9 | Inyectar | `generar` · 315 | `__PIEZAS__` en un `<script>` **al final del body** | tokenizado rompía el visor: llegaba vacío |

Después: `robots.txt`, `sitemap.xml` y 29 JPG en `thumbs/` (el respaldo de OG y de `<img>`).

**Tres decisiones que valen la pena entender:**

- **Todo inline, nada de red.** CSS, JS y las 87 miniaturas van dentro del HTML. Cuesta 1,6 MB y
  compra: cero peticiones, cero CORS, funciona en `file://`, y una vista previa en un iframe
  sandbox sin red se ve igual. Es la restricción del producto, no un descuido.
- **El vídeo no viaja.** Se sirve desde Drive con URL directa (`drive.usercontent…` responde 206 a
  `Range`) y se lee con `preload="metadata"`. Copiar 81 MP4 serían ~2 GB.
- **El respaldo se escucha en el `<video>`, no en el `<source>`.** Con `capture:true` en el
  `<source>` el primer fallo mataba el reproductor bueno (lección 36). Hoy: dos fuentes, error en
  el `<video>`, y un `setTimeout` de 9 s que deja póster + botón a pedido del usuario.

---

## 4 · El entregable: anatomía medida

Desglose real de `salidas/altura_motor/index.html` (1.633.908 B):

| Parte | Bytes | % | Comentario |
|---|---|---|---|
| Miniaturas base64 | 1.433.605 | **88 %** | 87 imágenes; 29 destacadas full, 52 tiras de 152 px |
| JS | 60.840 | 4 % | de eso, `__PIEZAS__` son 50 KB |
| Marcado + head + JSON-LD | 120.177 | 7 % | |
| CSS | 19.286 | 1 % | 275 líneas, sin framework |
| `thumbs/` (disco) | 367.921 | — | 29 archivos de respaldo |

Ese 88 % es el número que decide el futuro del producto. Está explicado en §7.

### Qué pasa en el navegador

```
load ─┬─▶ barra de progreso (12 %…100 % según readyState)
      ├─▶ IntersectionObserver: cuenta cifras, inclinación 2.5D si (fino && !reducido)
      ├─▶ filtros: 5 chips [data-filtro] + #q  →  filtrar() oculta tarjetas
      │     · compara con normalize("NFD") sin tildes  →  «poas» encuentra «Poás»
      │     · busca en data-buscar (título + desc + colección + tags, ya en minúsculas)
      └─▶ clic en [data-idx] → abrir(i) → dialog.showModal()
            · pinta metadatos desde __PIEZAS__[i]
            · el póster se toma del <img> de la tarjeta (no se duplica en el JSON)
            · <video poster> con 2 <source>; play() con fallback a muted
            · error o 9 s sin cargar → póster + botón → iframe de Drive a pedido
            · ← → cambian de pieza, Esc cierra devolviendo el foco
```

Todo es delegación de eventos y estado en atributos `data-`: no hay framework ni build de JS.

---

## 5 · La memoria: cómo aprende

```
            ┌─────────────────────────────────────────────┐
 lección ──▶│ reglas.json   39 lecciones, 4 categorías    │
 (humano)   │   motor 8 · auditor 7 · humano 6 · video 18 │
            └──────────────┬──────────────────────────────┘
                           │ se convierte en código
                           ▼
            ┌─────────────────────────────────────────────┐
            │ aprende.py · CHECKS = 17 funciones           │
            │  r_algo(html, piezas, ctx) -> (estado, txt)  │
            └──────────────┬──────────────────────────────┘
                           │ cada corrida
                           ▼
            ┌─────────────────────────────────────────────┐
            │ historial.json · últimas 50 corridas         │
            │ fecha · sitio · piezas · KB · 17 resultados  │
            └─────────────────────────────────────────────┘
```

La clasificación honesta es lo mejor del diseño: de 39 lecciones, **18 no las puede aplicar una
máquina** (son de vídeo o de criterio). Un sistema que dijera «las aplico todas» estaría mintiendo.

**El límite estructural, y es serio:** las puertas auditan **el HTML generado**. Un HTML no puede
probar que no le inyectaron nada (§2), ni que la duración es la real, ni que el texto es bueno.
Cada lección que se vuelve `auditor` gana en automatismo y pierde en profundidad. La salida es
mover validación **al borde de la entrada** (esquema + saneado + URLs permitidas) y dejar el
auditor para lo que solo se ve en la salida (peso, contraste, tokens, SEO).

---

## 6 · Presupuestos y SLOs

| Qué | Presupuesto | Hoy | Dónde se rompe |
|---|---|---|---|
| Peso del HTML | 2,5 MB | 1,63 MB (65 %) | `r_peso`, falla |
| Compilación | < 15 s | 5,3 s | — |
| Puertas | 0 fallas para publicar | 17/17 | código de salida 1 |
| Restauración | `sha256sum -c` todo OK | 127/127 | constructor v2 |
| HTML por pieza | ~20 KB | 20 KB (1,63 MB / 81) | ⚠ crece lineal |
| Piezas soportadas | ? | 81 probadas | **no hay techo medido** |

Falta el dato más importante: **¿a partir de cuántas piezas deja de funcionar?** Con 500 piezas el
HTML sería ~10 MB, el peso fallaría y el navegador tendría 500 tarjetas en el DOM. Ese experimento
no se ha hecho y hay que hacerlo antes de vender el kit a un cliente con catálogo grande.

---

## 7 · Deuda técnica, con evidencia (foto del 18-dic)

> **Actualización 19-dic:** las filas 1, 2, 3, 5, 7 y 8 están cerradas y verificadas — ver §11.

Ordenada por severidad. Cada fila es accionable sin discusión.

| # | Hallazgo | Evidencia | Arreglo | Esfuerzo |
|---|---|---|---|---|
| 1 | **Inyección HTML desde los datos** | `galeria.py:131` + `plantilla.html:603-660`; prueba de hoy: 6 `onerror` y 17/17 OK | `html.escape` en el borde + puerta 18 | 0,5 d |
| 2 | **Sin esquema de entrada** | `fundir`/`normalizar` rellenan en silencio | JSON Schema + `--estricto` | 1 d |
| 3 | **Los textos por defecto no se auditan** | `DEFECTOS.textos = {}` y caídas inline | manifestar qué token usó defecto y fallar | 0,5 d |
| 4 | **88 % del peso son miniaturas base64** | medido arriba | ver §8, fase P1 | 2 d |
| 5 | **Cero tests** | no hay `tests/` | 17 tests de puerta (una web rota por regla) + 1 de humo | 1,5 d |
| 6 | **Sin CI** | todo se corre a mano | GitHub Action: compilar plantilla, auditar, `sha256sum` | 0,5 d |
| 7 | **Sitemap con URLs de hash** | `galeria.py:326` → `/#v-ID` | Google no indexa fragmentos: página por pieza o `?p=` | 2 d |
| 8 | **No se sabe con qué versión se generó** | falta `<meta name="generator">` | sello `motor 2.0.1 · fecha · hash de entradas` | 0,25 d |
| 9 | **Una sola plantilla** | `plantilla.html` 684 líneas | registro `plantillas/<nombre>/` elegido por dato | 3 d |
| 10 | **Búsqueda O(n) y DOM completo** | 81 tarjetas + 52 tiras siempre presentes | índice invertido + virtualización a partir de 200 | 2 d |
| 11 | **`sys.exit` dentro de funciones** | 6 sitios | excepciones + tabla de códigos de salida | 0,5 d |
| 12 | **Sin observabilidad del sitio** | no hay eventos | contador propio sin cookies, o nada: decidirlo | 1 d |
| 13 | **Los ids de Drive viven en los datos** | `piezas.json` | campo `drive_id` separado del JSON público | 0,5 d |
| 14 | **Un solo idioma** | `locale` existe, los textos no | `textos.es/en` + índice por locale | 3 d |

Lo que **no** es deuda: el formato de `piezas.json` (es el contrato), el todo-inline (es el
requisito), y que el motor no toque Drive (separación correcta: compila, no publica).

---

## 8 · El blueprint v2

Objetivo: que hoy sea **una herramienta** y en la v2 sea **un producto instalable**, sin perder la
propiedad que ya tiene —un cliente es una carpeta y nada más—.

### Estructura propuesta

```
motor/                          (paquete instalable: pip install -e .)
├── __init__.py                 __version__
├── cli.py                      compilar · auditar · aprender · doctor · nuevo-cliente
├── esquema/
│   ├── marca.schema.json       contrato formal, con required y patrones
│   └── piezas.schema.json
├── datos.py                    cargar/validar/sanear (el único punto que toca JSON)
├── imagenes.py                 thumb · poster_util · sprite · avif
├── plantillas/
│   └── galeria_video/          plantilla.html + manifiesto de tokens
├── componer.py                 tarjeta · tira · indice · jsonld · sitemap
├── publicar.py                 escribir archivos + __PIEZAS__ + robots/sitemap
├── puertas/                    una función por archivo, registro automático
│   ├── estructura.py  contenido.py  seguridad.py  seo.py  peso.py
└── memoria/
    ├── reglas.json  historial.json
    └── aprender.py  (mueve una lección a puerta)
tests/
├── test_puertas.py             17 webs rotas → 17 fallas
├── test_datos.py               esquema: falta, sobra, tipo mal, comilla
└── test_e2e.py                 cliente sintético de 3 piezas → compila, audita, PASA
```

Decisiones de arquitectura, con su porqué:

1. **El motor como librería, no como script.** `from motor import compilar; compilar(cfg, piezas)`.
   El CLI es una fachada. Así se puede probar sin subproceso y el sitio se puede compilar desde un
   job, una API o un notebook.
2. **Un único punto de entrada de datos** (`datos.py`). Hoy el JSON se toca en tres sitios; ahí se
   valida, se sanea y se normaliza una sola vez. Es donde vive el arreglo del hallazgo #1.
3. **Puertas como registro, no como lista.** Un archivo por familia, decorador `@puerta(id, nivel)`.
   Sumar la 18 escribe un archivo, no edita un `CHECKS` de 30 líneas.
4. **Plantillas con manifiesto.** `galeria_video/manifiesto.json` declara los 50 tokens, cuáles son
   obligatorios y cuál es el ancho de cada miniatura. Así se puede *verificar* la plantilla contra
   el manifiesto antes de compilar — y sumar una plantilla de producto (fichas con precio) sin
   tocar el compositor.
5. **Presupuesto como contrato de salida.** El pipeline conoce el techo de 2,5 MB y **elige** en
   consecuencia (base64 si cabe, archivos si no). Eso arregla el #4 sin romper el requisito de
   cero red en clientes chicos.
6. **`doctor`.** Un comando que dice si el entorno está bien: Python, Pillow, versión, plantillas,
   memoria, si el cliente pasa el esquema. Es lo que evita el «a mí no me compila».

### La decisión del 88 %

Tres caminos, y hay que elegir uno con un número:

| Camino | HTML | Peticiones | Caché | Riesgo |
|---|---|---|---|---|
| Hoy: base64 | 1,63 MB | 0 | nula (todo cambia si cambia una pieza) | techo duro a ~120 piezas |
| **Sprite JPEG por formato** | ~250 KB | 1 | buena | recorte por CSS, difícil con 5 formatos |
| **`thumbs/*.jpg` + `srcset`** | ~180 KB | 81 (1 por tarjeta) | excelente | rompe «funciona en `file://`» |

Recomendación de ingeniero: **híbrido y automático** — si el total de miniaturas < 900 KB se
inlinea (una petición, el caso de fresas cabe); si no, se escriben archivos con `srcset` +
`loading=lazy` y se avisa. La propiedad «sin red» se conserva para catálogos chicos y el techo se
mueve de 120 a 2.000 piezas. Es la diferencia entre un kit que sirve para un video de 81 piezas y
uno que sirve para un catálogo de tienda.

---

## 9 · Plan, en el orden en que conviene hacerlo

### P0 · lo que no se puede dejar así (2 días)

| Tarea | Criterio de aceptación |
|---|---|
| Escapar en el borde + puerta 18 | el caso `onerror=alert(1)` da **FALLA** (hoy da 17/17 OK) |
| Esquema de `piezas.json` + `--estricto` | una pieza sin `stream` o con formato inválido se rechaza con mensaje claro |
| Textos por defecto declarados | un cliente sin `textos` **no** pasa la auditoría |
| `tests/test_puertas.py` | 17 webs rotas, 17 fallas; si una no falla, el test falla |

### P1 · lo que multiplica el producto (1 semana)

| Tarea | Criterio |
|---|---|
| Presupuesto de imágenes automático | 500 piezas compilan y el sitio queda < 2,5 MB |
| Cliente #2 de verdad (otro rubro) | **de carpeta nueva a sitio auditado en < 30 min, sin tocar `motor/`** |
| Sello de versión + hash de entradas | dos compilaciones de los mismos datos dan el mismo sha256 |
| CI en 3 jobs | compilar · auditar · restaurar checkpoint |

### P2 · lo que lo vuelve empresa (2-3 semanas)

Página por pieza (SEO real), plantilla de producto con precio, multi-idioma, `doctor`, y una
segunda plantilla visual elegida por dato.

---

## 10 · Cómo se demuestra que mejoró

No con una opinión: con estos cinco números, medidos antes y después.

| Número | Hoy | Objetivo |
|---|---|---|
| Piezas máximas con el sitio bajo presupuesto | 81 (sin medir el techo) | **500** |
| Fallas que el auditor deja pasar (muestra de 10 ataques) | 10/10 pasan | **0** |
| Tiempo de alta de un cliente nuevo | ~3 h a mano | **< 30 min** |
| Cobertura de tests del motor | 0 % | **> 60 %** del pipeline |
| Restauración del checkpoint | 127/127 OK | sigue en 127/127 |

Y la prueba que vale más que las cinco: **el cliente #2**. Un rubro que no sea fresas, con otra
paleta, otros formatos y sin vídeo de Drive (por ejemplo, fotos de producto en `thumbs/`). Si el
motor compila y audita ese cliente **sin que se toque una línea de `motor/`**, entonces aprendió.
Si hay que tocar código, lo que se toca es una plantilla, no el motor — y eso también es aprender.

---

### Apéndice · mapa de archivo:línea

```
motor/galeria.py    32 AQUI · 36 ANCHOS · 39 DEFECTOS · 63 leer_json · 70 fundir
                    82 thumb · 95 poster_util · 105 normalizar · 127 tarjeta
                    148 tira · 155 indice · 165 jsonld · 197 tokens · 271 generar · 336 main
motor/plantilla.html  2 lang · 25 JSON-LD · 26-301 CSS · 303-473 HTML · 474-682 JS
                    454 dialog#visor · 601 piezas() · 618 pintarVisor · 664 cayo()
motor/aprende.py    44-190 las 17 puertas · 191 CHECKS · 224 aprender · 235 main
motor/aprendizaje/reglas.json     39 lecciones + 17 checks + 4 categorías
checkpoint_v2_constructor.py      copia · manifiesto · 2 zips · prueba de 12 ids
```


---

## 11 · Lo que cambió el 19-dic (P0 cerrado y capa SEO)

La misma tarde se hizo el P0 completo y lo que pediste de categorías y datos estructurados.
Lo que sigue está **medido sobre `salidas/altura_motor`**, no prometido.

### P0 · cerrado

| Hallazgo | Estado | Cómo se comprueba |
|---|---|---|
| 1 · Inyección HTML desde los datos | **cerrado** | `esc()` en el borde + `__PIEZAS__` con `<` escapado; puerta `inyeccion` (`3 scripts, sin on*, sin javascript:`) |
| 2 · Sin esquema de entrada | **cerrado** | `validar()` + `--estricto` (código 2). Rechaza formato inventado, `desc` corta, `segundos: 0`, `javascript:` en `stream`, id repetido, póster ausente |
| 3 · Textos por defecto invisibles | **cerrado** | el motor anota qué textos esenciales cayeron en defecto → `_informe.json` → puerta `textos` falla |
| 5 · Cero tests | **cerrado** | `motor/tests/test_puertas.py`: 23 roturas + 6 casos de esquema + escape; verde |
| 7 · Sitemap con `#` | **cerrado** | 89 URLs reales; la puerta resuelve **cada `loc` contra el disco** |
| 8 · Sin sello de versión | **cerrado** | `motor 2.0.0 (2026-12-18) · 0c230d-a68592` (config·piezas) y la puerta avisa si el informe no corresponde |

### La capa SEO, que era el pedido de fondo

```
index.html                  ← la galería (categorías visibles + filtros + buscador)
categoria/<slug>/           ← 7 páginas: El oficio, El producto, La marca, La entrega,
                              El precio, Series, Archivo
pieza/<slug>/               ← 81 páginas: vídeo propio, ficha, migas, prev/next
sitemap.xml                 ← 89 URLs + <video:video> por pieza
```

Datos estructurados por página: **WebSite + Organization + ItemList + VideoObject** en la
portada; **VideoObject + BreadcrumbList** en cada pieza; **CollectionPage + ItemList +
BreadcrumbList** en cada categoría. Canonical, `og:*`, `twitter:card`, `og:image` 900×473 por
pieza y `lastmod` en el sitemap. La puerta `schema` parsea el JSON-LD de la portada **y** de
una página de pieza: si no parsea, no se publica.

Efecto colateral bueno: el 88 % de base64 que era una pared se volvió una opción. El índice
sigue autocontenido (`modo inline`, 1,65 MB) y las páginas hijas comparten `assets/`, así que
el catálogo puede crecer sin que el HTML crezca. `--imagenes archivos` para catálogos grandes.

### Lo que queda, en orden

| Prioridad | Tema | Criterio de aceptación |
|---|---|---|
| P1 | Techo de piezas medido (200 / 500) | `--imagenes archivos` compila 500 piezas < 2,5 MB de HTML y la auditoría pasa |
| P1 | Cliente #2 real, otro rubro | hoy está probado con el cliente sintético de los tests; falta material real de otro rubro |
| P1 | CI | los 3 jobs escritos en `fabrica_ventas/.github/workflows/ci.yml`; falta verlos correr en GitHub |
| P2 | Plantilla de producto con precio | `plantillas/producto/` elegida por dato, sin tocar el compositor |
| P2 | Multi-idioma | `textos.es/en` + índice por locale |
| P2 | `doctor` | `python3 motor/doctor.py` dice Python, Pillow, plantillas, memoria y esquema del cliente |

### El número que no cambió

El peso sigue siendo el riesgo: 81 piezas = 8,3 MB de salida, de los cuales 3,6 MB son
`og:image`. Si el catálogo crece, lo primero que hay que tocar es la generación de OG (hoy
una por pieza, 45 KB): con `og` por categoría y `og` por pieza solo en las destacadas, el
mismo sitio baja a la mitad sin perder una sola etiqueta.

---

## 12 · El nivel que faltaba (19-dic, segunda pasada)

El sitio se presentaba como *Fresas de Costa Rica* con el nombre de ALTURA FILMS encima:
`marca.sector`, `lugar`, `contacto`, 12 textos y los hashtags eran del cliente. Faltaba un
nivel de datos, no un ajuste de copy.

**Modelo actual — tres niveles:**

```
casa.json (ALTURA FILMS)      proyectos.json             piezas.json (por proyecto)
   nombre · claim   ─────▶    slug · nombre · lugar  ─────▶   id · titulo · desc
   manifiesto                año · resumen                 formato · segundos
   contacto de la casa        contacto del proyecto        stream · descarga
   colores                   portada                       proyecto: <slug>
```

| Nivel | Página | Schema | Qué lleva |
|---|---|---|---|
| Casa | `/` | WebSite + Organization + ItemList + VideoObject | hero, manifiesto, **rejilla de proyectos**, catálogo completo |
| Proyecto | `/proyecto/<slug>/` | CollectionPage + ItemList + BreadcrumbList | su nombre, lugar, año, resumen, contacto, colecciones y piezas |
| Pieza | `/pieza/<slug>/` | VideoObject + BreadcrumbList | vídeo, ficha, descarga y **dos contactos** (proyecto y casa) |

**Decisiones del usuario que quedaron implementadas:**

1. Las categorías principales son **proyectos** (el «artista» del sello), no tipos de contenido.
2. El contacto de la casa es el mismo 6065 1612.
3. La ficha muestra **los dos**: «Pedidos · WhatsApp 6065 1612» del proyecto y «Produce:
   ALTURA FILMS» de la casa.
4. La portada muestra **los proyectos primero**; el catálogo de piezas va debajo.

**Efecto en el código:** `--proyectos` nuevo, `--piezas` acepta varios archivos (uno por
proyecto) y cada pieza hereda el proyecto de su carpeta. La puerta `categorias` pasó a
`proyectos`: falla si una pieza no declara proyecto, si falta la página del proyecto o si la
portada no lo enlaza. 83 páginas, 23 OK · 0 AVISO · 0 FALLA.

**Lo que queda para que la casa esté llena:** cargar el proyecto #2 con material real (Café de
Finca tiene guion y portada en `salidas/kit_caf-de-finca-de-liberia/`, pero **no** tiene ids de
Drive, así que no hay vídeo que publicar todavía). La estructura ya soporta N proyectos: el
coste de sumar uno es una carpeta y una línea en `proyectos.json`.
