# Checkpoint v5 · motor universal, con alta de proyectos

**Qué es.** La foto restaurable del motor tal como queda al cerrar el 19-dic: tres niveles
(casa → proyectos → piezas), 23 puertas probadas con 23 roturas, y un comando de alta que
convierte «sumar un proyecto» en un trámite de datos.

**Qué hay aquí (sin pósters ni sitio compilado: eso se reconstruye).**

| Ruta | Qué es |
|---|---|
| `motor/galeria.py` | generador (884 líneas) |
| `motor/plantilla.html` | diseño con 51 huecos (731) |
| `motor/aprende.py` | 23 puertas + memoria (510) |
| `motor/alta.py` | alta y revisión de proyectos (211) |
| `motor/tests/test_puertas.py` | 23 roturas + 7 casos de esquema (267) |
| `motor/aprendizaje/reglas.json` | 42 lecciones · 23 checks |
| `clientes/altura/` | la casa y el proyecto fresas (datos, sin pósters) |
| `REPORTE_TECNICO.md` | qué hace y qué puede, medido |
| `ALTA_DE_PROYECTO.md` | la hoja de datos que se le manda a un proyecto |
| `ARQUITECTURA.md` · `arquitectura.svg` | el plano, con las secciones 11 y 12 |

**Verificar**

```bash
sha256sum -c manifiesto_sha256.txt      # todo OK
python3 motor/tests/test_puertas.py     # 23 puertas verdes sobre una casa que no es fresas
python3 motor/alta.py hoja              # la hoja de datos de un proyecto nuevo
```
