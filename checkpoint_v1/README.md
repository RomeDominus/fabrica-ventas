# CHECKPOINT v1 · Taller de vídeo + galería web

**Fecha:** 18 de diciembre de 2026 · **Estado:** sistema cerrado, galería lista para publicar.
**Contenido:** todo lo necesario para retomar el trabajo mañana o para arrancar otro cliente
con el mismo motor. **Nada se perdió: las llaves y los ids están guardados en `boveda/`.**

---

## Qué hay acá

| Carpeta / archivo | Qué es | Se comparte con terceros |
|---|---|---|
| `CEREBRO_MAESTRO.md` | **La memoria completa**: sistema, decisiones, datos de marca, estado, y las 37 lecciones al pie de la letra | Sí (salvo los ids, ver abajo) |
| `INVENTARIO_SECRETOS.md` | Índice de credenciales: dónde está cada llave y para qué sirve, sin escribir los valores | **No** |
| `boveda/` | **Copia de todas las llaves, tokens, ids de Drive y credenciales.** Con hashes SHA-256 | **Nunca** |
| `white_label/` | El sistema convertible en otro cliente: generador, plantilla, formulario de datos, paso a paso | Sí |
| `fuente_taller/` | Código y datos del taller de vídeo (montaje, rótulos, auditoría, catálogo, galería) | Sí |
| `web/` | La galería construida: `index.html` (1,54 MB), `thumbs/`, `robots.txt`, `sitemap.xml`, `DESPLIEGUE.md` | Sí |
| `manifiesto.json` | Inventario con hash y peso de cada archivo de este checkpoint | Sí |
| `CHECKPOINT_v1_PRIVADO.zip` | Todo, **incluida la bóveda** | **Nunca** |
| `CHECKPOINT_v1_PUBLICO.zip` | Lo mismo **sin** `boveda/`, sin `INVENTARIO_SECRETOS.md`, sin `web/index.html`, sin `archivo_drive.json` / `catalogo.json` / `matriz_formatos.json` / `indice_drive.json` / `drive_*.json` y con los ids que salían en la prosa reemplazados por `<ID_DE_DRIVE>` | Sí |

## Cómo se retoma

```bash
cd /home/user
python3 fresas/galeria_web.py          # regenera salidas/web/ desde los datos
cd salidas/web && python3 -m http.server 8010   # ver en http://localhost:8010
```

## Cómo se verifica la bóveda

```bash
cd /home/user && sha256sum -c checkpoint_v1/boveda/manifiesto_sha256.txt
```

## Lo que quedó pendiente (detalle en el cerebro, Parte 6)

1. Re-renderizar 9 carteles con el rótulo diminuto (`razon05–10`, `nos43–45`).
2. Publicar la galería (zip a Netlify/Cloudflare; en Vercel desactivar *Deployment Protection*).
3. Comprar el dominio y actualizar `canonical` / `og:url` / `sitemap.xml`.
4. Decidir si los MP4 se sirven desde `videos/` del hosting en vez de Drive.

## Comprobación de que el zip público está limpio

```bash
# 12 ids reales al azar contra el contenido del zip: tienen que dar 0
unzip -p CHECKPOINT_v1_PUBLICO.zip | grep -c "<ID_DE_DRIVE>"   # >0: quedan marcas
```

## Qué se borró del workspace (y qué no)

Se eliminaron solo cosas regenerables: `__pycache__/` y `.pyc`. **Ningún archivo de datos,
ninguna llave y ningún vídeo se borró.** El respaldo viejo `archivo_drive.bak.json` no se
eliminó: se movió a `boveda/fresas/` como historial.

Candidatos a borrar más adelante, por si se quiere hacer espacio (no se tocaron porque no son
regenerables y no estorban): `salidas/GALERIA.html` (5,6 MB) y `salidas/PANEL_VIDEOS.html`
(5,5 MB), dos vistas previas anteriores a la galería actual.

## Regla que no se rompe

**Ninguna llave, token o id sale de `boveda/`.** Si hay que entregar el checkpoint, se entrega
`CHECKPOINT_v1_PUBLICO.zip`. Si hay que rotar una llave, se actualiza el archivo original y su
copia, y se regenera el manifiesto de hashes.
