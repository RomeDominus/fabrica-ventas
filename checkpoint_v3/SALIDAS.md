# Las salidas

| Carpeta | Estado | Qué es |
|---|---|---|
| `altura_motor/` | **la entrega** | la compila `motor/galeria.py`: 89 páginas (portada + 7 categorías + 81 piezas), `assets/`, `robots.txt`, `sitemap.xml`, `_informe.json`. 8,3 MB |
| `fresas/` | taller | guiones y los 2 MP4 que quedan en disco (no se borran a mano: `archivar.py`) |
| `kit_caf-de-finca-de-liberia/` | material | kit de otro proyecto |

## Dentro de la entrega

```
altura_motor/
├── index.html              1,65 MB · categorías, filtros, buscador, visor
├── categoria/<slug>/       7 páginas · CollectionPage + ItemList
├── pieza/<slug>/           81 páginas · vídeo, ficha, migas, VideoObject
├── assets/t/               miniaturas 360 y 152 px (2,2 MB)
├── assets/og/              900×473 para compartir (3,6 MB)
├── robots.txt · sitemap.xml   89 URLs reales con <video:video>
└── _informe.json           versión, hash de entradas, modo, avisos
```

Regla: **una salida no se edita a mano.** Si algo está mal, se corrige el dato en
`clientes/fresas/` y se vuelve a compilar. La carpeta es un producto, no una fuente.

```bash
python3 motor/galeria.py --config clientes/fresas/marca.json \
                         --piezas clientes/fresas/piezas.json \
                         --salida salidas/altura_motor --estricto
python3 motor/aprende.py --sitio salidas/altura_motor --piezas clientes/fresas/piezas.json
python3 motor/tests/test_puertas.py
cd salidas/altura_motor && python3 -m http.server 8040 --bind 0.0.0.0
```

`salidas/web/` se borró el 19-dic: era una copia idéntica de `checkpoint_v1/web/` (mismo
sha1) y quedó registrada en `LIMPIEZA_2026-12-18.json`.
