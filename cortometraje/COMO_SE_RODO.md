# ÚLTIMA RONDA EN EL PURGATORIO — cómo se rodó

**Blueprint:** «GUIO ROMERO» (Google Drive). Romero × Tarantino, 8 escenas, 60 s, 1970s 35 mm.
**Estado anterior:** guion escrito, cero fotogramas.
**Estado ahora:** película de 60,0 s rodada, sonorizada y exportada en 4 formatos.

| Dato | Valor |
|---|---|
| Duración | 60,0 s exactos (8 escenas × 6,5 s + título 3,5 s + créditos 4,5 s) |
| Máster | 1280×720 · 24 fps de contenedor · **paso real de 4 fps** |
| Sonoridad | −13,5 LUFS · máster normalizado en dos pasadas |
| Fotogramas | 8 generados (uno por escena), movimiento Ken Burns |
| Diálogo | 5 líneas en español, dos voces (barman / cliente) |
| Archivos | `ULTIMA_RONDA_PURGATORIO_16x9.mp4` + `KIT_ULTIMA_RONDA/` (9:16, 4:5, 1:1) |

## Las 8 escenas del guion, rodadas

| # | Escena | Técnica del guion | Cómo se hizo |
|---|---|---|---|
| 1 | El diálogo | plano secuencia | Ken Burns lento hacia dentro, 4 fps |
| 2 | El trunk shot | cámara desde el maletero | desplazamiento vertical ascendente |
| 3 | La amenaza | split diopter | push leve, foco dividido del propio fotograma |
| 4 | El mexican standoff | confrontación circular | zoom de salida (aleja y revela) |
| 5 | La explosión de violencia | slow motion | avance lento + disparo sintetizado |
| 6 | El baile de la muerte | coreografía | paneo lateral |
| 7 | El barman revelado | primer plano dramático | push hacia el rostro |
| 8 | El final sangriento | congelación + créditos | fotograma congelado de verdad |

## Tratamiento de película (todo con FFmpeg, sin plugins)

```
eq=saturation=1.22:contrast=1.14:brightness=-0.015   → Technicolor saturado
noise=alls=16:allf=t+u                              → grano
vignette=PI/4.4                                     → caída de luz en bordes
drawbox 1 px que cruza + enable mod(t,5.3)          → raya de película
velo blanco 3,5 % cada 0,37 s                       → parpadeo de proyector
zoompan a fps=4, después fps=24                     → 4 fps reales, paso de stop-motion
```

## Sonido

- **Diálogo**: `edge-tts` (`es-CR-JuanNeural` barman, `es-CR-MariaNeural` cliente), colocado
  al segundo exacto sobre la escena que le toca.
- **Disparo**: seno de 58 Hz + ruido blanco con paso bajo → cuerpo y estruendo.
- **Salpicadura**: ruido rosa filtrado entre 900 y 5200 Hz.
- **Jukebox roto**: acorde menor sintetizado con trémolo y paso bajo (diegético, por debajo
  del diálogo).
- **Mezcla**: `amix normalize=0` y luego dos pasadas de `loudnorm` → **−13,5 LUFS**.

## Decisiones honestas

1. **No hay música de verdad.** No hay generador de música en el stack: el jukebox es un acorde
   sintetizado. Se oye como altavoz viejo de bar, que es lo que pide la escena, pero no es
   *Misirlou*. Con una muestra real de surf rock cambiaría mucho.
2. **El guion pedía sangre explícita.** Los fotogramas se generaron con niebla carmesí y
   cristales suspendidos en vez de desmembramientos: el filtro de contenido bloqueó la escena 4
   con un arma apuntada y se reformuló. La estética se sostiene; el gore explícito no está.
3. **4 fps es una decisión, no un fallo.** El guion pedía 240 fotogramas a 4 fps: se respeta el
   paso, y se entrega en contenedor de 24 fps para que cualquier reproductor lo acepte.
4. **La versión vertical no recorta el cine.** El 9:16 se genera con fondo desenfocado del propio
   plano, no recortando el encuadre: así no se pierde composición en un formato que no es el suyo.

## Para rehacerlo

```bash
cd /home/user/cortometraje && python3 rodar.py horizontal   # máster 16:9
# los formatos de red salen de fabrica_ventas/workers/empaquetar.py
```
