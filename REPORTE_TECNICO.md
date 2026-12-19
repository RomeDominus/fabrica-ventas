# Reporte técnico · motor de catálogos ALTURA FILMS

**Qué es.** Un compilador de catálogos audiovisuales. Entran datos (JSON + pósters) y sale un
sitio estático completo: portada de la casa, una página por proyecto, una página por pieza, con
datos estructurados, `sitemap` indexable y vídeo que se reproduce sin backend.

**Para qué sirve en el negocio.** Es la herramienta con la que se monta el catálogo público de
la casa y de cada proyecto que la casa produce. Un proyecto nuevo no requiere desarrollo:
requiere datos. Ese es el punto entero.

**Estado.** Terminada y verificada: **83 páginas**, **23 OK · 0 AVISO · 0 FALLA**, **23 puertas
probadas con 23 roturas**, restauración con **19/19 hashes**. 2.603 líneas de código.

---

## 1 · Qué produce, exactamente

```
salida/
├── index.html                  la casa: hero + manifiesto + rejilla de proyectos + catálogo
├── proyecto/<slug>/index.html  un proyecto: nombre, lugar, año, resumen, contacto, colecciones
├── pieza/<slug>/index.html     una pieza: vídeo, ficha, descarga, dos contactos, migas
├── assets/t/                   miniaturas 360 px y 152 px (compartidas por todas las páginas)
├── assets/og/                  900×473 para compartir en redes y `video:thumbnail_loc`
├── robots.txt                  Allow + Sitemap
├── sitemap.xml                 URLs REALES (sin almohadillas) + <video:video> por pieza
└── _informe.json               versión, hash de entradas, modo de imágenes, avisos, proyectos
```

Medido hoy: **83 páginas · 8,4 MB** (de los cuales `og:image` 3,6 MB y miniaturas 2,3 MB) ·
`index.html` de 1,65 MB autocontenido en modo `inline`.

## 2 · Capacidades

| # | Capacidad | Cómo se comprueba |
|---|---|---|
| 1 | **Multiproyecto**: una casa, N proyectos, cada uno con su marca, su lugar y su contacto | `proyectos.json` + puerta `proyectos` |
| 2 | **Página por pieza** con canonical propio y `VideoObject` | 81/81 páginas, puerta `paginas` |
| 3 | **Página por proyecto** con `CollectionPage` + `ItemList` | puerta `proyectos` |
| 4 | **Datos estructurados** WebSite, Organization, ItemList, VideoObject, BreadcrumbList, CollectionPage | puerta `schema` (parsea el JSON-LD real) |
| 5 | **SEO real**: `sitemap` de 83 URLs resueltas contra disco, `video:*`, `lastmod`, canonical, OG y Twitter por página | puerta `sitemap` |
| 6 | **Vídeo sin backend**: `Range` + CORS desde Drive, 2 fuentes, respaldo en 9 s, iframe a pedido | probado en navegador |
| 7 | **Categorías y formatos**: colecciones con chip y filtro por 5 proporciones, buscador sin tildes | Playwright: «pulpa» → 3 |
| 8 | **Dos contactos**: el del proyecto (vende) y la casa (produce) | verificado en la ficha |
| 9 | **Escape total de los datos**: un título con comillas u `onerror` no se ejecuta | test de escape + puerta `inyeccion` |
| 10 | **Esquema de entrada** (`--estricto`): formato, descripción, duración, https, ids, pósters | 7 casos probados |
| 11 | **Presupuesto de peso**: inline si cabe (cero peticiones), archivos si el catálogo crece | `--imagenes auto` |
| 12 | **Memoria**: 42 lecciones, 23 puertas, historial de corridas | `aprendizaje/*.json` |
| 13 | **Restaurable**: checkpoint con manifiesto SHA-256 y zip | `sha256sum -c` 19/19 |
| 14 | **Universal**: probado con un cliente sintético de otro rubro, otra paleta y dos proyectos | `tests/test_puertas.py` |

## 3 · Cómo se agrega un proyecto (el trámite completo)

```bash
# 1. alta: crea carpeta, piezas.json y la línea en proyectos.json
python3 motor/alta.py nuevo <slug> --nombre "Nombre" --lugar "Ciudad" --anio 2026 \
        --whatsapp "6065 1612" --resumen "una o dos frases"

# 2. datos: pósters en proyectos/<slug>/posters/ y piezas en proyectos/<slug>/piezas.json

# 3. revisión: la lista exacta de lo que falta (esto es lo que se le pide al proyecto)
python3 motor/alta.py revisar <slug>
```

Cuando `revisar` dice **«listo para compilar y auditar»**:

```bash
python3 motor/galeria.py --config clientes/altura/casa.json \
  --proyectos clientes/altura/proyectos.json \
  --piezas clientes/altura/proyectos/<slug>/piezas.json \
  --salida salidas/altura_motor --estricto          # 12 s
python3 motor/aprende.py --sitio salidas/altura_motor \
  --piezas clientes/altura/proyectos/<slug>/piezas.json
```

**Qué se le pide al proyecto:** nombre, lugar, año, resumen, WhatsApp (opcional, con código de
país), portada, y por cada vídeo: título, descripción de ≥ 25 caracteres, colección, formato
real, duración medida, 2-6 etiquetas, un fotograma JPG y el enlace https del máster.
Todo está en `ALTA_DE_PROYECTO.md`, listo para enviar.

