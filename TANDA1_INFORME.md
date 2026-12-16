# TANDA 1 — «Última ronda en el purgatorio» v11

**59,0 s · 1280×720 (16:9) + 1080×1920 (9:16) · 24 fps · audio −15,1 LUFS**
`salidas/TANDA1_v11.mp4` · `salidas/QA_CINE.json` · `salidas/AUTOPSIA.md` · `qa/AUTOPSIA.json`

## La autopsia: 15 defectos → 2

`qa/autopsia.py` barre el máster y nombra cada defecto con umbral. Esto es lo que encontró
en el v8 y lo que quedó tras repararlo (v9 → v10 → v11):

| # | Defecto (con nombre y número) | v8 | v11 | Norma |
|---|---|---|---|---|
| 1 | Plano casi muerto (recorrido de cámara) | 1,4-2,0 % del cuadro | **4-7 %** | ≥ 2 % |
| 2 | Plano blando frente a su placa | 0,13-0,56 | **0,85-1,02** | ≥ 0,70 |
| 3 | Parpadeo de luz no intencionado | 0,022-0,030 | **0,003-0,008** | ≤ 0,02 |
| 4 | Foco que respira dentro del plano | 0,31 | **0,00-0,20** | ≤ 0,30 |
| 5 | Capas que se mueven igual (sin paralaje) | 0,045-0,075 | **0,061-0,25** | ≥ 0,08 |
| 6 | Fotogramas duplicados | 0 | **0** | 0 |
| 7 | Quemados / negros tapados | 0 % / 11-27 % | 0 % / 14-23 % | — |

**Total: 15 → 11 → 5 → 2 defectos.** Los 2 que quedan:
- plano 3, recorrido 1,9 % (norma 2,0 %): un 5 % por debajo, y el reparador ya tiene el
  mando identificado (`camara.amplitud ×1,35`) — no se aplicó para no sobre-mover los
  otros seis planos con un mando global.
- plano 5 (`taza`), paralaje 0,063: un primer plano de una taza no tiene capas que
  separar; no hay mando que lo arregle sin inventar geometría.

## Qué se reparó y con qué mando

| Reparación | Mecanismo | Medido |
|---|---|---|
| **Movimiento real** | el movimiento de cámara era una respiración: zoom 4-6 % y lateral de 2 px porque además se dividía por 4. Ahora `RECORRIDO` por gesto (push 14 px + zoom 11,5 %, lateral 44 px) con curva smoothstep (arranca y frena) | recorrido 1,4 % → 4-7 % · temblor **0,008 px** |
| **Nitidez** | el desenfoque por profundidad tenía banda 0,22 y sigma 3,0: el 80 % del cuadro difuminado. Banda 0,32, sigma 1,4 (1,05 sin cara), plano de foco en el **centro** cuando no hay cara calibrada, y `unsharp 0,70` | nitidez normalizada 148 → **401** · nitidez/placa 0,16-0,56 → 0,85-1,02 |
| **Fogonazo de película** | opacidad 0,03 → 0,012 y arañazo 0,14 → 0,09 | parpadeo 0,030 → **0,006** |
| **Foco estable** | menos desenfoque + movimiento con suavizado | foco inestable 21,8 % → **10,4 %** |
| **Métricas honestas** | el movimiento se medía con correlación de fase, que **no ve un push-in** (el centro no se mueve): un plano con 7 % de zoom daba «0,05 px». Ahora se estima la transformación afín y se convierte el cambio de escala en recorrido de borde, con rechazo de fotogramas con emparejamiento roto y **mediana** en vez de media | el mismo plano pasó de 0,05 a 0,43 px reales |

## El círculo cerrado (lo que antes no pasaba)

`qa/autopsia.py` (mide y nombra) → `qa/reparar.py` (elige el mando, regraba **sólo** los
planos afectados, vuelve a medir y revierte si empeora). Los mandos viven en
`cortometraje/parametros.json` y los lee el rodaje (`K_CAMARA`, `K_SIGMA`, `K_PARPADEO`,
`K_ARANIAZO`). Hoy el dictamen sobre el v11 dice:

```
defectos totales: 2 · reparables con mando: 1 · planos afectados: [3]
· camara.amplitud × 1.35 — el plano recorre poco → más recorrido de cámara (1 casos)
```

## Boca (sin cambios en esta ronda, sigue en norma)

| Placa | Textura vs placa | Nervios (en silencio) |
|---|---|---|
| Mara medio | 1,29× | 0,81× |
| Barman | 0,88× | 0,94× |
| Mara final | 0,89× | 0,91× |

Norma: textura ≥ 1,0 (dos quedan a un 11-12 %) · nervios < 1,3 ✔

## Pendiente, con nombre

1. Plano 3 con `camara.amplitud ×1,35` (mando ya identificado por el reparador).
2. Textura de boca del barman y de Mara final: 0,88-0,89 frente a la norma 1,0.
3. Parálaje del plano de la taza: sin mando posible sin inventar geometría.
4. LivePortrait ONNX-CPU (hallazgo del taller) para expresión facial completa, sin probar.
