# Checkpoint v3 · el motor que se indexa

**Qué es.** La foto restaurable del sistema después del 19-dic: el P0 cerrado (escape, esquema,
textos, tests, versión) y la capa SEO (categorías, página por pieza, schema, sitemap real).

**Qué hay aquí.** Código, memoria, plantilla del cliente y los documentos. **No hay pósters ni
sitio compilado**: eso vive en `clientes/fresas/posters/` y `salidas/altura_motor/`, y se
reconstruye en 12 segundos. El checkpoint pesa 0,28 MB a propósito.

| Ruta | Qué es |
|---|---|
| `motor/galeria.py` | el generador v2 (770 líneas) |
| `motor/plantilla.html` | el diseño con 51 huecos (701 líneas) |
| `motor/aprende.py` | las 23 puertas (504 líneas) |
| `motor/tests/test_puertas.py` | 23 roturas + 6 casos de esquema + escape (252 líneas) |
| `motor/aprendizaje/reglas.json` | 42 lecciones, 23 checks, 4 categorías |
| `clientes/_plantilla/` | el esqueleto para un cliente nuevo |
| `ARQUITECTURA.md` · `arquitectura.svg` | el plano, con la sección 11 del 19-dic |
| `checkpoint_v2_constructor.py` · `limpieza_workspace.py` | cómo se arma y cómo se limpia |

**Restaurar y verificar** (sin datos de fresas: el cliente de prueba es sintético):

```bash
unzip CHECKPOINT_v3.zip && cd checkpoint_v3   # o: cd fabrica_ventas/checkpoint_v3
sha256sum -c manifiesto_sha256.txt            # 17/17 OK
python3 motor/tests/test_puertas.py           # 23 puertas verdes sobre un cliente que no es fresas
```

Con los datos del cliente (carpeta `clientes/fresas/` del workspace):

```bash
python3 motor/galeria.py --config clientes/fresas/marca.json \
                         --piezas clientes/fresas/piezas.json \
                         --salida salidas/altura_motor --estricto
python3 motor/aprende.py --sitio salidas/altura_motor --piezas clientes/fresas/piezas.json
# esperado: 89 páginas · 23 OK · 0 AVISO · 0 FALLA
```

**Las llaves no están aquí.** Siguen en `checkpoint_v1/boveda/` (17 archivos, 16/16 OK).
