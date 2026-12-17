# Qué vive en el taller y qué queda en Drive

El taller tiene un techo duro: **128 MB**. Al pasarlo, la copia de seguridad de la sesión
empieza a dejar archivos fuera (esta vez se quedaron 21 sin guardar). La regla que queda:

> **El taller guarda lo que se está trabajando y lo que se comparte esta semana.
> Lo ya entregado y pesado vive en Drive, con su miniatura local y su enlace en la vitrina.**

Nada se pierde: cada pieza archivada sigue teniendo su ficha en `salidas/GALERIA.html`
y en `salidas/PANEL_VIDEOS.html`, con su miniatura y su botón de Drive.

## Archivado el 17-dic-2026 (83,7 MB liberados)

| Pieza | Peso | Drive | Por qué se fue |
|---|---|---|---|
| Historia 62 s — «Que no falte» 16:9 | 11,7 MB | `1UfgTg1OoMamnouvV6NTDC6PRJn_W8Cz-` | máster en Drive; la versión vertical es la que se publica |
| Historia 62 s — vertical | 20,2 MB | `1e8DequC7ZwXn3gZSU8CcWDeFwly8XPBH` | 62 s en 9:16: se re-descarga cuando haga falta |
| Spot 30 s 16:9 | 6,4 MB | `1jBNS2qmx4reyTsqK83FVYy7xgYHQ-Yka` | ídem |
| Spot 30 s vertical | 11,0 MB | `13ZFPdnJRtq34ycVHzoYpPQavOqUwYM9O` | ídem |
| Cortometraje «Mara» — Tanda 1 | 18,2 MB | 16:9 `1JqAyu0zhDY_nHUabr1g6pZhs44GLXHLJ` · 9:16 `10EuPDmi9HQ6UkV9ZCb4C5jvVAKjCZalc` | otro proyecto, cerrado |
| Mapas de profundidad del cortometraje (`cortometraje/profundidad`) | 36,4 MB | — | se recalculan con el pipeline en ~3 min |
| Placas PNG del QA (`fresas/build/qa/placa_*.png`) | 24 MB | — | `qa_fresas.py` las rehace desde `fresas/plates/*.jpg` en cada corrida |

Las miniaturas de las cinco piezas archivadas están en `salidas/poster/*.jpg` (205 KB en total).

## Qué se queda en el taller

- **Las 10 piezas de la serie RAZÓN** (29 MB) — es el trabajo vivo.
- Loop 7 s, teaser 9 s, hero 15 s y cuenta 21 s (19 MB) — las cortas se mandan por WhatsApp a diario.
- Código, guiones, marca, QA y los dos HTML (≈ 4 MB de documentos, 3,6 MB de hojas de contacto).
- Originales de las placas (`fresas/plates`, 3 MB) y la música (1,2 MB): sin ellos no se puede re-renderizar.

## Cómo recuperar una pieza

1. Abrir `salidas/GALERIA.html`, buscar la ficha y pulsar **Drive** (o usar el ID de la tabla).
2. Descargar el MP4 y dejarlo otra vez en `salidas/fresas/` con su nombre original.
3. Borrar su línea de `fresas/build/archivo_drive.json` y regenerar:
   `python3 panel.py && python3 galeria.py`. Vuelve a reproducirse dentro de la vitrina.

## Presupuesto

| | |
|---|---|
| Taller antes | 233 MB · 780 archivos |
| Taller después | **106 MB** · ~770 archivos |
| Techo | 128 MB |

Antes de añadir una tanda nueva: `du -sh --exclude=.cache .` y, si pasa de 115 MB, archivar
otra pieza con el mismo procedimiento.
