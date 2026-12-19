# Cómo aprende

Una plantilla repite. Un motor que aprende **no vuelve a romperse en el mismo sitio**. Eso es
todo lo que hay aquí: un archivo de memoria, un auditor que aplica lo aprendido y una forma de
sumar una lección que no se pierda.

```
motor/aprendizaje/
├── reglas.json      QUÉ sabemos: las 42 lecciones, cada una con quién la aplica
└── historial.json   QUÉ PASÓ: las últimas 50 corridas, con sus 23 resultados
```

## Las cuatro formas de cumplir una lección

Cada lección de `reglas.json` declara quién la aplica. No todas pueden ser automáticas, y
fingir que sí es peor que admitirlo.

| `quien` | Qué significa | Cuántas |
|---|---|---|
| `motor` | el generador lo hace solo, sin que nadie se acuerde | 9 |
| `auditor` | `aprende.py` lo verifica después de generar | 9 |
| `humano` | es criterio de persona; ninguna máquina lo decide | 6 |
| `video` | es del taller de vídeo: se guarda para cuando el motor haga vídeo | 18 |

Ejemplos de cada una:

- **motor** — «el dato se escapa en el borde» (40): `esc()` es una línea en el generador y
  ninguna pieza de cliente puede volverse código. Una lección que se cumple sola es la que
  no hay que recordar.
- **auditor** — «el contraste se mide, no se declara» (17): `r_posters` calcula la desviación de
  luminancia de cada póster y descarta los planos.
- **humano** — «una puerta que nunca ha fallado no es una puerta» (18): hay que provocar la falla
  a propósito. Ningún script sabe si la probaste.
- **video** — «−14 LUFS integrado» (5): se cumplió en el taller con `ffmpeg`, no en la galería.
  Queda escrito para el día que el motor mueva vídeo.

Las 18 de vídeo están guardadas a propósito aunque hoy no se apliquen. Un motor que solo recuerda
lo que ya sabe hacer nunca crece.

## Las puertas se prueban rompiendo el sitio

Una puerta que nunca ha fallado no es una puerta (lección 18). `tests/test_puertas.py`
construye un cliente sintético —otra paleta, otra tipografía de datos, **sin fresas y sin
Drive**—, compila el sitio y después rompe una cosa por vez: token, índice, vídeo, descarga,
título repetido, póster inexistente, `onerror` inyectado, JSON-LD roto, página de pieza
borrada…

```bash
python3 motor/tests/test_puertas.py     # 23 roturas, 6 casos de esquema, 1 de escape
```

Si una regla no ve su rotura, el test se cae. Y como el cliente de prueba no es fresas, el
mismo archivo demuestra que el motor no memorizó ningún cliente (criterio P1 del blueprint).

## Sumar una lección

```bash
python3 motor/aprende.py --aprender "El mismo título en cinco formatos es UNA pieza, no cinco."
```

Queda en `reglas.json` con número, fecha y hora. El número nunca se reutiliza: si la lección 12
se cae, hay un hueco, y el hueco también es información.

Después hay dos caminos, y elegir bien es la mitad del trabajo:

1. **Si una máquina puede verificarlo**, se escribe una regla en `CHECKS` de `aprende.py`. La
   lección pasa de `humano` a `auditor` y deja de depender de la memoria de alguien.
2. **Si no**, se queda como lección escrita y se le pone `quien: "humano"`.

Una regla nueva son tres cosas: una función `r_algo(html, piezas, ctx) -> (estado, detalle)`, una
línea en `CHECKS` y un `por_que` en `reglas.json`. Nada más. El contador de OK/AVISO/FALLA y el
historial se actualizan solos.

```python
def r_algo(html, piezas, ctx):
    """Por qué existe esta regla, en una línea, para el que venga después."""
    if algo_malo:
        return FALLA, "qué pasó, con los ids concretos"
    return OK, "qué se comprobó"
```

Tres reglas de higiene para escribir una regla:

- **Que falle cuando debe.** Una regla que nunca ha dado FALLA no está probada (lección 18).
  Antes de confiar en ella, se rompe el sitio a propósito y se mira si la ve.
- **Que diga el id, no el número.** «3 piezas sin póster: FRESAS_d12, …» se puede arreglar;
  «3 piezas sin póster» obliga a buscar.
- **Que no tumbe la auditoría.** Una excepción dentro de una regla se reporta como AVISO y las
  otras 16 siguen corriendo. Una regla rota no puede esconder las demás.

## El historial

Cada corrida guarda fecha, sitio, número de piezas, peso del HTML, los 23 resultados y el
detalle de cada uno. Se recortan a las últimas 50: **la memoria crece, el archivo no**.

Eso permite preguntas que antes había que contestar de memoria:

```bash
# ¿qué falló más veces en toda la historia del cliente?
python3 - <<'PY'
import json, collections
h = json.load(open("motor/aprendizaje/historial.json"))
c = collections.Counter(d["regla"] for r in h["corridas"] for d in r["detalle"] if d["estado"] != "OK")
print(c.most_common())
PY
```

Si una regla lleva diez corridas sin dar problemas, se puede endurecer (bajar el umbral de peso,
subir el mínimo de etiquetas). Si una regla da AVISO en cada corrida, o el cliente está mal o la
regla está mal: las dos cosas se arreglan, ninguna se ignora.

## Lo que este motor todavía no sabe

Escrito aquí para que no se confunda con lo que ya hace:

- Nada de vídeo: no mide loudness, ni contraste de rótulos en el fotograma, ni compone formatos.
  Las 18 lecciones de `video` esperan.
- No redacta. Los textos entran por `marca.json`; si falta uno, pone una frase neutra y la
  auditoría lo cobra.
- No sube nada a Drive ni publica. Genera una carpeta y se detiene.
- No mide si el texto es bueno. Mide si el texto existe, cuenta de qué trata y cabe.

La lección 34 —«subir el cuerpo es decir menos, no partir más»— es la que ningún script va a
poder aplicar. Por eso está escrita.
