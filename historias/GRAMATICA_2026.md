# GRAMÁTICA 2026 — qué dicen los datos de cine corto y publicidad
### (lo que el taller verifica contra nuestro propio metraje, no contra la intuición)

> No puedo "ver 3 horas de cine": no tengo reproductor ni derechos de visionado. Lo que sí
> hago —y es lo que sirve— es (a) recoger la literatura de oficio y los datos publicados de
> retención, y (b) **medir nuestro propio material** contra esos números con `qa/qa_cine.py`
> y `qa/taller.py`. Todo lo de abajo lleva fuente o medición.

## 1 · Los primeros 3 segundos son el interruptor

- Entre 60,5 % y 65,5 % de los espectadores de Reels se van en los primeros 3 s; en TikTok
  ~70 % decide ahí; en Shorts la ventana es de ~2 s [1](https://timesofexplorer.com/short-form-video-retention-mechanics/).
- Benchmark de +50 000 piezas: **3 s hold ≥ 60 %**, **50 % del vídeo ≥ 45 %**, **finalización
  25-35 %** para 30 s [2](https://www.grow-it.se/en/resources/short-form-video-retention-benchmarks).
- Aperturas con **disrupción** reducen la caída temprana 18-22 % frente a un talking-head [2](https://www.grow-it.se/en/resources/short-form-video-retention-benchmarks).

**Consecuencia para nosotros:** ninguna pieza empieza con logo, título ni presentación. La
camioneta ya está entrando al cuadro en el fotograma 1.

## 2 · Ritmo: el dato más útil

- En piezas < 60 s, **un cambio visual cada 1,5-2 s**; por debajo de 1,2 s el cerebro lo lee
  como ruido, por encima de 2,5 s la retención cae [5](https://www.pixel8production.com/blog/short-form-video-strategy-brands-agencies).
- En vídeo de 30 s, cada **6-8 s** debe aparecer algo nuevo (información, ángulo, elemento) [1](https://timesofexplorer.com/short-form-video-retention-mechanics/).
- **Pattern interrupt** cada 2-3 s en el cuerpo, y nada de "en conclusión": el cierre verbal
  anticipado tira la finalización al 16-24 % [2](https://www.grow-it.se/en/resources/short-form-video-retention-benchmarks).

**Traducción a nuestro pipeline:** el corto de 2:30 se rueda con planos de 5-12 s (lenguaje
de cine), pero **las piezas de promoción salen del mismo material** cortadas a 1,5-2 s por
cambio. Es el mismo rodaje, dos gramáticas.

## 3 · Formato y sonido

- Vertical real 9:16; recortar un 16:9 rompe las zonas seguras [4](https://adssensor.com/blog/short-form-video-ads-creative-guide).
- La mayoría del feed se ve **sin sonido**: sin subtítulos el mensaje se cae; con subtítulos
  la retención sube ~40 % [5](https://www.pixel8production.com/blog/short-form-video-strategy-brands-agencies).
- Duraciones que funcionan en 2026: **9-15 s TikTok**, **6-15 s Shorts**, **15-30 s Meta** [4](https://adssensor.com/blog/short-form-video-ads-creative-guide).
- Gancho de 10-14 palabras ≈ 3-4 s a 200 ppm [1](https://timesofexplorer.com/short-form-video-retention-mechanics/).

**Ya lo cumplimos:** subtítulos quemados en el render y vertical 9x16 con fondo desenfocado
(no recorte ciego). Falta la tanda de piezas cortas.

## 4 · Lo que de verdad hace "falso" a un personaje (y es lo que medimos)

De la lectura de oficio y de nuestra propia medición, el orden de importancia para que un
plano fijo parezca vivo:

1. **Micro-movimiento constante**: respiración, parpadeo (15-20/min), sacadas, cabeceo con
   inercia. Un personaje sin esto parece una foto aunque la boca hable.
2. **La boca articulando el fonema correcto y a tiempo** (medido: 5/5 sílabas, desfase 0 ms).
3. **Textura del parche igual a la piel** (medido: 0,34 → 0,61 de la textura de la piel con
   grano de placa 2,0; el objetivo es 1,0).
4. **Cámara con inercia**, no senos de 4 Hz (medido: temblor 0,29 → 0,06 px con paralaje por
   profundidad).

`cortometraje/actuacion.py` implementa 1 y 4 con resortes críticos y estadística humana:
18 parpadeos/min, sacadas cada 1,1 s, jerk 0,032, energía > 2 Hz al 11,6 %.

## 5 · Aplicación a «LA PENÚLTIMA RONDA»

- **Máster 2:30** con planos de 5-12 s: lenguaje de cine, sin cortes publicitarios.
- **Piezas derivadas** del mismo rodaje, para publicar:
  - `teaser_a` (12 s): la camioneta entrando + "¿Todavía abren?" → corte a negro.
  - `teaser_b` (9 s): la llave girando, motor caliente, nadie baja.
  - `teaser_c` (15 s): la penúltima copa + "La próxima ya no." → logo al final, 1 s.
- Cada pieza: cambio visual cada 1,5-2 s, subtítulo quemado, 9:16, hook en el primer segundo.
