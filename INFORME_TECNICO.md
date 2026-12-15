# Informe técnico — Fábrica de vídeo vertical
**Fecha:** 15 de diciembre de 2026 · **Estado:** operativa · **Coste de cómputo:** 0 $

---

## 1. Resumen

La fábrica produce una pieza publicitaria completa —guion, voz, material real, montaje,
subtítulos, portada, formatos de cada red y hoja de publicación— en **~2,5 minutos** de máquina
y **0 $**. Hoy no añadí funciones: **arreglé dos fallos que hacían que la pieza se viera peor
en el móvil de lo que era en el archivo.** Los dos se descubrieron midiendo, no opinando.

| Métrica | Antes | Ahora | Norma |
|---|---|---|---|
| Sonoridad integrada | −16,5 LUFS | **−14,0 LUFS** | ≈ −14 LUFS (plataformas) |
| Pico real | −4,5 dBFS | **−2,2 dBFS** | ≤ −1 dBTP |
| Subtítulo (borde inferior) | 250 px | **1 344 px** | ≥ 540 px de margen |
| Marca de agua (desde arriba) | 80 px | **278 px** | ≥ 270 px de margen |

---

## 2. Mejora 1 — Sonoridad de entrega

**El fallo.** La pieza medía −16,5 LUFS. Al lado del vídeo siguiente en el feed suena un 20 %
más floja, y con auriculares el espectador lo nota como «audio mal grabado».

**Lo que dice la industria** (investigado hoy, no supuesto):

- El objetivo de entrega para redes es **−14 LUFS integrados con pico real ≤ −1 dBTP**;
  YouTube normaliza hacia ese punto y solo **baja** lo que viene alto, no sube lo bajo.
- Entregar por encima (−9 LUFS) no da volumen: la plataforma lo baja igual y además has
  perdido transitorios por el limitador.
- El techo de −1 dBTP no es sonoridad, es **margen para el re-encode** del móvil: un archivo
  a −0,1 dBFS puede recortar tras convertirlo a AAC.

