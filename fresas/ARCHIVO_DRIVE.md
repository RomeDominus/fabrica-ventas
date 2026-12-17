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

## Archivado el 17-dic-2026 — bloques C, D, E y F (43-61)

Las dieciséis piezas del tramo final están en Drive, con póster local y auditoría PASS.
El taller se queda en 90 MB porque cada MP4 se borra **después** de subirlo y de guardar
su tamaño y su miniatura (`fresas/archivar.py`).

| Pieza | Peso | Drive | Qué es |
|---|---|---|---|
| `FRESAS_d47_15s_9x16` | — MB | `11K8MNbV5OlY8xaYukxqEITfZAddONKO6` | 47 · v2 con pie de contacto |
| `FRESAS_d48_15s_9x16` | — MB | `1ygWxv0JU1aq0d7MwYDWUY0eFx6C-MenZ` | 48 · hora pico en la soda |
| `FRESAS_d50_15s_9x16` | 5.64 MB | `1PKAPkwnvUcciOfctk0OaLE9MNkMsEiJ1` | 50 · el postre de cinco minutos |
| `FRESAS_d56_30s_9x16` | 10.61 MB | `186kVGSM2tlbEB1P5UPO_CrPVnMvx_UYy` | 56 · para cafeterías que llevan cuenta |
| `FRESAS_d60_15s_9x16` | 5.12 MB | `16B_Kg2ugOYjO9_iCAxnBV62u8v9U9TV2` | 60 · la ruta de la entrega |
| `FRESAS_d61_15s_9x16` | 5.34 MB | `1RG0EWsK3Ds24AEWbs9dHExx83WyEe4t9` | 61 · que no falte |
| `FRESAS_nos46_8s_9x16` | 2.61 MB | `1gL6vB7VL0SME_TJPoGiTKCwNvn45YRVN` | 46 · 14 onzas por vaso |
| `FRESAS_nos49_8s_9x16` | 3.01 MB | `1dc1l1N_P7SiAHbnsIpA1f6vlfSE9j-hF` | 49 · para el pan del domingo |
| `FRESAS_nos51_8s_9x16` | 3.06 MB | `11diWHLmb9efJk0gK8ij5ezLxn2vG8dwB` | 51 · solo fruta |
| `FRESAS_nos52_8s_9x16` | 3.0 MB | `1nniA_H06tDaOyUpkBrUVfRnKRTEK2YN5` | 52 · llega congelada |
| `FRESAS_nos53_8s_9x16` | 3.3 MB | `1zo2rrfsy82b3T5HZ2NEH8-ZGrhuFU-7C` | 53 · nada de checkout |
| `FRESAS_nos54_8s_9x16` | 2.91 MB | `1d4SUtuxpXkd-baXvL1PSCIoUJeW_TBuR` | 54 · hecha aquí |
| `FRESAS_nos55_8s_9x16` | 2.46 MB | `1SvW6RQUMo2U3OZ3GZsw_qEP4mVTmEMPy` | 55 · habla con alguien |
| `FRESAS_nos57_8s_9x16` | 2.39 MB | `1Uw9PbZ8OmdsjZYwh_c7y0-daClqzf3kU` | 57 · guardá este video |
| `FRESAS_nos58_8s_9x16` | 2.91 MB | `1jZnsnYHZR4CaRgSFzx8NQ9mDlrFGP2U2` | 58 · el nombre completo |
| `FRESAS_nos59_8s_9x16` | 2.71 MB | `10DXBwP7AexjZxsJ5ddNlYoyOrLyG4N3j` | 59 · para el vecino de Poás |

El detalle medido de cada una (loudness, true peak, contraste por caja, rótulos) está en
`fresas/build/auditoria.json`; las hojas de contacto, en `fresas/qa_visual/`.


## Matriz de formatos (17-dic-2026) — un máster, cinco salidas

Los cinco formatos por pieza, con lo medido en el archivo final (no en el proyecto).
La hoja para el cliente es `salidas/PACK_FORMATOS.html`.

