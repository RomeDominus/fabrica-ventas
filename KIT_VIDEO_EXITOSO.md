# KIT PARA QUE UN VÍDEO FUNCIONE · 2026
### El libro, el esquema y la lista de chequeo — y cómo se aplicó al corto «POV: hay fresa en enero»
*Todo lo que hay aquí se puede comprobar; nada de lo que dice del negocio está inventado.*

---

## PARTE 0 · El esquema en una página

```
  GANCHO (0-1,5 s)  →  PRUEBA (dato)  →  PROCESO (manos, textura)  →  PREMIO (servido)  →  GUARDÁ
        ↑                                                                                   ↑
  texto en pantalla desde el fotograma 1                       CTA de guardar > CTA de like
```

**Cinco preguntas antes de rodar.** Si alguna queda en «no», el vídeo no se rueda:
1. ¿El primer fotograma ya se entiende **sin sonido**?
2. ¿Hay **un dato** que se pueda repetir (precio, rendimiento, origen)?
3. ¿Hay al menos **dos planos de manos o textura**?
4. ¿Dura **entre 15 y 30 s**? (o 60-90 s si la historia aguanta entera)
5. ¿El cierre pide **guardar** y da **un solo** camino de compra?

---

## PARTE 1 · Lista de chequeo de producción

### Rodaje
- [ ] Formato nativo **9:16** con la cámara del teléfono en vertical, 1080×1920 mínimo.
- [ ] **Sin caras** salvo que la cara sea el hook (aquí: faceless).
- [ ] Grabar **sonido ambiente** 5 s por plano (bolsa, hielo, cuchara) — es el «sonido original».
- [ ] Cada plano, **4 s o más**, para poder cortar sin repetir fotograma.
- [ ] Encuadre con el sujeto en el **centro**: así el 1:1 y el 4:5 se pueden recortar sin perderlo.

### Montaje
- [ ] Corte cada **2-3 s**; nunca un plano fijo de más de 4 s.
- [ ] Primer rótulo **en el fotograma 1**, visible **≥2 s**.
- [ ] **Un** rótulo por plano. Sin dos capas de texto.
- [ ] Voz: **una o dos frases** (objetivo <40 caracteres). Sin acelerar.
- [ ] Rótulo dentro de la zona segura: vertical **y 290-840**, x 120-880.
- [ ] Cierre con la tarjeta de marca + WhatsApp **6065 1612** + «precios base + IVA».
- [ ] Audio a **−14 LUFS**, pico ≤ **−1,5 dBTP**.

### Antes de exportar
- [ ] Pasar **`python3 fresas/prueba_auditor.py`** una vez por sesión (comprueba que el
      auditor sigue cazando los tres defectos clásicos) y **`python3 fresas/auditar.py`**: aspect, LUFS, pico real, dead-air, negro,
      congelado, borde claro, zona segura, contraste medido y suelo de legibilidad.
      Código 1 = no se publica.
- [ ] Ver el vídeo **en mute**, entero, en el teléfono.
- [ ] Ver el vídeo **con el brillo al 50 %** al sol: ¿se lee el dato?
- [ ] Mirar la **hoja de contacto** de los cuatro formatos (el QA automático no ve contraste).
- [ ] Comprobar que **no se promete** nada que no esté en `MARCA.md`.

---

## PARTE 2 · Ficha de publicación del corto

### TikTok — 9:16
- **Caption:** `POV: abrís el congelador en enero y hay fresa 🍓 Se congela el mismo día en Poás, rinde ≈35 batidos de 14 oz (≈₡414 el vaso).` *(117 caracteres: la palabra buscada va primero)*
- **Hashtags (4):** `#fresacongelada #pulpadefresa #costarica #emprendimientocr`
- **Sonido:** original del rodaje.
- **Portada:** `salidas/fresas/poster/pov_hook_9x16.jpg`
- **A quién le habla:** sodas, cafeterías, heladerías, repostería.

### Instagram Reels — 9:16
- **Caption:** `Así se ve enero con fresa. 🍓 Congelada el mismo día en Poás (Costa Rica). Un pack de 5 kg rinde ≈35 batidos de 14 oz: ≈₡414 el vaso.`
- **Hashtags (5):** `#fresacongelada #pulpadefresa #batidos #costarica #poas`
- **Carrusel de apoyo:** ver Parte 4.

### Instagram feed — 4:5 y 1:1
- Usar **4:5** (`..._4x5.mp4`) para el feed; el 1:1 queda para respuesta a comentarios y
  para piezas que se vayan a reciclar en otras redes.
- Portada: `poster/pov_hook_9x16.jpg` recortada a 4:5.

### YouTube Shorts — 9:16
- **Título:** `POV: hay fresa en enero (Poás, Costa Rica)`
- **Descripción:** tres primeras líneas con la palabra buscada («fresa congelada por mayor»)
  + WhatsApp + precios base + IVA. Sin enlaces a checkout: no hay checkout.

