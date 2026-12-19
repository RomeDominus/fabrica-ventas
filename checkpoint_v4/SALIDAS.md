# Las salidas

| Carpeta | Estado | Qué es |
|---|---|---|
| `altura_motor/` | **la entrega** | la compila `motor/galeria.py`: **83 páginas** (portada de la casa + 1 proyecto + 81 piezas), `assets/`, `robots.txt`, `sitemap.xml`, `_informe.json` |
| `fresas/` | taller | guiones y los 2 MP4 que quedan en disco (no se borran a mano: `archivar.py`) |
| `kit_caf-de-finca-de-liberia/` | material | kit de otro proyecto |

## Dentro de la entrega

```
altura_motor/
├── index.html              1,65 MB · proyectos, filtros, buscador, visor
├── proyecto/<slug>/        1 página · CollectionPage + ItemList
├── pieza/<slug>/           81 páginas · vídeo, ficha, migas, VideoObject
├── assets/t/               miniaturas 360 y 152 px (2,2 MB)
├── assets/og/              900×473 para compartir (3,6 MB)
├── robots.txt · sitemap.xml   83 URLs reales con <video:video>
└── _informe.json           versión, hash de entradas, modo, avisos
```

Regla: **una salida no se edita a mano.** Si algo está mal, se corrige el dato en
`clientes/fresas/` y se vuelve a compilar. La carpeta es un producto, no una fuente.

```bash
python3 motor/galeria.py --config clientes/altura/casa.json \
                         --proyectos clientes/altura/proyectos.json \
                         --piezas clientes/altura/proyectos/fresas/piezas.json \
                         --salida salidas/altura_motor --estricto
python3 motor/aprende.py --sitio salidas/altura_motor \
                         --piezas clientes/altura/proyectos/fresas/piezas.json
python3 motor/tests/test_puertas.py
cd salidas/altura_motor && python3 -m http.server 8040 --bind 0.0.0.0
```

`salidas/web/` se borró el 19-dic: era una copia idéntica de `checkpoint_v1/web/` (mismo
sha1) y quedó registrada en `LIMPIEZA_2026-12-18.json`.