| Pieza · formato | Resolución | Duración | Loudness | Peso | Drive |
|---|---|---|---|---|---|
| 47 · 9:16 | 1080×1920 | 15.5 s | -14.18 LUFS | 5.77 MB | `11K8MNbV5OlY8xaYukxqEITfZAddONKO6` |
| 47 · 4:5 | 1080×1350 | 15.5 s | -14.17 LUFS | 4.33 MB | `1_8nH1xvysoIrusTDatBlY0idb1cMMO7M` |
| 47 · 1:1 | 1080×1080 | 15.5 s | -14.18 LUFS | 3.59 MB | `1UB8Zz7PemXSTOc8qmmfzxjsCmCex6Bnv` |
| 47 · 16:9 | 1280×720 | 15.3 s | -14.18 LUFS | 3.19 MB | `1H_ebd16Dk1GozxM2bcRdWfunJFgIbYPU` |
| 47 · 2:3 | 1080×1620 | 15.5 s | -14.18 LUFS | 4.86 MB | `1FrU9ithq7V2Onc1ljdO44zmNVk7k-pY0` |
| 56 · 9:16 | 1080×1920 | 29.0 s | -14.17 LUFS | 10.61 MB | `186kVGSM2tlbEB1P5UPO_CrPVnMvx_UYy` |
| 56 · 4:5 | 1080×1350 | 29.0 s | -14.18 LUFS | 8.07 MB | `14ZpzJpvzFaTqNXqgKVKUyeVNSQM3ASyQ` |
| 56 · 1:1 | 1080×1080 | 29.0 s | -14.18 LUFS | 6.69 MB | `1rub7IlHQrFERUgEjBG4-LMhi4-rjb_FZ` |
| 56 · 16:9 | 1280×720 | 28.8 s | -14.15 LUFS | 5.68 MB | `1i63R1hWSovCUSTN2FUgnGosxebcYvTpS` |
| 56 · 2:3 | 1080×1620 | 29.0 s | -14.17 LUFS | 9.09 MB | `1ICPqVbWrTJrIMiwam0xZOfvHDM8ItU-o` |
| 60 · 9:16 | 1080×1920 | 15.2 s | -14.13 LUFS | 5.12 MB | `16B_Kg2ugOYjO9_iCAxnBV62u8v9U9TV2` |
| 60 · 4:5 | 1080×1350 | 14.7 s | -14.16 LUFS | 4.0 MB | `1b5Ws9BsEgu0rhO_d5vTaCmeYPFw63E5N` |
| 60 · 1:1 | 1080×1080 | 14.7 s | -14.16 LUFS | 3.49 MB | `1Ynmq8_8jW6rKDXXQubLz4i94Gb99-0Ed` |
| 60 · 16:9 | 1280×720 | 14.5 s | -14.16 LUFS | 3.37 MB | `1TN-7OiLzi1JsOll_ghsogGz_WyRG3z6b` |
| 60 · 2:3 | 1080×1620 | 14.7 s | -14.14 LUFS | 4.38 MB | `1MsF62-8ooLm-oGJzJdlQXZJvmxq_EzQN` |
| 51 · 9:16 | 1080×1920 | 8.5 s | -14.31 LUFS | 3.06 MB | `11diWHLmb9efJk0gK8ij5ezLxn2vG8dwB` |
| 51 · 16:9 | 1280×720 | 8.5 s | -14.15 LUFS | 1.34 MB | `1en-qub0Nlsc2RYjQoLwNHpLS6a7DJwhu` |
| 52 · 9:16 | 1080×1920 | 8.5 s | -14.22 LUFS | 3.0 MB | `1nniA_H06tDaOyUpkBrUVfRnKRTEK2YN5` |
| 52 · 16:9 | 1280×720 | 8.5 s | -14.2 LUFS | 1.61 MB | `1cB0Z21KDdIphnQw_wwmVXCLBEP4Yb7k0` |
