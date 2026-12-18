# Checkpoint v2 · el motor y sus clientes

**Qué es.** La foto restaurable del sistema tal como quedó después del cambio de forma: el kit
dejó de ser white label y pasó a ser un motor sin marca + una carpeta por cliente. El v1 guardó
el taller de fresas; este guarda la herramienta.

**Qué hay aquí.**

| Carpeta | Qué es |
|---|---|
| `motor/` | `galeria.py`, `plantilla.html`, `aprende.py`, `aprendizaje/` (39 lecciones + historial con 17 reglas) |
| `clientes/` | `fresas/` (81 piezas, 81 pósters) y `_plantilla/` (el esqueleto con marcas de agua) |
| `salidas/altura_motor/` | la entrega publicada: `index.html` 1,63 MB + `thumbs/` + `robots.txt` + `sitemap.xml` |
| `salidas/altura_motor.zip` | la misma entrega para subir a un host estático (1,4 MB) |
| `manifiesto.json` / `manifiesto_sha256.txt` | cada archivo con su tamaño y su hash |

**Qué NO hay aquí, a propósito.** Las llaves, los `.env` y los ids de Drive siguen en
`checkpoint_v1/boveda/` (17 archivos, `sha256sum -c` 16/16 OK). No se duplican para no tener dos
copias de un secreto que se desincronizan. El zip PRIVADO lleva el manifiesto de esa bóveda.

**Restaurar.**

```bash
unzip CHECKPOINT_v2_PRIVADO.zip && cd checkpoint_v2
sha256sum -c manifiesto_sha256.txt          # deben salir todos OK
python3 motor/galeria.py --config clientes/fresas/marca.json \
                         --piezas clientes/fresas/piezas.json \
                         --salida /tmp/prueba
python3 motor/aprende.py --sitio /tmp/prueba --piezas clientes/fresas/piezas.json
# esperado: 17 OK · 0 AVISO · 0 FALLA y el HTML de 1,63 MB
```

**Verificar que el zip público no lleva ids.** El constructor hace la prueba solo: coge 12 ids
reales al azar de `fresas/build/archivo_drive.json` y los busca dentro de cada archivo de texto
del `CHECKPOINT_v2_PUBLICO.zip`. Hoy: **12 probados, 0 encontrados**.

**Estado de la entrega.** `salidas/altura_motor/` reemplaza a `salidas/web/` como entrega de
fresas: mismo contenido (81 piezas, 29 destacadas), 1,63 MB contra 1,54 MB, y añade `robots.txt`
y `sitemap.xml` que la anterior no traía. `salidas/web/` se queda como estaba dentro del v1.