Fuentes: [Valmera — LUFS targets](https://valmera.io/tools/audio-loudness-targets),
[MediaScaleUp — loudness standards](https://mediascaleup.com/post/a-practical-guide-to-audio-loudness-standards-for-video-video),
[TrackGleam — master for TikTok/Reels](https://trackgleam.com/learn/master-for-tiktok-reels-shorts).

**La solución** — `workers/audio_master.py`:

1. `medir()` lee LUFS integrado y pico real con `ebur128` (el medidor de referencia).
2. `normalizar()` hace **dos pasadas** de `loudnorm`: la primera mide, la segunda aplica con
   `linear=true` y los valores medidos. Una sola pasada en modo dinámico **cambia la dinámica
   de la voz**; así solo se aplica ganancia.
3. Se **vuelve a medir** el resultado. Si no se acercó al objetivo, se descarta el archivo
   nuevo y se queda el original: la mejora tiene que ser demostrable, no declarada.
4. El audio se recodifica aparte con `-c:v copy`: **el vídeo no se toca** (cero pérdida extra).

**Resultado medido:** −16,3 → **−14,0 LUFS** (+2,3 dB), pico −2,2 dBFS. El QA recibe ahora un
bloque `sonoridad` con `lufs` y `pico`, así que una pieza mal nivelada no puede aprobarse.

---

## 3. Mejora 2 — Zona segura (lo que más se nota y nadie mira)

**El fallo.** Los subtítulos iban a 250 px del borde inferior. Ahí exactamente es donde
TikTok pone el usuario, el texto del post, el audio y la barra de navegación: **el subtítulo
quedaba debajo de la interfaz**. La marca de agua iba a 80 px: debajo de las pestañas.
Los créditos, a 154 px del suelo: invisibles.

**Lo que dice la industria.** Para 1080×1920, la intersección segura de TikTok, Reels y Shorts:

| Borde | Margen | Qué lo ocupa |
|---|---|---|
| Arriba | 180–288 px | pestañas Following/Para ti, cámara, buscador |
| Abajo | 380–672 px | usuario, texto del post, sonido, navegación, CTA de anuncio |
| Derecha | 120–205 px | avatar, me gusta, comentar, guardar, compartir |
| Izquierda | 44–65 px | recorte de pantallas |

Referencia práctica: **los subtítulos van entre el 55 % y el 70 % de la altura del cuadro**, y
la última línea nunca a menos de 400 px del suelo. En anuncios el margen inferior crece al 35 %.

Fuentes: [Vidova — safe zones 2026](https://vidova.ai/blog/instagram-reels-tiktok-youtube-shorts-safe-zones),
[Karaoke Captions — caption safe zones](https://karaokecaptions.com/caption-safe-zones/),
[Cadenus — TikTok safe zone en píxeles](https://cadenus.io/resources/blog/tiktok-safe-zone/).

**La solución** — `workers/diseno.py`, constante `SEGURIDAD` y función `zona_segura(W, H)`:

```
vertical   arriba 14,5 %  abajo 28,5 %  derecha 19 %  izquierda 5,6 %
horizontal arriba  6,0 %  abajo 10,0 %  derecha  5 %  izquierda 5 %
```

Todo el texto quemado se ancla a esa zona: subtítulos a 1 344 px (70 % de la altura real),
marca de agua a 278 px, créditos del cierre subidos a la banda segura. **Un solo archivo sirve
para las tres apps sin recolocar nada.**

---

## 4. Cómo se comprueba (esto es lo que hace que valga)

Ninguna de las dos mejoras se aceptó «porque el código está bien». Cada una tiene medición:

```
[Audio] -16.3 → -14.0 LUFS  (+2.3 dB) · pico -2.2 dBFS
[QA pre-render] 2 clips descartados por encuadre
[Tira QA] salidas/spot_..._qa.jpg        ← 6 fotogramas para mirar con los ojos
[QA] APTO · 92/100 · fallos: [...]
```

Y la tira visual existe porque el QA numérico **no ve** lo que sí ve un ojo: fue la tira la que
delató un plano de granos repetido y trozos de subtítulo cortando en «DE LA».

---

## 4.b Entrega en TODOS los formatos (no solo el vertical)

Una pieza que solo sale en 9:16 obliga al cliente a reencuadrar. Ahora el máster vertical se
deriva a los cuatro formatos que de verdad se publican, y **cada uno se vuelve a medir**:

| Formato | Resolución | Uso | Peso | Sonoridad |
|---|---|---|---|---|
| 9:16 (máster) | 1080×1920 | Reels · TikTok · Shorts | 9,0 MB | −14,0 LUFS · −2,2 dBFS |
| 4:5 | 1080×1350 | Feed Instagram / Facebook | 6,2 MB | −14,0 LUFS · −2,2 dBFS |
| 1:1 | 1080×1080 | Anuncios y catálogo | 5,2 MB | −14,0 LUFS · −2,2 dBFS |
| 16:9 | 1920×1080 | YouTube · web | 5,0 MB | −14,0 LUFS · −2,2 dBFS |

**Por qué la sonoridad no cambia:** el audio se **copia** (`-c:a copy` cuando no hay
normalización pendiente) y solo se reencoda el vídeo. Medido en los cuatro, no deducido.

**Regla de encuadre, corregida hoy.** El primer intento rellenaba 4:5 y 1:1 con el vídeo
desenfocado, y se veía blando y sucio: de un vertical a 4:5 **sobra alto**, así que lo correcto
es recortar. El relleno desenfocado se reserva para saltos grandes de proporción (vertical → 16:9,
3,2×), donde recortar sí destruiría la imagen:

```
proporcion = (W/H) / (ancho/alto original)
proporcion > 2.0  → fondo desenfocado + vídeo centrado
si no             → recorte centrado
```

Hoja de comprobación visual: `salidas/COMPARATIVA_FORMATOS.jpg` (los cuatro lado a lado, mismo
fotograma, para ver de un vistazo que en ninguno se corta texto).

---

## 4.c Autopiloto: la fábrica trabaja sola

`fabrica_ventas/autopiloto.py` vigila `/home/user/cola/` y produce cada encargo sin que nadie
pulse nada. Se arranca una vez y queda en bucle:

- **Presupuesto propio**: si el workspace pasa de **105 MB**, se detiene y lo dice, en vez de
  llenarlo (es el fallo que reventó la sesión anterior).
- **Rotación**: deja solo el último paquete en `salidas/auto/`; lo anterior se respalda fuera.
- **No repite ni se atasca**: cada encargo se mueve a `cola/hechos/` con su registro, y un
  encargo que falla se marca `.error` y el bucle sigue con el siguiente.
- **Rastro con hora** en `/home/user/logs/autopiloto.log`.

### Resultado de la primera tanda automática (sin que nadie pulse nada)

| Encargo | Tiempo | Audio | QA |
|---|---|---|---|
| Servicio de motos · Moto Liberia | 89 s | −16,5 → −14,0 LUFS · pico −2,0 | APTO 95 |
| Panadería artesanal · Pan de Casa | 119 s | −15,3 → −14,0 LUFS · pico −2,9 | APTO 92 |
| Gimnasio de barrio · Fuerza Liberia | 119 s | −16,4 → −14,0 LUFS · pico −2,1 | APTO 95 |
| Ferretería de barrio · Ferretería Central | 124 s | −16,0 → −14,0 LUFS · pico −2,4 | **APTO 95 · 0 fallos** |

Cada una salió con sus 4 formatos, portadas, guion y hoja de publicación.

**Tres fallos que solo aparecen cuando algo corre solo, y que ya están corregidos:**

1. **El QA juzgaba el audio de antes de normalizar** → marcaba un pico que ya no existía.
   Ahora el QA recibe el pico del archivo final y, además, se le prohíbe reinterpretar los
   campos que el sistema calcula (`lufs_ok`, `pico_ok`, `formato_correcto`). Llegó a decir que
   −2,1 estaba «por encima» de −1,5. Un LLM no debe hacer aritmética con signos.
2. **La rotación borraba paquetes sin respaldar.** Ahora solo libera cuando el espacio no
   alcanza para el siguiente encargo, y lo avisa en el registro.
3. **La recogida de archivos iba por nombre** y los acentos rompían la coincidencia
   (`panadería` → `panader-a`). Ahora recoge por fecha de creación.

Para encargar una pieza nueva basta con dejar un JSON en la cola:

```json
{"producto": "panadería artesanal en Liberia", "publico": "familias del barrio",
 "tono": "cálido, de casa", "duracion": 20, "cta": "Llevá el pan caliente a tu casa",
 "marca": "Pan de Casa", "handle": "@pandecasa", "paleta": "cafe",
 "claim": "Horneado a las cuatro de la mañana"}
```

---

## 5. Arquitectura vigente

```
brief (producto, público, tono, duración, marca, paleta)
  │
  ├─ 8 especialistas · NVIDIA NIM + Cloudflare Workers AI · JSON obligatorio
  │     guionista → psicólogo → dialoguista → [guardarraíl de cifras] →
  │     arte → fotografía → editor → VFX → QA
  ├─ material real: Pexels + Pixabay intercalados (licencia comercial, se acredita)
  ├─ [QA pre-render] ratio ±5 % → fuera lo que no encaja en el cuadro
  ├─ voz es-CR (edge-tts) + tiempos exactos por línea (ffprobe)
  ├─ montaje FFmpeg: planos, tipografía cinética, grano, viñeta, zoom con deriva
  ├─ [audio_master] −14 LUFS / −1,5 dBTP, dos pasadas medidas
  ├─ portada con titular + marca de agua + barra de progreso + cierre con CTA
  ├─ [QA] numérico + sonoridad + tira de 6 fotogramas (bloqueante, 1 repetición)
  └─ paquete: 9:16 / 4:5 / 1:1 / 16:9 + portadas + GUION.md + PUBLICAR.md
```

**Fallback real, no decorativo:** si un proveedor tarda, falla o devuelve algo que no es JSON,
el router pasa al siguiente (validación en `charla()`, no en el rol). Si el guion se pasa de
duración, se alarga la pieza **antes que cortar la voz a mitad de frase**, y el QA evalúa contra
la duración aceptada, no contra la imposible.

---

## 6. Última producción (cifras reales)

| Dato | Valor |
|---|---|
| Archivo | `salidas/spot_caf-de-finca-de-liberia_v1.mp4` |
| Duración · formato | 32,2 s · 1080×1920 · 30 fps |
| Sonoridad | −14,0 LUFS · pico −2,2 dBFS |
| QA | APTO · 92/100 · único fallo: duración 2,2 s sobre lo pedido (voz más larga; avisado, no oculto) |
| Roles | 8/8 con JSON válido (NVIDIA 4 · Cloudflare 4) |
| Material | Pexels + Pixabay, 2 clips descartados por encuadre |
| Paquete | 4 formatos + miniatura YouTube + portada 9:16 + GUION.md + PUBLICAR.md |
| Tiempo de máquina | ~2,5 min · **0 $** |

---

## 7. Proveedores: veredicto de ingeniero (no de catálogo)

| Proveedor | Estado | Papel |
|---|---|---|
| **Cloudflare Workers AI** | funcionando | cerebro base, 10.000 neuronas/día |
| **NVIDIA NIM** | funcionando | segundo cerebro; **hay que apagar el razonamiento** (`enable_thinking:false`) o se come los tokens pensando |
| **Pexels + Pixabay** | funcionando | material real con licencia comercial |
| **edge-tts** | funcionando | voz `es-CR` sin coste |
| GitHub Models | **retirado por GitHub el 30-jul-2026** | descartado, ningún token lo revive |
| Modal · R2 · GPU spot | vetados por ti | piden tarjeta / GPU |

---

## 8. Lo que mejoraré después (investigado, priorizado, sin humo)

1. **Gancho en los primeros 2 s.** Hoy la portada ocupa 2,4 s. La evidencia de vídeo corto dice
   que la decisión de seguir viendo se toma antes; hay que montar el gancho **sobre imagen en
   movimiento** con el titular encima, no en una tarjeta quieta. Coste: 0 $, cambio de montaje.
2. **Relevancia del material.** En esta pieza coló un plano de mapa con juguetes que no pega con
   café. El buscador por palabras es lo más débil del sistema; la mejora es puntuar los clips con
   el propio modelo de visión y descartar los que no empatan con el guion. Coste: 0 $, más lento.
3. **Contadores animados** (dato científico subiendo de 0 al valor). Requiere prohibir cifras
   inventadas: solo con datos verificados del brief.
4. **Voz más humana.** F5-TTS/Chatterbox necesitan GPU: aparcado por ti, no lo reabro.
5. **Paralaje 3D** tipo Google Fotos: gratis pero 1–3 min por plano en CPU. Se puede medir antes
   de prometerlo.

---

## 9. Limitación honesta que sigue en pie

El sistema **no compra tiempo de calidad**: si el material de archivo no tiene un plano bueno del
producto real, el mejor montaje no lo inventa. Lo que sí garantiza es que **no salga una pieza
rota**: encuadre correcto, subtítulos legibles, audio al nivel de la industria, y una tira de
fotogramas para que un humano lo mire antes de publicar. Eso es exactamente lo que se cobra.

---

## 10. Actualización 15-dic-2026 · el corto deja de ser «fotos con zoom»

### Qué se rechazó y por qué
La v1 (`ULTIMA_RONDA_PURGATORIO_16x9.mp4`) eran ocho fotogramas con zoom y voz en off. Se veía
limpia y no se movía por dentro: **no era cine**. Se conserva como referencia, no como entrega.

### Qué se construyó encima
1. **Paralaje 2.5D real** (`animar.separar` + `animar.paralaje`): GrabCut separa sujeto y fondo,
   el hueco se rellena con `inpaint` TELEA, y las dos capas se mueven a velocidades distintas
   (sujeto ~2,4× el fondo) con deriva de cámara en mano y respiración del pecho cada 4,2 s.
   Fondo ligeramente desenfocado → falsa profundidad de campo.
2. **Labios sincronizados sin GPU**: la apertura la manda la envolvente RMS del propio audio de
   esa réplica. Mandíbula con rampa suave (sin costura), cavidad pintada con la sombra real del
   sujeto y banda de dientes arriba. Tres planos con diálogo propio: 8,0-10,4 s, 20,8-22,6 s,
   44,8-46,6 s.
3. **Parpadeo** cada 3,4 s con desfase por plano, relleno con la piel del párpado.
4. **Guion con argumento y giro** (`cortometraje/GUION_LITERARIO.md`): 8 réplicas entre MARA y
   EL HOMBRE; la última línea, «Vos tampoco», reescribe las anteriores.
5. **Subtítulos quemados** para que el diálogo se pueda seguir sin audio.

### Lo que NO se pudo hacer (sin adornos)
- **LivePortrait, Wav2Lip, SadTalker, F5-TTS: imposibles aquí.** No hay `torch`, no hay
  `transformers`, no hay GPU. Cualquier promesa de lipsync neuronal en este entorno es mentira.
- **Pedirle la boca abierta al generador de imágenes no funciona**: regenera el grano de toda la
  imagen y a veces ni abre la boca. Se descartó tras medirlo (diferencia 31/36/33 % por tercios).
- El resultado es **animación procedural 2.5D**, no captura de movimiento facial. Un primer plano
  de 6 s aguanta; un plano de 20 s hablando se notaría.

### Defectos encontrados y corregidos durante este mismo día
| Defecto | Causa | Corrección |
|---|---|---|
| Banda borrosa sobre los ojos | parpadeo con compresión 0,85 y máscara sin límite | compresión máx. 0,55 + máscara contenida en la caja del ojo |
| Cicatriz negra en el párpado | línea del párpado negra y dura | línea suave + relleno con piel espejada |
| El barman hablaba con el delantal | Haar no lo detecta y caía a una caja central | cajas de boca/ojos fijas por placa, medidas con rejilla |
| El plano general desaparecía en 9:16 | recorte a sangre de un dos-shot | ventana 4:5 sobre fondo desenfocado + barrido de cámara |
| Máster sin `+faststart` | remux pendiente | reempaquetado, arranque instantáneo en web |

### Entregables
`salidas/ULTIMA_RONDA_v2_16x9.mp4` (60,0 s, 22,5 MB) · 9:16 en el workspace · 4:5, 1:1 y 1080p en
Dropbox `/FabricaStopMotion/2026-12-15/ULTIMA_RONDA_v2/`. Ficha: `salidas/KIT_ULTIMA_RONDA_V2/FICHA_ENTREGA.md`.
Método reproducible: `cortometraje/COMO_SE_RODO_v2.md`.
