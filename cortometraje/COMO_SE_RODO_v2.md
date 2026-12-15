# CÓMO SE RODÓ «ÚLTIMA RONDA EN EL PURGATORIO» v2

Documento de producción. Explica qué hace cada pieza, con qué parámetros y **qué no se
pudo hacer**. Sirve para repetir el trabajo con otro guion o para vender el método.

---

## 1. Por qué existe la v2

La v1 era un *book* de fotos con zoom: ocho planos quietos, cámara que se acercaba y una
voz en off. El veredicto fue exacto: «no se ve animado ni real». Faltaban las tres cosas
que hacen que un plano respire:

| Faltaba | Cómo se resolvió |
|---|---|
| Movimiento **dentro** del cuadro | Paralaje 2.5D real: sujeto y fondo separados en capas, cada uno con su propia velocidad |
| Personajes **vivos** | Labios que abren con el volumen del diálogo + parpadeo cada 3,4 s + respiración del pecho |
| Personajes que **hablan entre sí** | Guion con réplicas alternas, dos voces distintas, subtítulos quemados y montaje de contraplano |

Lo que **no** se pudo hacer: lipsync neuronal (LivePortrait, Wav2Lip, SadTalker). En este
entorno no hay `torch`, no hay `transformers` y no hay GPU. La sustitución es procedural y
está documentada abajo, sin adornos.

---

## 2. Cadena de montaje

```
placa generada (1280×720)
   └─ animar.cargar()             encuadre con recorte centrado
   └─ animar.separar()            GrabCut + inpaint  →  (sujeto BGRA, fondo limpio)
   └─ animar.desenfocar_fondo()   g blur 2-3 px al fondo → falsa profundidad de campo
   └─ animar.paralaje()           por fotograma: zoom fondo ≠ zoom sujeto + deriva + respiración
   └─ animar.abrir_boca()         si hay diálogo propio: mandíbula + cavidad + dientes
   └─ animar.parpadear()          cada (k + 7·plano) % 82 < 3  (≈ cada 3,4 s)
   └─ ffmpeg: subtítulos + grado (saturación, grano, viñeta, línea de proyector, parpadeo)
   └─ ffmpeg concat → audio (8 voces + juke + sala + neón) → loudnorm −14 LUFS
```

## 3. Parámetros que importan

**Separación de capas**
- rect GrabCut `(0.14, 0.02, 0.72, 0.97)`; cierre 25×25, apertura 9×9
- alfa `GaussianBlur 41` para que el borde no se vea
- relleno del hueco: `inpaint TELEA`, radio 9, sobre máscara dilatada 21×21

**Paralaje**
- fondo `1.02 → 1.06`; sujeto `1 + (z_fondo − 1) · 2,4 + 0,10` (se acerca el doble)
- deriva de cámara en mano: 1,2 px fondo / 2,0 px sujeto (dos senos desfasados, no azar puro)
- respiración: `dy −= 1,5 · sin(2π·i / (4,2·24))` → el pecho sube y baja cada 4,2 s

**Labios (lo que costó sacar)**
- caja de boca **por placa, medida a ojo con rejilla** (no detectada en vivo: ver errores)
- desplazamiento de mandíbula `min(ap,1)·h·0,40`, **arrancando en la línea de los labios**
  (si arranca más arriba, el labio superior se arrastra y parece un bigote oscuro)
- cavidad `0,34w × (0,05 + 0,18·ap)h`, color = **sombra real de la zona**, no negro
- dientes: banda clara en el borde superior, alfa ≤ 0,6 → es la pista que hace leer «habla»
- apertura = envolvente RMS del wav de esa réplica, Hanning(7), `clip((e−0,10)/0,55)`

**Parpadeo**
- aplastado vertical al 45 % + relleno con **la piel de la franja de encima del ojo**,
  espejada. Con brochazo negro parecía una cicatriz.

**Grano y luz**
`eq saturation=1.20 contrast=1.12`, `noise=alls=13:allf=t+u`, `vignette=PI/4.6`,
línea de proyector cada 6,1 s, parpadeo global cada 0,41 s.

## 4. Errores que ya están pagados (no repetir)

1. **Pedir la boca abierta a un generador de imágenes** no sirve: rehace el grano de toda
   la imagen (diferencia repartida 31/36/33 % por tercios) y a veces no abre nada.
2. **Haar no detecta al barman** (maquillaje + grano). Su respaldo geométrico ponía la boca
   en el centro del cuadro: durante un render entero el personaje «habló» con el delantal.
   Solución: cajas fijas en `PLACAS`, verificadas placa por placa.
3. **`cv2.remap` exige mapas `float32`** (con `float64` revienta por aserción).
4. **Parpadeo con compresión 0,85** = banda borrosa horizontal sobre la cara. Máximo 0,55.
5. **Cavidad negra** = agujero. La cavidad se pinta con la sombra del propio sujeto.
6. Variables de estado dentro del bucle (`primero` para el plano congelado) → inicializar
   siempre antes del bucle.

## 5. Reparto de roles creativos

- **Dirección**: 7 planos, 60 s, arco de pregunta → revelación → silencio.
- **Guion** (`GUION_LITERARIO.md`): el giro es una frase, no una explicación: «Vos tampoco».
- **Diálogo**: 8 réplicas, frases de 4-8 palabras, dos voces (es-CR Maria/Juan).
- **Dirección de arte**: diner rojo/neón, mano cenicienta, taza como objeto testigo.
- **Montaje**: plano general → medios → insertos → primer plano final → congelado + crédito.

## 6. Cómo se vuelve a rodar

```bash
cd /home/user/cortometraje
python3 rodar2.py          # ~8 min en CPU, deja salidas/ULTIMA_RONDA_v2_16x9.mp4
rm -rf build2              # los PNG por fotograma pesan ~1,5 GB: borrar siempre
```

Formatos de entrega (16:9 → 9:16 / 4:5 / 1:1): ver `salidas/KIT_ULTIMA_RONDA_V2/FICHA_ENTREGA.md`.
