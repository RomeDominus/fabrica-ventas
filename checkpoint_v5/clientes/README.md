# La casa y sus proyectos

**Una carpeta = una casa.** Dentro van sus proyectos, y dentro de cada proyecto sus piezas.
ALTURA FILMS es la casa; Fresas de Costa Rica es *un* proyecto suyo, no la marca del sitio.

```
clientes/altura/
├── casa.json                 la casa: nombre, claim, manifiesto, colores, contacto
├── proyectos.json            la lista de proyectos (slug, nombre, lugar, año, resumen, contacto, portada)
├── proyectos/
│   └── fresas/
│       ├── piezas.json       81 piezas, cada una con "proyecto": "fresas"
│       └── posters/          81 JPG
└── (proyectos/cafe/, proyectos/corto/… cuando tengan material)
```

## Compilar

```bash
python3 motor/galeria.py \
  --config    clientes/altura/casa.json \
  --proyectos clientes/altura/proyectos.json \
  --piezas    clientes/altura/proyectos/fresas/piezas.json \
  --salida    salidas/altura_motor --estricto
```

`--piezas` acepta **varios archivos**: uno por proyecto. Cada pieza hereda el proyecto del
nombre de su carpeta si no lo trae escrito, así que sumar un proyecto es crear una carpeta y
una línea en `proyectos.json`.

## Sumar un proyecto

1. `mkdir -p clientes/altura/proyectos/<slug>/posters` y subir los pósters.
2. `clientes/altura/proyectos/<slug>/piezas.json` con sus piezas (contrato en `motor/README.md`).
3. Agregar el objeto a `proyectos.json`: `slug`, `nombre`, `lugar`, `anio`, `resumen`,
   `contacto`, `portada`. **Solo datos reales**: si no hay WhatsApp del proyecto, se omite el
   campo y la ficha muestra solo el de la casa.
4. Compilar y auditar. La puerta `proyectos` falla si una pieza no dice a qué proyecto
   pertenece o si la portada no enlaza el proyecto.

## Qué pasa en el sitio

| Nivel | Página | Schema |
|---|---|---|
| Casa | `/` — hero, manifiesto, rejilla de proyectos, catálogo completo | WebSite + Organization + ItemList + VideoObject |
| Proyecto | `/proyecto/<slug>/` — su nombre, su lugar, su resumen, su contacto, sus colecciones y sus piezas | CollectionPage + ItemList + BreadcrumbList |
| Pieza | `/pieza/<slug>/` — vídeo, ficha, descarga, **dos contactos** (proyecto y casa) | VideoObject + BreadcrumbList |

## Lo que no se hace

- **No se mezcla material entre proyectos.** Cada pieza vive en la carpeta de su proyecto.
- **No se inventa el contacto.** Fresas tiene el suyo (6065 1612); si otro proyecto no lo da,
  la ficha solo muestra «Produce: ALTURA FILMS».
- **No se borra un MP4 a mano**: `fresas/archivar.py` primero lo registra.
