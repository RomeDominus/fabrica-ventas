# ALTURA FILMS · cómo se publica

Un solo archivo (`index.html`, 1.53 MB) con el CSS, el JS y
los pósters dentro. No hay dependencias: se sube y funciona.

## Carpetas que espera el HTML
```
index.html          ← la galería
thumbs/<archivo>.jpg ← pósters (ya generados, 82)
videos/<archivo>.mp4 ← los másters (descargar de Drive)
robots.txt  sitemap.xml
```

## 1 · Bajar los másters de Drive
Carpeta: https://drive.google.com/drive/folders/1go093nIMe2b3dhvBCFtZiS0g6aCKq13r
Descargar los 82 MP4 y ponerlos en `videos/` con el mismo nombre que el archivo de Drive
(p. ej. `FRESAS_d03_23s_9x16.mp4`). Si falta uno, el visor lo dice y ofrece Drive: no se rompe.

## 2 · Compartir la carpeta de Drive (opcional, para la descarga de respaldo)
Drive → clic derecho en la carpeta → *Compartir* → **Cualquier persona con el enlace → Lector**.
Sin ese paso, los botones «Abrir en Drive» piden cuenta.

## 3 · Subir
- **Vercel**: arrastrar la carpeta en vercel.com/new (static, sin build).
- **Netlify**: arrastrar la carpeta en app.netlify.com/drop.
- **Cualquier hosting**: subir por FTP. Sirve un bucket S3/Cloudflare R2 con índice público.

## 4 · Antes de publicar
1. Dominio: apuntar `alturafilms.cr` (o el que se compre) y actualizar `<link rel="canonical">`,
   `og:url` y las URLs del `sitemap.xml`.
2. Google Search Console → añadir la propiedad → enviar `sitemap.xml`.
3. Probar en móvil real: el visor y las barras de cine (tecla `c` en escritorio).

## Qué tiene dentro, por si hay que tocarlo
- **Parallax**: cinco capas con `data-depth`; la fuerza está en `pintar()`.
- **Filtros**: `data-fmt` en cada tarjeta y `data-buscar` (título + etiquetas) para el buscador.
- **Visor**: `window.__PIEZAS__` es el índice; cada ficha apunta a `videos/` y a Drive.
- **SEO**: `application/ld+json` con un `VideoObject` por pieza, `robots.txt` y `sitemap.xml`.
