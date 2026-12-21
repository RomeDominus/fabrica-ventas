# Reporte técnico del estado · lo construido, las debilidades y el plan

**Fecha:** 19-dic-2026 · **Motor:** 2.0.0 · **Sitio de referencia:** `salidas/altura_motor` (83 páginas)
**Qué es este documento:** la radiografía honesta. Qué existe y cómo se verificó, qué está mal
(con severidad y prueba), y en qué orden se arregla. Los seis límites de producto ya están
investigados aparte, en `INVESTIGACION_MEJORAS.md`.

---

## 0 · Veredicto en una página

**Lo construido funciona.** Tres niveles (casa → proyectos → piezas), 2.603 líneas de motor,
83 páginas, 8,4 MB, 23 puertas verdes, 12 s de compilación. El techo de catálogo se midió: 500
piezas = 1,11 MB de HTML y 23/23 puertas. Eso no es una promesa, está en `experimentos/techo_resultados.json`.

**Lo que está mal no es el producto, es el taller.** Cuatro cosas, en orden de gravedad:

1. **El CI está verde sin probar lo que creemos.** Verifica `checkpoint_v3` (18 archivos) cuando el
   vigente es v5 (22), y su tercer trabajo compila la plantilla *vieja* de un solo `marca.json`;
   además tolera dos FALLAS afirmando que hay una. Un verde así es peor que un rojo: da permiso.
2. ~~El workspace está al 84 % de su límite y 28,9 MB son basura.~~ **Resuelto el 19-dic:** respaldo
   verificado en Google Drive (carpeta `ALTURA_FILMS_respaldos_2026-12-19`, md5 de los cuatro zips
   idéntico al local) y borrado local. Workspace: **81 MB (63 %)**; ver `RESPALDO_EXTERNO_SHA256.txt`.
3. **Hay dos verdades en la raíz.** `galeria.py` (22 KB, md5 distinto) convive con `motor/galeria.py`;
   `panel.py` y `servidor_galeria.py` son restos. Un `python3 galeria.py` por costumbre compila el
   motor de hace un mes.
4. **Tres documentos dicen «reporte técnico».** `INFORME_TECNICO.md` (viejo), `REPORTE_TECNICO.md`
   (vigente) e `INVESTIGACION_MEJORAS.md` (los 6 límites). Este es el cuarto. El riesgo no es el
   desorden: es citar el equivocado frente a un cliente.

**Plan:** tres días de taller (P0) para que el verde signifique verde, un día de orden (P1), y después
las mejoras de producto ya priorizadas. Detalle en §4.

---

## 1 · Inventario de lo construido

| Componente | Archivo | Líneas | Qué hace | Cómo se verificó |
|---|---|---:|---|---|
| Compilador | `motor/galeria.py` | 884 | JSON → sitio: 83 páginas, miniaturas, OG, sitemap, JSON-LD, 3 modos de imagen | compila el sitio real + 6 corridas del experimento de techo |
| Plantilla | `motor/plantilla.html` | 731 | HTML + CSS + JS embebidos, tokens `__X__` | captura Playwright, 23 puertas |
| Auditor | `motor/aprende.py` | 510 | 23 puertas, 42 lecciones, memoria de corridas | 23/23 roturas detectadas en `test_puertas.py` |
| Alta de proyecto | `motor/alta.py` | 211 | `nuevo` / `revisar` / `hoja`: sumar un proyecto es un trámite | `revisar fresas` → «✓ listo»; `nuevo demo` detectó portada y piezas faltantes |
| Pruebas | `motor/tests/test_puertas.py` | 267 | rompe una cosa por vez y exige que la puerta lo vea | 23 verdes |
| Datos de la casa | `clientes/altura/casa.json` | — | marca, colores, contacto, textos | compila |
| Cartera | `clientes/altura/proyectos.json` | — | 1 proyecto (`fresas`) con lugar/año/resumen/contacto | compila + auditoría |
| Catálogo | `clientes/altura/proyectos/fresas/piezas.json` | — | 81 piezas, 7 colecciones | 23 OK |
| Salida | `salidas/altura_motor/` | 83 páginas | 8,4 MB, `index.html` 1,65 MB, modo inline, hash `3cad6c-e5cf43` | Playwright sin errores |
| Checkpoint | `checkpoint_v5/` | 22 archivos | 426 KB + manifiesto SHA-256 | `sha256sum -c` → 22/22 |
| Medición del techo | `experimentos/techo.py` | 130 | 100/200/500 piezas × 2 modos | tabla de §2 |
| Docs | `REPORTE_TECNICO.md`, `ALTA_DE_PROYECTO.md`, `INVESTIGACION_MEJORAS.md`, `ARQUITECTURA.md`, `clientes/README.md`, `motor/README.md`, `salidas/README.md` | — | qué hace, qué pedir, qué mejorar, cómo está armado | revisados uno por uno |