### YouTube / web — 16:9
- `..._16x9.mp4` como pieza de web y como adjunto en el catálogo.
- Título de archivo: `fresa-congelada-poas-pov-2026.mp4`.

---

## PARTE 3 · Las variantes que se pueden sacar del mismo rodaje

| Variante | Cómo | Estado |
|---|---|---|
| 9:16 (nativo) | montaje completo | ✅ hecho |
| 16:9 | montaje propio desde el máster horizontal | ✅ hecho |
| 1:1 | recorte centrado 720×720 → 1080×1080 | ✅ hecho |
| 4:5 | recorte centrado 576×720 → 1080×1350 | ✅ hecho |
| Loop de 7 s | 2 planos sin cierre | pendiente (pieza `loop7` del taller) |

| Carrusel 6 placas | Parte 4 | ✅ hecho (`salidas/fresas/carrusel/`) |
| Placa a 2× (2160×2700) | `fresas/upscale_placas.py` (Real-ESRGAN CPU, 67 s) | ✅ probado en `pov_01_2x.jpg` |
| Versión 26 s | remates «para quién» y «cómo llega» | ✅ hecha (`..._26s_9x16` / `_16x9`) |

---

## PARTE 4 · El carrusel (lo que se guarda)

Seis placas, mismo orden que el vídeo, para que la gente guarde la información y no el vídeo:

1. `HAY FRESA EN ENERO` — foto de la fresa escarchada
2. `SE CONGELÓ EL MISMO DÍA` — bolsa / fruta congelada
3. `3 CUCHARADAS DE PULPA` — cuchara
4. `LECHE Y HIELO. NADA MÁS` — vaso
5. `≈₡414 EL VASO` — 5 kg = ≈35 batidos de 14 oz
6. `PEDIDOS: 6065 1612` — precios base + IVA · factura electrónica · atención humana

Regla: **una idea por placa**, número grande, y la placa 6 siempre igual (la firma).

---

## PARTE 5 · La serie: «Del congelador» (6 episodios)

Una serie de 6 piezas con el mismo molde crea hábito. Cada una = 1 rodaje + 4 formatos.

| # | Episodio | Dato que deja | Estado |
|---|---|---|---|
| 1 | POV: hay fresa en enero | 5 kg = ≈35 vasos ⇒ ≈₡414 el vaso | ✅ rodado |
| 2 | 3 cucharadas (receta de 20 s) | rendimiento del pack | guion listo (`GUIONES_30.md`) |
| 3 | La cuenta: ₡14.500 ÷ 35 | precio por vaso | pieza 42 ya rodada |
| 4 | Madura, no verde | criterio de selección | pieza 40 ya rodada |
| 5 | De Poás al congelador | origen y frío | pieza 39 ya rodada |
| 6 | Quién contesta | atención humana, sin call center | pieza 33 ya rodada |

Los episodios 3-6 ya existen como piezas ENCUENTRO: la serie «Del congelador» puede arrancar
reutilizándolas, sin rodar nada nuevo esta semana.

---

## PARTE 6 · Cómo se mide (y qué se hace con el número)

Se anota a los **3 días** y a los **7 días** de publicar. Una fila por vídeo.

| Métrica | Dónde | Umbral de alarma | Qué se cambia |
|---|---|---|---|
| Retención a 3 s | TikTok / IG | < 60 % | el gancho (primer plano) |
| % de vídeo visto | todas | < 50 % en pieza de 18 s | el ritmo o la duración |
| Guardados / vistas | TikTok, IG | sin guardados | el cierre (CTA) |
| Compartidos / vistas | todas | < 0,5 % | el dato (no es repetible) |
| Comentarios con pregunta de precio | todas | 0 | el rótulo del precio |
| Mensajes a WhatsApp | negocio | se pregunta al cerrar el día | el CTA |

**Regla de la casa:** un vídeo que no se guarda no se repite; uno que se guarda se convierte
en serie. Y ningún número de alcance se escribe en un documento de marca si no se midió.

---

## PARTE 7 · Errores que ya costaron una pieza (no repetir)

1. **Texto del mismo color que la barra** → invisible (pieza 36). El tip por defecto sobre
   cartel crema es **tinta**.
2. **Número oscuro sobre foto oscura** → ilegible aunque el QA diga «0 defectos». El color
   se elige midiendo la **luminancia de la franja**, con miel de reserva.
3. **Confiar solo en el QA automático** → mide contraste, no legibilidad del dato. **Hay que
   ver la hoja de contacto.**
4. **Dejar intermedios en el taller** → 4 MB por formato; el presupuesto son 128 MB.
5. **Prometer lo que no está en el sitio** (plazos, devoluciones, horarios) → prohibido.

---

*Ver también: `TENDENCIAS_2026.md` (la investigación), `CORTO_POV_CONGELADOR.md` (el guion
técnico), `CEREBRO_LO_QUE_APRENDIO.md` (las lecciones), `MARCA.md` (los datos que sí son ciertos).*