**Qué NO hay que pedirle ni tocar:** el diseño, el CSS, las rutas, el `sitemap`, el schema, ni una
línea de código. Esa es la diferencia entre una herramienta y un desarrollo a medida.

## 4 · Arquitectura en una página

```
        DATOS                        MOTOR                          SALIDA
  casa.json          ┌──────────────────────────────┐      index.html + 82 páginas
  proyectos.json ───▶│ validar → compilar → auditar │────▶ assets/t · assets/og
  piezas.json        │ 12 s · sin red · determinista│      robots · sitemap · _informe
  posters/           └──────────────┬───────────────┘
                                    │ 23 puertas
                          ┌─────────▼─────────┐
                          │ aprendizaje/      │  42 lecciones · historial
                          └───────────────────┘
```

| Archivo | Líneas | Responsabilidad |
|---|---|---|
| `motor/galeria.py` | 884 | valida, mide, compone, escribe |
| `motor/plantilla.html` | 731 | el diseño, con 51 huecos `{{ASI}}` |
| `motor/aprende.py` | 510 | las 23 puertas + la memoria |
| `motor/tests/test_puertas.py` | 267 | 23 roturas + 7 casos de esquema + escape |
| `motor/alta.py` | 211 | alta y revisión de proyectos |

**Tres decisiones que sostienen todo:** todo dato entra escapado (`esc()`), todo texto sale del
cliente (si falta, la puerta falla), y el vídeo no se copia — se sirve por URL.

## 5 · Las 23 puertas

`tokens · indice · video · descarga · historia · tags · titulos · duracion · posters · peso ·
base64 · seo · sitemap · movil · accesible · secretos · plantilla · inyeccion · textos · paginas ·
proyectos · schema · version`

Cada una tiene su porqué escrito en `motor/aprendizaje/reglas.json` y **su rotura en los tests**.
Una puerta que nunca ha fallado no es una puerta: las 23 fallan cuando deben.

## 6 · Números medidos

| Métrica | Valor |
|---|---|
| Compilación | **12 s** (81 piezas, 405 imágenes escritas) |
| Salida | 83 páginas · 8,4 MB |
| `index.html` | 1,65 MB autocontenido (modo inline) |
| Auditoría | 23 puertas · código de salida 1 si hay falla |
| Tests | 23 roturas + 7 casos de esquema + 1 de escape, verdes |
| Memoria | 42 lecciones en 4 categorías |
| Restauración | 19 archivos · `sha256sum -c` 19/19 OK |
| Dependencias | **Python 3 + Pillow**. Nada más. |

## 7 · Requisitos y despliegue

- **Python 3.10+ y Pillow** para compilar. El sitio publicado no necesita nada: es HTML, CSS, JS
  y JPG.
- **Host estático** cualquiera (bucket, CDN, Netlify, un Apache). No hay backend, no hay base de
  datos, no hay cookies.
- **Vídeo**: cualquier URL https que responda `Range` y CORS. Hoy: Drive.
- **Tiempo de publicación de un proyecto nuevo**: minutos de datos, 12 segundos de máquina.

## 8 · Seguridad

- Todo texto del cliente pasa por `html.escape` en un solo punto; el índice `__PIEZAS__` escapa
  `<`, `>` y `</` para que no cierre su propio `<script>`.
- URLs validadas: solo `https`, y `javascript:`/`data:text/html` se rechazan en `--estricto`.
- Sin llaves en el HTML: la puerta `secretos` busca `sk-`, `AIza`, `ghp_`, `Bearer` y rutas
  `/home/`. Las llaves viven en `checkpoint_v1/boveda/`, fuera de los sitios publicados.
- Sin cookies, sin analítica de terceros, sin formularios: no hay datos personales que custodiar.

## 9 · Límites conocidos (dichos sin adorno)

1. **El peso del `index.html` crece con el catálogo** si va en modo `inline`. Con `--imagenes
   archivos` el HTML baja a ~200 KB y aguanta catálogos grandes; el techo real (200/500 piezas)
   todavía no se ha medido con datos.
2. **No hay CMS**: los datos se editan en JSON. Para ALTURA FILMS es una ventaja (versionable,
   auditable); para un cliente que quiera editar solo, haría falta una capa encima.
3. **No aloja vídeo**: depende de que el máster esté en Drive (o donde sea) con CORS y Range.
4. **No hay buscador del lado del servidor**: filtra en el navegador, instantáneo hasta unos
   cientos de piezas.
5. **Un estilo**: hay una plantilla. Sumar un segundo diseño es trabajo de plantilla, no de motor.
6. **Sin analítica**: no mide visitas. Se decidió así a propósito; se puede añadir sin cookies.

## 10 · Cómo se verifica hoy (en 3 comandos)

```bash
python3 motor/tests/test_puertas.py                    # 23 puertas ven 23 roturas
python3 motor/aprende.py --sitio salidas/altura_motor \
        --piezas clientes/altura/proyectos/fresas/piezas.json   # 23 OK
cd checkpoint_v4 && sha256sum -c manifiesto_sha256.txt # 19/19
```

---

### Lo que esta herramienta demuestra

Que un catálogo audiovisual serio no necesita plataforma: necesita **datos bien pedidos**,
**puertas que no perdonen** y **una salida que el buscador entienda**. La casa ya tiene las tres.
Cada proyecto que entre después es una carpeta, ocho datos y una revisión que dice qué falta.