**Total de motor: 2.603 líneas** (884 + 731 + 510 + 211 + 267). Sin dependencias más allá de Python 3
y Pillow. Sin Node, sin base de datos, sin servicios.

---

## 2 · Números medidos

| Métrica | Valor | Fuente |
|---|---|---|
| Compilación del sitio real | 83 páginas · 8,4 MB · 12 s | `galeria.py --estricto` |
| `index.html` (81 piezas, inline) | 1,65 MB | salida real |
| Techo, 500 piezas, modo `archivos` | **1,11 MB de HTML · 23 OK · 25 s** | `techo_resultados.json` |
| Techo, 500 piezas, modo `inline` | 4,57 MB · **1 AVISO** (puerta `peso`) | idem |
| Punto de quiebre de `auto` | 1,8 MB de miniaturas embebidas (~260 piezas) | `LIMITE_INLINE` |
| Ahorro AVIF vs JPEG en nuestros pósters | **−35 %** (1,81 → 1,17 MB) | medición propia, 81 pósters |
| Puertas | 23, con 42 lecciones acumuladas | `aprende.py` |
| Checkpoint restaurable | 22/22 archivos con SHA-256 | `sha256sum -c` |
| Workspace | **81 MB / 128 MB (63 %)** · tras el respaldo externo y la limpieza | `du` |
| Respaldado fuera antes de borrar | 4 zips · 12,6 MB · md5 Drive = md5 local | `RESPALDO_EXTERNO_SHA256.txt` |
| Ancho de banda real del catálogo | 81 piezas · 412 MB · 22,5 min · **mediana 2,67 Mbps** | `alta.py ancho fresas` |
| Piezas que no arrancan en 3G (>1,5 Mbps) | **75 de 81 (93 %)** | idem |
| Enlaces de vídeo vivos | **81/81** | idem |

---

## 3 · Debilidades

Severidad: **A** = me puede hacer publicar algo mal o perder trabajo · **B** = me cuesta tiempo o
dinero cada semana · **C** = higiene.

### D1 · El CI está verde por la razón equivocada — **A**

```
.fabrica_ventas/.github/workflows/ci.yml
  integridad:   working-directory: checkpoint_v3      ← el vigente es v5
  cliente-nuevo: --config clientes/_plantilla/marca.json  ← modelo viejo, sin proyectos
                 grep "Sin texto de plantilla"  ✓ pasa
                 grep "0 FALLA" → tolera el resto    ← hoy hay 2 FALLAS y el job igual pasa
```

Probado hoy: ese tercer trabajo compila el esqueleto viejo y la auditoría devuelve
`21 OK · 0 AVISO · 2 FALLA` (`pieza sin proyecto`), y **el job pasa igual**. Es decir: el CI
certifica un modelo de datos que ya retiramos. Si mañana alguien rompe `proyectos.json`, el CI no
dirá nada.

**Arreglo:** el CI debe compilar el sitio real (o un catálogo sintético de 20 piezas con proyectos),
auditar con `--estricto` y exigir **0 FALLA y 0 AVISO**; el job de integridad apunta a
`checkpoint_v5/`; y el esqueleto se prueba con `alta.py nuevo` + `revisar`, que es el camino real.

### D2 · El workspace está al 84 % y una cuarta parte es basura — **A**

| Qué | Peso | Por qué sobra |
|---|---:|---|
| `checkpoint_v1/` | **20,8 MB** | modelo de un solo `marca.json`; retirado hace dos versiones |
| `salidas/altura_motor.zip` | **7,2 MB** | se regenera con un comando; hoy no coincide con la salida |
| `checkpoint_v3/` | 0,3 MB | reemplazado por v5 |
| `CHECKPOINT_v2_PUBLICO.zip`, `CHECKPOINT_v3.zip`, `CHECKPOINT_v5.zip` | 0,3 MB | el zip de v5 duplica `checkpoint_v5/` |
| **Total** | **28,9 MB** | |

**Estado: resuelto el 19-dic.** Se subieron a Google Drive los cuatro zips (v1 privado, v1 público,
v2 público, v3) y el manifiesto SHA-256; el md5 que devuelve Drive coincide byte por byte con el
local. Solo después se borró. ⚠️ El zip `CHECKPOINT_v1_PRIVADO.zip` **contiene tokens y llaves**
(`boveda/env_*.env`, `github_token.txt`): esa carpeta de Drive no se comparte, y esos secretos
deberían rotarse si alguna vez estuvo expuesta. **Arreglo:** borrar v1 y los zips viejos (registrando SHA-256 antes, como manda la regla),
regenerar o eliminar `altura_motor.zip`, y añadir un aviso en `aprende.py` cuando el workspace pase
de 100 MB.

