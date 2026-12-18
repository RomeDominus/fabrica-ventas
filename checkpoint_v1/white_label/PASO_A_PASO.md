# PASO A PASO · de la primera llamada al sitio publicado

Tiempo real por cliente: **1 día de recolección + 2–4 horas de generación y ajuste**, más lo
que tome rodar las piezas si hay que producirlas.

---

## Fase 0 · Antes de tocar nada (30 min)

1. Abrir `FORMULARIO_DATOS.md` y mandarlo al cliente, o llenarlo en la llamada.
2. Pedir **la carpeta de Drive** con los másters y **el manual de marca** (o 3 fotos de
   referencia + el logo).
3. Confirmar tres cosas por escrito:
   - las piezas son **de dominio público** o la marca autoriza publicarlas y descargarlas;
   - la **carpeta de descargas** va a ser pública;
   - el **dominio** (quién lo compra y quién apunta el DNS).

Sin esas tres confirmaciones no se publica: son las que después generan reclamos.

## Fase 1 · Datos (1–2 h)

1. Copiar `config/marca.json` → `config/<cliente>.json` y llenarlo.
2. Copiar `datos/piezas.json` → `datos/<cliente>.json`.
3. Por cada vídeo: **medir** la duración real (`ffmpeg -i`), sacar el póster del fotograma
   que mejor cuenta la pieza, y escribir la historia en 1–2 frases.
   - El título es el gancho («La merma»), la descripción es de qué trata.
   - Los tags salen de cómo busca el cliente final, no de jerga interna.
4. Verificar que **cada póster tenga contraste**: si al verlo en miniatura no se entiende, se
   cambia el fotograma. El generador descarta los planos, pero es mejor no llegar ahí.

## Fase 2 · Generar (2 min)

```bash
python3 galeria_web.py --config config/<cliente>.json \
                       --piezas datos/<cliente>.json \
                       --salida sitio_<cliente>/
```

Salida esperada:

```
  ✓ sitio_<cliente>/index.html · 1.4 MB · 29 destacadas + 52 de archivo
  ✓ thumbs/ · robots.txt · sitemap.xml · 81 piezas
```

Si aparece `⚠ tokens sin reemplazar`, falta un campo en el JSON: se agrega y se vuelve a
correr. Si aparece `· fuera: p07 (póster ausente o plano)`, ese póster no sirve.

## Fase 3 · Probar (30 min) — no se publica sin esto

1. **Escritorio**: abrir `index.html` en Chrome. Revisar portada, filtros, buscador, visor,
   flechas del teclado, tecla `c` (barras de cine).
2. **El vídeo de verdad**: abrir una pieza y comprobar que reproduce y que la descarga baja
   el archivo con su nombre. Si no reproduce, ver «Problemas» abajo.
3. **Móvil real** (no solo el simulador): que no haya scroll horizontal y que el visor ocupe
   la pantalla.
4. **Lighthouse** en local: objetivo > 90 en rendimiento y 100 en SEO/accesibilidad.

## Fase 4 · Publicar (15 min)

1. Comprimir y subir:
   ```bash
   cd sitio_<cliente> && zip -r ../<cliente>.zip index.html robots.txt sitemap.xml thumbs/
   ```
   Arrastrar en **app.netlify.com/drop** (lo más rápido y público al instante) o
   **Cloudflare Pages → Upload assets**.
2. Si es Vercel: desactivar *Deployment Protection → Vercel Authentication*, o el enlace
   `*.vercel.app` pide iniciar sesión.
3. Apuntar el dominio y verificar `https://dominio/robots.txt`.
4. Search Console → añadir propiedad → enviar `sitemap.xml`.

## Fase 5 · Entrega (15 min)

Se entrega en un correo con:

- el enlace publicado;
- el zip del sitio (por si quieren moverlo de hosting);
- una línea con **qué se puede editar sin romper** (textos en `index.html`, piezas en el JSON);
- la fecha de la próxima tanda de piezas, si la hay.

---

## Problemas típicos y qué hacer

| Síntoma | Causa | Solución |
|---|---|---|
| El visor queda con el póster y un botón | El navegador no pudo con el MP4 (red o código) | Botón «Reproducir aquí» → abre el reproductor de Drive; o servir el MP4 desde el propio dominio |
| El vídeo no arranca pero el póster sí | La URL no es pública o no manda `video/mp4` | `curl -I` a la URL: tiene que dar `200/206` y `content-type: video/mp4` |
| La descarga abre el vídeo en vez de bajarlo | Falta `Content-Disposition: attachment` | Usar el endpoint de descarga de Drive (`export=download`) |
| No se ve la marca en el preview de la app | El preview está aislado de la red y de recursos externos | Abrir el `index.html` en un navegador normal |
| Las tarjetas salen oscuras o vacías | Pósters planos | Cambiar el fotograma; el generador ya descarta los de desviación < 20 |
| El sitio pesa > 3 MB | Pósters muy grandes | Bajar `ANCHOS`/`calidad` en `galeria_web.py` (360 y 50 para destacadas) |

## Cuándo NO usar Drive

- Si el cliente va a tener campañas con mucho tráfico (Google puede limitar descargas).
- Si necesita estadísticas de reproducción.
- Si el material es confidencial.
En esos casos: MP4 a 720p (~2–4 MB por pieza) en `videos/` del propio hosting y se publica
todo junto. El HTML ya prefiere `videos/` cuando existe.
