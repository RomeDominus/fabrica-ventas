# Alta de un proyecto · qué datos se piden

Esta es la hoja que se le manda a un proyecto nuevo. **Si estos datos llegan, el sitio se
publica solo**: se compila en 12 segundos y las 23 puertas lo revisan. Si falta algo,
`python3 motor/alta.py revisar <slug>` dice exactamente qué es.

---

## 1 · Del proyecto (una vez)

| Campo | Qué se pide | Ejemplo | Obligatorio |
|---|---|---|---|
| `nombre` | El nombre público, como debe aparecer | `Fresas de Costa Rica` | **sí** |
| `lugar` | Ciudad o zona del rodaje | `Poás de Alajuela` | sí |
| `anio` | Año del proyecto | `2026` | sí |
| `resumen` | Una o dos frases de qué trata | «81 piezas rodadas y montadas en Poás…» | **sí** |
| `contacto.whatsapp_url` | WhatsApp **con código de país** | `https://wa.me/50660651612` | no |
| `contacto.whatsapp_texto` | Cómo se muestra | `Pedidos · WhatsApp 6065 1612` | no |
| `portada` | Un fotograma representativo (JPG) | `posters/portada.jpg` | sí |

Si el proyecto no tiene WhatsApp propio, **se omite el campo**: la ficha muestra solo
«Produce: ALTURA FILMS». No se inventa un número ni se recicla el de otro.

## 2 · De cada pieza (una por vídeo)

| Campo | Qué se pide | Regla |
|---|---|---|
| `id` | Identificador único | sin espacios ni tildes · `FRESAS_d03_23s_9x16` |
| `titulo` | Cómo se llama la pieza | texto plano, ≤ 90 caracteres |
| `desc` | De qué trata, en una frase | **≥ 25 caracteres** (si no, la puerta falla) |
| `coleccion` | A qué grupo pertenece | `El oficio`, `El producto`… (agrupa y filtra) |
| `formato` | Proporción real del máster | `9:16` `16:9` `4:5` `1:1` `2:3` |
| `segundos` | Duración **medida** | número > 0 · no se copia del nombre del archivo |
| `tags` | 2 a 6 palabras de búsqueda | `["merma", "desperdicio", "fresa"]` |
| `poster` | Un fotograma JPG del propio vídeo | ≥ 720 px de ancho · **no plano** |
| `stream` | URL https del vídeo | Drive `drive.usercontent.google.com/download?id=…&export=download` |
| `descarga` | URL de descarga o ficha | `https://drive.google.com/file/d/<ID>/view` |
| `destacada` | `true` si va en la vitrina | el resto cae al archivo |

Sobre el vídeo: tiene que servirse con **`Range`** y **CORS** (`access-control-allow-origin: *`)
para que el reproductor del navegador pueda buscar dentro del archivo. El endpoint de Drive que
empieza con `drive.usercontent` cumple las dos; el `/uc?export=download` **no** (redirige y
rompe la reproducción).

## 3 · De los pósters (el detalle que más se olvida)

- **Un JPG por pieza**, sacado del propio vídeo (no un logo, no una foto de banco).
- Si el póster es plano (desviación de luminancia < 20 sobre gris, o sea un color liso), **la pieza
  no se publica**: se ve como un rectángulo vacío. Mejor fuera que feo.
- Vertical 1080×1920 para `9:16`; el formato real para lo demás. El motor genera de ahí la
  miniatura de 360 px, la de 152 px y el `og:image` de 900×473.
- Nombres de archivo sin espacios ni tildes.

## 4 · Cómo se carga (3 comandos)

```bash
# 1. crear el proyecto: carpeta, piezas.json y su línea en proyectos.json
python3 motor/alta.py nuevo <slug> --nombre "Nombre" --lugar "Ciudad" --anio 2026 \
        --whatsapp "6065 1612" --resumen "una o dos frases"

# 2. pegar los pósters en clientes/altura/proyectos/<slug>/posters/
#    y llenar clientes/altura/proyectos/<slug>/piezas.json

# 3. revisar qué falta (la lista exacta para pedirle al proyecto)
python3 motor/alta.py revisar <slug>
```

Si `revisar` dice «listo para compilar y auditar», se compila y se publica:

```bash
python3 motor/galeria.py --config clientes/altura/casa.json \
  --proyectos clientes/altura/proyectos.json \
  --piezas clientes/altura/proyectos/<slug>/piezas.json \
  --salida salidas/altura_motor --estricto
```

## 5 · Plantilla para llenar

```json
{
  "slug": "nombre-corto",
  "nombre": "Nombre público del proyecto",
  "lugar": "Ciudad o zona",
  "anio": 2026,
  "resumen": "Una o dos frases que cuenten de qué trata. Mínimo 60 caracteres para que la página se indexe con texto propio.",
  "contacto": {
    "whatsapp_url": "https://wa.me/50600000000",
    "whatsapp_texto": "Pedidos · WhatsApp 0000 0000"
  },
  "portada": "posters/portada.jpg",
  "piezas": "proyectos/nombre-corto/piezas.json"
}
```

Y el `piezas.json` del proyecto:

```json
{"piezas": [{
  "id": "PROYECTO_p01_15s_9x16",
  "titulo": "Título de la pieza",
  "desc": "De qué trata la pieza, en una frase que se entienda sin verla.",
  "coleccion": "Serie uno",
  "formato": "9:16",
  "segundos": 15.0,
  "tags": ["etiqueta1", "etiqueta2"],
  "poster": "posters/PROYECTO_p01_15s_9x16.jpg",
  "stream": "https://drive.usercontent.google.com/download?id=<ID>&export=download",
  "descarga": "https://drive.google.com/file/d/<ID>/view",
  "ficha": "https://drive.google.com/file/d/<ID>/view",
  "destacada": true
}]}
```

## 6 · Lo que no se pide, porque no se inventa

Años de trayectoria, clientes con nombre, testimonios, cifras de rendimiento, horarios de
atención. Si no está publicado o no lo dio el proyecto por escrito, no entra. El motor no
redacta: si falta un texto, pone uno neutro y **la auditoría lo cobra**.
