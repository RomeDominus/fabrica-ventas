# «POV: HAY FRESA ENERO» · EL CORTO
### 18,7 s · faceless · silent-first · en cuatro formatos
*Rodado y montado el 17 de diciembre de 2026. Másters en `salidas/fresas/`.*

---

## 1. La idea

**Una persona abre el congelador en enero y hay fresa.** No se ve la cara ni la cocina: se ve
la mano y la fruta, como si el que mira fuera el que cocina. En 18 segundos se explica de
dónde viene, cómo se congeló, cuánto rinde y cómo se pide — **sin decir casi nada**.

Es ficción de forma (el POV), no de contenido: todo lo que aparece en pantalla está en
`MARCA.md` (precios, rendimiento, WhatsApp, Poás). Nada de clientes, años ni plazos.

**Por qué este molde y no otro** (ver `TENDENCIAS_2026.md`):
faceless **114 K** vs 67 K de mediana · POV **107 K** vs 48 K · **<40 caracteres hablados**
123 K vs 68 K · duración mediana TikTok **16 s** · el cierre pide **guardar**, porque guardar
y compartir pesan más que el «me gusta».

---

## 2. Guion técnico (lo que está montado)

| # | t (s) | Plano | Rótulo en pantalla | Voz |
|---|---|---|---|---|
| 1 | 0,00 – 2,21 | **macro** (fresa escarchada) | `POV: HAY FRESA EN ENERO` | «Hay fresa en enero.» |
| 2 | 2,21 – 4,83 | **congelada** (bolsa / fruta congelada) | `SE CONGELÓ EL MISMO DÍA` | — |
| 3 | 4,83 – 7,25 | **manos** (mano recogiendo) | `DEL CAMPO, TEMPRANO` | — |
| 4 | 7,25 – 9,88 | **pulpa** (cucharada cayendo) | `3 CUCHARADAS` | — |
| 5 | 9,88 – 12,71 | **batido** (leche y hielo en el vaso) | `LECHE Y HIELO. NADA MÁS` | — |
| 6 | 12,71 – 15,33 | **heladeria** (vaso servido) | `≈₡414 EL VASO` | «Guardá este video.» |
| 7 | 15,33 – 18,67 | **tarjeta de cierre** | `GUARDÁ ESTE VIDEO` + **6065 1612** + web + «precios base + IVA» | — |

**Caracteres hablados: 38** (dos frases). **Rótulos: 6.** **Cortes: 6 en 15 s** → un corte
cada 2,5 s, que es el ritmo que aguanta el scroll sin marear.

### Estilo de rótulo
`estilo="sub"`: subtítulo grande **sin caja**, con sombra, para que parezca nativo y no un
anuncio. Se descartó la caja de dato porque en 18 s con seis rótulos la pantalla se llenaba
de rectángulos.

### Audio
- Música propia de la casa (`musica.wav`), a **0,16** de volumen bajo la voz y a **0,42**
  donde no hay voz.
- Dos frases de la voz de marca (ElevenLabs), sin acelerar (regla de la casa).
- Normalizado a **−14,9 LUFS** y pico **−1,4 dBTP** medido en los cuatro másters.

---

## 3. Los cuatro másters (todos con el mismo montaje, encuadre propio)

| Archivo | Tamaño | Duración | Uso |
|---|---|---|---|
| `FRESAS_pov_congelador_18s_9x16.mp4` | 1080×1920 · 7,06 MB | 18,67 s | **nativo**: TikTok, Reels, Shorts, estados |
| `FRESAS_pov_congelador_18s_16x9.mp4` | 1280×720 · 4,09 MB | 18,46 s | web, YouTube, presentaciones |
| `FRESAS_pov_congelador_18s_1x1.mp4` | 1080×1080 · 4,52 MB | 18,67 s | feed cuadrado |
| `FRESAS_pov_congelador_18s_4x5.mp4` | 1080×1350 · 5,44 MB | 18,67 s | feed vertical (el que más ocupa en IG) |

**No se recorta un máster para hacer otro**: el 9:16 se monta del recorte vertical del rodaje
y el 16:9, 1:1 y 4:5 salen del máster horizontal con su propio encuadre y su propia tarjeta.
Los cuatro se midieron: **−14,9 LUFS**, pico **−1,4 dBTP**, y las **24 cajas de rótulo**
(6 por formato) quedaron **dentro de la zona segura** de su formato (comprobado contra
`ZONA` de `rotular.py`, archivo `fresas/build/pov*_rotulos.json`).

### Zonas seguras usadas
- **9:16**: rótulo entre y=290 y y=840 (la columna de iconos de TikTok empieza en 840); raíl
  derecho libre hasta x=880.
- **16:9**: márgenes 48 px arriba/abajo.
- **1:1 / 4:5**: margen del 8 % y rótulo apoyado al tercio inferior, sin barra de botones.

---

## 4. Por qué este corto sí puede funcionar

| Regla 2026 | Cómo se cumple aquí |
|---|---|
| Gancho en ≤1,5 s, sin intro | el primer fotograma ya es macro + `POV: HAY FRESA EN ENERO` |
| Silent-first | 6 rótulos; la voz solo repite lo esencial |
| Faceless / POV | solo manos, fruta y vaso; ninguna cara |
| Hablar poco | 38 caracteres en todo el vídeo |
| 15-20 s | 18,7 s |
| Cierre que pide guardar | tarjeta `GUARDÁ ESTE VIDEO` con el WhatsApp |
| Un solo CTA de negocio | 6065 1612, sin checkout, precios base + IVA |
| Serie | es el episodio **1** de «Del congelador» (ver `KIT_VIDEO_EXITOSO.md`) |

---

## 5. Lo que se midió y lo que no

- **Medido:** duración por conteo de fotogramas, resolución, LUFS y pico reales, geometría de
  cada caja de rótulo, legibilidad a ojo en hoja de contacto (`fresas/qa_visual/SHEET_pov_4formatos.jpg`).
- **No medido:** rendimiento real en plataforma (no hay cuenta publicando todavía). Cualquier
  promesa de alcance sería inventada.
- **Lo que hay que mirar siempre:** la hoja de contacto. El QA automático de la casa mide
  contraste del rótulo, **no** si el dato se lee sobre la franja de foto (lección 9).

---

## 6. Reproducir

```bash
python3 fresas/rodar_fresas.py macro congelada manos pulpa batido heladeria
python3 fresas/montar_fresas.py pov          # 9:16
python3 fresas/montar_fresas.py pov_16       # 16:9
python3 fresas/montar_fresas.py pov_11       # 1:1
python3 fresas/montar_fresas.py pov_45       # 4:5
rm -f fresas/build/corte_*.mp4 fresas/build/*_mudo.mp4 fresas/build/*_mix.wav \
      fresas/build/*_final.wav fresas/build/shot_*.mp4
```
*(Los intermedios pesan ~4 MB por formato: se borran en el mismo bucle o el taller se va del
techo de 128 MB. Los mapas de profundidad ahora se cachean en `/tmp`, no en el taller.)*
