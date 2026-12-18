# Los clientes

Un cliente es **una carpeta**. No hay ninguna marca dentro del motor: si se borra esta carpeta,
el motor sigue funcionando y no sabe a quién servía.

```
clientes/
├── _plantilla/          el esqueleto. Se copia, se reemplaza todo, se borra el "_leeme"
│   ├── marca.json
│   ├── piezas.json
│   └── posters/ejemplo.jpg
└── fresas/              el cliente que ya está en producción
    ├── marca.json       ALTURA FILMS · Fresas de Costa Rica
    ├── piezas.json      81 piezas (29 destacadas)
    └── posters/         81 JPG
```

## Sumar un cliente

```bash
cp -r clientes/_plantilla clientes/<cliente>     # 1. el esqueleto
# 2. editar marca.json y piezas.json — nada de la plantilla puede quedar
# 3. subir los pósters a clientes/<cliente>/posters/
python3 motor/galeria.py  --config clientes/<cliente>/marca.json \
                          --piezas clientes/<cliente>/piezas.json \
                          --salida salidas/<cliente>/
python3 motor/aprende.py  --sitio salidas/<cliente> --piezas clientes/<cliente>/piezas.json
```

La auditoría tiene una regla solo para esto: `Sin texto de plantilla` da **FALLA** si el sitio
todavía dice `NOMBRE DE LA MARCA`, `ejemplo.cr`, `0000 0000`, `<ID>` o cualquiera de las otras
marcas del esqueleto. Copiar y olvidar deja de ser un accidente posible.

## Lo que entra en los datos y lo que no

**Entra**: lo que el cliente publica o dijo por escrito. Colores de su marca, textos que aprobó,
precios que están en su sitio, el WhatsApp que contesta.

**No entra**: testimonios que nadie dio, cifras redondeadas «para que se vea mejor», planes de
voz, años de trayectoria sin comprobar, ni una frase de otro cliente. El motor no redacta;
si falta un texto pone uno neutro y la auditoría lo cobra.

> Caso concreto y ya pagado: 41 frases se descartaron en el taller de fresas por no estar en el
> sitio de la marca. La marca gana más callando un dato que inventándolo.

## El caso fresas, para mirarlo como ejemplo

- **81 piezas**, 29 destacadas y 52 de archivo. Colecciones: RAZÓN, HISTORIA, SPOT, POV, PRODUCTO.
- **Cinco formatos por pieza** cuando la pieza lo permite: `9:16`, `16:9`, `4:5`, `1:1`, `2:3`.
  Un mismo título en cinco formatos es **una** pieza (lección 38), no cinco.
- **Los MP4 no están aquí**: viven en Drive y se sirven por URL (`STREAM_DRIVE`). Los pósters sí,
  porque son la miniatura y pesan 40 kB.
- **11 MB** de carpeta de cliente → **1,63 MB** de sitio publicado.

## Lo que no se hace

- **No se mezcla material entre clientes.** Las fresas no aparecen en la galería de otro. Si un
  cliente quiere reutilizar una pieza, se copia el archivo a *su* carpeta y se declara ahí.
- **No se borra un MP4 a mano.** Se mueve con `fresas/archivar.py`, que primero lo registra.
  Si el MP4 desaparece, la pieza desaparece del panel (lección 12).
- **No se toca la carpeta del cliente desde el motor.** El motor lee y escribe en `salidas/`.
