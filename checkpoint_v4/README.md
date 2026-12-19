# Checkpoint v4 · la casa y sus proyectos

**Qué cambió respecto al v3.** El sitio dejó de ser «Fresas de Costa Rica con el nombre de
ALTURA FILMS encima» y pasó a tener tres niveles: **casa → proyectos → piezas**. La casa es
ALTURA FILMS; fresas es uno de sus proyectos.

**Qué hay aquí (18 archivos, 359 KB).** Código, memoria, datos de la casa y del proyecto (sin
pósters), y los documentos. Los pósters y el sitio compilado se reconstruyen.

| Ruta | Qué es |
|---|---|
| `motor/galeria.py` | generador con `--proyectos` y `--piezas` múltiple |
| `motor/plantilla.html` | portada con rejilla de proyectos |
| `motor/aprende.py` | 23 puertas, con `proyectos` en lugar de `categorias` |
| `motor/tests/test_puertas.py` | casa sintética con **dos** proyectos |
| `clientes/altura/casa.json` | ALTURA FILMS: nombre, manifiesto, contacto, colores |
| `clientes/altura/proyectos.json` | Fresas de Costa Rica (lugar, año, resumen, contacto) |
| `clientes/altura/proyectos/fresas/piezas.json` | 81 piezas, cada una con su `proyecto` |
| `ARQUITECTURA.md` | el plano, con la §12 del cambio de nivel |

**Restaurar y verificar**

```bash
sha256sum -c manifiesto_sha256.txt      # 18/18 OK
python3 motor/tests/test_puertas.py     # 23 puertas verdes sobre una casa que no es fresas
```

Con los pósters y el sitio (workspace):

```bash
python3 motor/galeria.py --config clientes/altura/casa.json \
  --proyectos clientes/altura/proyectos.json \
  --piezas clientes/altura/proyectos/fresas/piezas.json \
  --salida salidas/altura_motor --estricto
# 83 páginas · 1 proyecto · 23 OK · 0 AVISO · 0 FALLA
```
