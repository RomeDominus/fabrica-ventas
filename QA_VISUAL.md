# QA VISUAL · ULTIMA_RONDA_v5_16x9.mp4

Fotogramas analizados: **1440** · fps 24 · flicker medio 0.146 (máx 24.887)

## Medición por zona

| zona | nitidez | jitter boca | movimiento | negros <8 |
|---|---|---|---|---|
| general | 141.8 | 6.16 | 2.38 (p99 4.55) | 2.16 | 41.05% |
| mara_medio | 107.4 | 4.62 | 3.38 (p99 6.78) | 1.61 | 58.41% |
| barman | 720.6 | 12.86 | 7.57 (p99 13.66) | 2.51 | 54.21% |
| taza | 412.8 | 8.72 | 3.75 (p99 7.79) | 2.55 | 45.65% |
| mano_gris | 124.2 | 4.77 | 2.96 (p99 4.7) | 1.68 | 32.25% |
| mara_final | 99.4 | 4.23 | 3.43 (p99 8.63) | 1.5 | 55.27% |
| cierre | 2093.9 | 19.08 | 0.7 (p99 3.87) | 0.47 | 32.68% |

## Defectos detectados y arreglo

- **boca inestable** en `barman` — jitter 7.57 (p99 13.66) → *estabilizar la boca con mezcla temporal*

## Lo que ve el modelo de visión (NVIDIA Nemotron VL)

### 2.0 s — nota 0/10
- boca: ...
- piel: ...
- ojos: ...
- luz: ...

### 10.0 s — nota 3/10
- boca: rígida, contorno artificial
- piel: no, rostro demasiado liso vs fondo
- ojos: de cristal, sin reflejo vivo
- luz: sí, halos rojos y zonas planas en el rostro

### 22.5 s — nota 3/10
- boca: rígida, con borde de parche visible
- piel: no, la cara es más suave que el fondo
- ojos: de cristal, sin vida
- luz: zonas planas y halos en los bordes

### 40.0 s — nota 0/10
- boca: no visible
- piel: no visible
- ojos: no visible
- luz: halos de neón y zonas planas

### 46.0 s — nota 0/10
- boca: rígida, como pegada
- piel: no, más lisa en el centro que en los bordes
- ojos: de cristal, sin brillo vivo
- luz: zonas planas en frente y halos rojos en el cabello

### 57.0 s — nota 5/10
- boca: no_visible
- piel: no_hay_cara
- ojos: no_visible
- luz: sin_halos_evidentes