### D3 · Dos verdades en la raíz — **B**

`galeria.py` (22 KB) no es `motor/galeria.py` (md5 `7700b01e…` vs `4781aaa0…`). Además hay
`panel.py`, `servidor_galeria.py`, `arquitectura.svg`, y carpetas sueltas de rondas viejas:
`a14`, `cola`, `qa`, `plan_300`, `historias`, `logs`, `entregado` (~450 KB entre todas).
Ninguna está documentada; cualquiera parece parte del producto. **Arreglo:** mover a `archivo/` con
un `README` de una línea por carpeta, o borrar. El motor vive en `motor/`, y nada más.

### D4 · Cuatro documentos compitiendo — **B**

`INFORME_TECNICO.md` (viejo), `REPORTE_TECNICO.md` (vigente), `INVESTIGACION_MEJORAS.md` (límites y
plan de producto) y este. **Arreglo:** `INFORME_TECNICO.md` → `archivo/`; índice de documentos en el
`README.md` de la raíz, con una línea por documento y su estado.

### D5 · Reproducibilidad: no hay requirements — **B**

El CI instala `pip install pillow` (sin versión) y el motor se apoya en Pillow 13.0.0, que es
justamente la versión que trae AVIF. La máquina de un cliente con Pillow 9 compilaría distinto —o
reventaría— sin que nadie sepa por qué. **Arreglo:** `requirements.txt` con `Pillow==13.0.0` y una
puerta que avise si `Image.features.check("avif")` es falso.

### D6 · Dos monolitos — **B**

`galeria.py` (884 líneas) mezcla carga de datos, imágenes, tokens, SEO, sitemap y escritura;
`plantilla.html` (731) lleva CSS y JS embebidos. No hay tests de funciones internas: las 23 puertas
son end-to-end, que está bien para el contrato, pero mal para depurar. Un cambio en `thumb()` se
descubre al final del pipeline. **Estado: `imagenes.py` extraído el 19-dic** (107 líneas: `_jpeg`, `thumb`, `escribir_thumb`,
`escribir_og`, `poster_util`; `galeria.py` baja de 884 a 833 y las importa). Verificado byte por byte:
la huella del árbol compilado es la misma antes y después (`465f70d5…`) y las 23 puertas siguen verdes.
`imagenes.py` tiene su propio `__main__` para medir un póster sin compilar el sitio.
`plantilla.html` **no se toca**: HTML, CSS y JS en un solo archivo es lo que lo hace portable mientras
no haya una segunda plantilla en producción.

### D7 · No hay regresión visual automática — **B**

La captura de Playwright que aprobó la portada se hizo a mano. Las 23 puertas son de estructura y
contenido: un `display:block` mal puesto, o una tarjeta estirada como la que ya nos pasó, no la ve
ninguna. **Arreglo:** `experimentos/visual.py` que compile, saque 4 capturas (portada, proyecto,
ficha, móvil), y compare contra una referencia guardada con un umbral de diferencia; corre en el CI
como trabajo aparte.

### D8 · No se mide el rendimiento real del sitio — **B**

Sabemos el peso de los archivos, no el tiempo hasta ver la portada. No hay Lighthouse ni Core Web
Vitals en ningún lado. **Arreglo:** un `lighthouse --only-categories=performance,accessibility` sobre
la salida, con umbrales (LCP < 2,5 s en 4G simulada, CLS < 0,1, a11y ≥ 95) y el resultado guardado
junto al `_informe.json`.

### D9 · La dependencia de Drive no se vigila — **B**

El motor confía en que el id de Drive responde 200 con CORS y Range. Si un máster se borra o se
cambia de carpeta, la pieza queda con un reproductor muerto y nadie se entera hasta que un cliente
avisa. **Estado: hecho el 19-dic.** `python3 motor/alta.py ancho <slug>` pide un byte de cada `stream`
(`Range: bytes=0-0`), saca el peso real y calcula Mbps. Medición de fresas: **81/81 responden** (buena
noticia para D9), 412 MB, 22,5 min, mediana **2,67 Mbps**, y **75 de 81 por encima de 1,5 Mbps** — o
sea, el 93 % del catálogo no arranca en 3G. Eso adelanta el vídeo (§4 P0 #5).

### D10 · Los seis límites de producto — **B** (conocidos y priorizados)

Inline/techo, sin CMS, vídeo en Drive, buscador, una plantilla, sin analítica. Investigados con
números y plan en `INVESTIGACION_MEJORAS.md`. Aquí solo cuentan como deuda planificada, no como
sorpresa.

### D11 · Falta lo legal y comercial mínimo para revender — **C**

No hay `LICENSE` ni términos de uso del motor, ni changelog público, ni versión semántica declarada
más allá del string `motor 2.0.0`. Si se revende, eso se pregunta. **Arreglo:** `LICENSE` (propietario
o MIT, decisión del sello), `CHANGELOG.md` con las tres versiones que ya existen en git, y una línea
en `REPORTE_TECNICO.md` sobre qué se entrega y qué no.

### D12 · El checkpoint se arma a mano — **C**

`checkpoint_v5` se generó con un script suelto; no hay comando en el motor. **Arreglo:**
`python3 motor/checkpoint.py` que copie los 22 archivos, escriba el manifiesto y verifique; el CI lo
corre y compara.

---

## 4 · Plan de mejora

### P0 · Que el verde signifique verde (2-3 días)

| # | Qué | Criterio de aceptación |
|---|---|---|
| 1 | CI nuevo: compila el sitio real + auditoría `--estricto` con **0 FALLA / 0 AVISO**; integridad sobre `checkpoint_v5` | un commit que rompa `proyectos.json` pone el CI en rojo (se prueba a propósito) |
| 2 | `requirements.txt` con `Pillow==13.0.0` + puerta `avif` | compila en limpio con esa versión y avisa si falta AVIF |
| 3 | ~~Limpieza con SHA-256 previo~~ **hecho**: respaldo en Drive verificado y borrado | workspace **81 MB (63 %)** ✓ |
| 4 | ~~`archivo/`~~ **hecho**: `galeria.py`, `panel.py`, `servidor_galeria.py`, `INFORME_TECNICO.md`, `arquitectura.svg` y 7 carpetas viejas, movidas | la raíz solo tiene lo que el motor usa ✓ |
| 5 | **Vídeo móvil (sube de P1 #11 a P0 por medición):** decidir HLS/Bunny ahora, no al tercer cliente. 93 % del catálogo está sobre 1,5 Mbps | una pieza reproduce sin cortes en 3G simulada (DevTools, 1 Mbps) |

### P1 · Que el taller sea visible y medible (1 semana)

| # | Qué | Criterio de aceptación |
|---|---|---|
| 5 | AVIF + `<picture>` + `srcset` + `fetchpriority` (`INVESTIGACION_MEJORAS` §1.3) | `assets/t` ≤ 1,6 MB; LCP < 2,5 s en 4G simulada |
| 6 | Regresión visual con 4 capturas y umbral | cambiar el CSS de la rejilla pone el CI en rojo |
| 7 | Lighthouse con umbrales guardados en `_informe.json` | perf ≥ 90, a11y ≥ 95, CLS < 0,1 |
| 8 | `alta.py revisar` con HEAD a cada `stream` | una URL muerta aparece como faltante |
| 9 | GoatCounter + 4 eventos (`play`, `descarga`, `ver-proyecto`, `busqueda-sin-resultado`) | el dashboard recibe los 4 eventos desde el sitio real |

### P2 · Producto (cuando haya cliente o se revenda)

| # | Qué | Criterio |
|---|---|---|
| 10 | MiniSearch con índice generado en build | 500 piezas, consulta < 50 ms, tolera typos |
| 12 | Sveltia CMS sobre `piezas.json` | el cliente edita sin tocar JSON y las 23 puertas siguen verdes |
| 13 | Segunda plantilla por tokens | dos diseños, ambos con 23/23 |
| 14 | Póster elegido por `aesthetic-predictor` calibrado con los 81 aprobados | coincide con la elección humana en ≥ 80 % |

---

## 5 · Lo que está sano y no hay que tocar

Para que el plan no se confunda con una reescritura:

- **Un solo comando compila todo** y es determinista (mismo hash de entradas → mismo sitio).
- **Cero dependencias raras**: Python 3 + Pillow. Eso es lo que hace que esto se pueda revender.
- **Las 23 puertas** son el activo real del producto: convierten «se ve bien» en un contrato
  verificable. No se tocan; solo se les suman dos (imágenes y enlaces de vídeo).
- **El sitio es estático puro**: sin servidor, sin base de datos, sin cookies, sin CDN obligatorio.
  Eso no se negocia por comodidad de desarrollo.
- **La auditoría avisa en vez de fallar** donde corresponde (peso de 4,57 MB → AVISO, no FALLA):
  quien decide es el humano, y la herramienta dice el número.

---

## 6 · Lo que este reporte no puede decir

- No hay medición de rendimiento real todavía (D8): «12 s de compilación» y «8,4 MB» no son
  velocidades de carga en un teléfono de Liberia con 4G mala.
- No hay datos de uso: sin analítica (D10) no sé qué pieza se mira ni si la tienda sin registro vende.
- No hay prueba con un cliente real distinto de fresas. El camino está escrito y probado en seco
  (`alta.py nuevo demo`), pero la primera vez con material ajeno siempre enseña algo.
