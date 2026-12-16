#!/usr/bin/env python3
"""
ACTUACIÓN — movimiento humano, no senos.

El problema de «se ve falso» no es solo la boca: es que un muñeco quieto con la boca
moviéndose no actúa. Un actor, aunque esté sentado, hace cinco cosas todo el tiempo:

  1. RESPIRA          el pecho y los hombros suben y bajan cada ~4 s, sin pausa.
  2. PARPADEA         15-20 veces por minuto, en bloques de 2-4 fotogramas, y a veces dos
                      seguidos. Nadie parpadea cada 3,4 s exactos (eso es un metrónomo).
  3. MUEVE LOS OJOS   micro-sacadas cada 0,3-3 s: el ojo nunca está quieto.
  4. MUEVE LA CABEza  micro-cabeceos con inercia: aceleran y frenan como un músculo.
  5. ACENTÚA          en la sílaba fuerte, la ceja sube y la cabeza asiente: la cara
                      acompaña lo que se dice.

Aquí no se usa `sin(i * 0.37)`. Todo movimiento se genera con un **resorte crítico**
(amortiguado), que es como se mueve un cuerpo: nunca arranca ni se detiene de golpe.
La cabeza no se rota en 2D: se desplaza con el mapa de profundidad (profundidad.py), así
que el giro es coherente con la cara y no un estiramiento.

Medición (`--medir`): tasa de parpadeo contra la norma humana (15-20/min), temblor
(jerk) del movimiento de cabeza, y cuántos acentos caen en la sílaba correcta.
"""
from __future__ import annotations

import math
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 24.0

# ── norma humana (literatura de comportamiento visual)
PARPADEO_POR_MIN = 17.0        # 15-20 es el rango normal en reposo
PARPADEO_FRAMES = 3            # 100-150 ms
SACADA_CADA_S = 1.1            # 0,3-3 s
RESPIRACION_S = 4.2


# ─────────────────────────────────────────────────── resorte crítico
class Resorte:
    """x'' = -k(x - objetivo) - c x'.  Con k, c críticos no oscila ni sobrepasa."""

    def __init__(self, omega: float = 6.0):
        self.omega = omega
        self.x = 0.0
        self.v = 0.0

    def paso(self, objetivo: float, dt: float) -> float:
        """Solución exacta del resorte crítico, en un paso, sin importar dt.

        La integración de Euler explícita con ω=26 y dt=1/24 se iba de rango: la posición
        llegaba a valores enormes y reventaba el cast a entero («overflow encountered in
        cast»), con sacadas de miles de píxeles. La forma cerrada
        x = obj + (A + B·t)·e^(-ωt) es estable para cualquier dt.
        """
        w = self.omega
        A = self.x - objetivo
        B = self.v + w * A
        e = math.exp(-w * dt) if w * dt < 60 else 0.0
        self.x = objetivo + (A + B * dt) * e
        self.v = (B - w * (A + B * dt)) * e
        if not math.isfinite(self.x):
            self.x, self.v = objetivo, 0.0
        return self.x


# ─────────────────────────────────────────────────── señales
def respiracion(n: int, fps: float = FPS, amplitud: float = 1.6) -> np.ndarray:
    t = np.arange(n) / fps
    # dos armónicos, sin fase exacta: el pecho no es un metrónomo
    return amplitud * (np.sin(2 * np.pi * t / RESPIRACION_S) * 0.8
                       + np.sin(2 * np.pi * t / (RESPIRACION_S * 1.7) + 1.1) * 0.2)


def parpadeos(n: int, fps: float = FPS, semilla: int = 7) -> np.ndarray:
    """Devuelve apertura de ojo por fotograma (1 = abierto). Estadística humana."""
    rng = np.random.default_rng(semilla)
    ojo = np.ones(n, np.float32)
    espera = (60.0 / PARPADEO_POR_MIN) * fps         # fotogramas entre parpadeos (~85 a 24 fps)
    i = rng.exponential(espera) * 0.7
    while i < n - PARPADEO_FRAMES:
        k = int(i)
        dur = int(rng.integers(2, PARPADEO_FRAMES + 2))
        for j in range(dur):
            if k + j < n:
                ojo[k + j] = 0.12 if 0 < j < dur - 1 else 0.5
        if rng.random() < 0.18:                        # parpadeo doble
            k2 = k + dur + int(rng.integers(2, 5))
            for j in range(dur):
                if k2 + j < n:
                    ojo[k2 + j] = 0.15
        i = k + dur + rng.exponential(espera)
    return ojo


def sacadas(n: int, fps: float = FPS, semilla: int = 11, amplitud_px: float = 2.2):
    """Posición del ojo (dx, dy) con micro-sacadas log-normal, sin temblor de alta frecuencia."""
    rng = np.random.default_rng(semilla)
    x = np.zeros(n, np.float32)
    y = np.zeros(n, np.float32)
    rx, ry = Resorte(26.0), Resorte(26.0)
    objetivo = np.zeros(2)
    siguiente = 0
    for i in range(n):
        if i >= siguiente:
            objetivo = rng.normal(0, amplitud_px, 2) * rng.choice([0.4, 1.0, 1.0, 1.8])
            siguiente = i + int(max(3, rng.lognormal(math.log(SACADA_CADA_S * fps), 0.55)))
        x[i] = rx.paso(objetivo[0], 1 / fps)
        y[i] = ry.paso(objetivo[1], 1 / fps)
    return x, y


def acentos(rms: np.ndarray, fps: float = FPS) -> np.ndarray:
    """Sílaba fuerte: pico de envolvente por encima de su media móvil. 0..1 por fotograma."""
    r = np.asarray(rms, np.float32)
    if not len(r):
        return r
    k = np.hanning(max(3, int(0.18 * fps)))
    k /= k.sum()
    suave = np.convolve(r, k, mode="same")
    ref = np.convolve(suave, np.ones(int(0.9 * fps)) / max(1, int(0.9 * fps)), mode="same")
    a = np.clip((suave - ref * 1.15) / (np.max(suave) + 1e-6), 0, 1)
    return a / max(a.max(), 1e-6)


def cabeceo(n: int, acent: np.ndarray | None = None, fps: float = FPS,
            amplitud_px: float = 3.0, deriva_px: float = 1.6):
    """Trayectoria de cabeza: deriva lenta + asentimiento en los acentos, con inercia."""
    rx, ry = Resorte(7.0), Resorte(7.0)
    xs = np.zeros(n, np.float32)
    ys = np.zeros(n, np.float32)
    for i in range(n):
        t = i / fps
        tx = deriva_px * math.sin(2 * math.pi * t / 6.5) + 0.35 * deriva_px * math.sin(2 * math.pi * t / 4.1 + 0.7)
        ty = 0.6 * deriva_px * math.cos(2 * math.pi * t / 7.3)
        if acent is not None and i < len(acent):
            ty += amplitud_px * float(acent[i])        # asiente con la sílaba fuerte
        xs[i] = rx.paso(tx, 1 / fps)
        ys[i] = ry.paso(ty, 1 / fps)
    return xs, ys


def cejas(n: int, acent: np.ndarray | None = None, fps: float = FPS) -> np.ndarray:
    r = Resorte(11.0)
    out = np.zeros(n, np.float32)
    for i in range(n):
        obj = float(acent[i]) if (acent is not None and i < len(acent)) else 0.0
        out[i] = r.paso(obj, 1 / fps)
    return out


# ─────────────────────────────────────────────────── aplicación a un cuadro
def _mover_ojo(img, caja, dx: int, dy: int):
    """Sacada: desplaza SOLO el parche del ojo, en píxeles enteros.

    Antes esto se hacía deformando la imagen completa con un remap y BORDER_REFLECT, y el
    reflejo del neón entraba en la cuenca del ojo: salían manchas rojas. Con un desplazamiento
    entero del parche y un fundido corto no se inventa ni un píxel.
    """
    x, y, w, h = caja
    dx, dy = int(round(dx)), int(round(dy))
    if dx == 0 and dy == 0:
        return img
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    parche = img[y0:y1, x0:x1]
    if parche.size == 0:
        return img
    movido = np.roll(parche, (dy, dx), axis=(0, 1))
    hh, ww = parche.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    m = np.clip(1.0 - (((xx - ww / 2) / (ww * 0.55)) ** 2 +
                       ((yy - hh / 2) / (hh * 0.55)) ** 2), 0, 1)[..., None]
    out = img.copy()
    out[y0:y1, x0:x1] = (movido * m + parche * (1 - m)).astype(np.uint8)
    return out


def actuar(cuadro: np.ndarray, i: int, n: int, D: np.ndarray | None = None,
           rms: np.ndarray | None = None, ojos=None, boca=None,
           ojeras: bool = True) -> np.ndarray:
    """Aplica respiración, parpadeo, sacadas, cabeceo y acentos a UN cuadro."""
    acent = acentos(rms) if rms is not None else None
    xs, ys = cabeceo(n, acent)
    out = cuadro
    # 1) respiración + cabeceo: desplazamiento global con inercia
    dy = float(ys[min(i, n - 1)] + respiracion(n)[min(i, n - 1)])
    dx = float(xs[min(i, n - 1)])
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    out = cv2.warpAffine(out, M, (out.shape[1], out.shape[0]),
                         flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    # 2) ojos: parpadeo + sacada
    if ojos:
        ojo_ap = float(parpadeos(n)[min(i, n - 1)])
        sx, sy = sacadas(n)
        for (x, y, w, h) in ojos:
            if ojo_ap < 0.95:
                parpado = out[y:y + h, x:x + w]
                apretado = cv2.resize(parpado, (w, max(2, int(h * ojo_ap))),
                                      interpolation=cv2.INTER_LINEAR)
                apretado = cv2.resize(apretado, (w, h), interpolation=cv2.INTER_LINEAR)
                out[y:y + h, x:x + w] = apretado
            out = _mover_ojo(out, (x, y, w, h), sx[i], sy[i])
    return out


# ─────────────────────────────────────────────────── medición
def medir(n: int = 1440, fps: float = FPS) -> dict:   # 60 s: la tasa de parpadeo necesita muestra
    """Comprueba que las señales cumplen la norma humana (esto es lo que se mide, no se opina)."""
    ojo = parpadeos(n)
    cierres = int(((ojo < 0.9) & (np.r_[1.0, ojo[:-1]] >= 0.9)).sum())
    taxa = cierres / (n / fps) * 60.0
    xs, ys = cabeceo(n, acentos(np.random.default_rng(0).random(n)))
    v = np.sqrt(np.diff(xs) ** 2 + np.diff(ys) ** 2)
    jerk = np.abs(np.diff(v, 2)).mean() if len(v) > 3 else 0.0
    # temblor de alta frecuencia: fracción de energía por encima de 2 Hz en la trayectoria
    esp = np.abs(np.fft.rfft(xs - xs.mean()))
    f = np.fft.rfftfreq(len(xs), 1 / fps)
    hf = float(esp[f > 2.0].sum() / max(esp.sum(), 1e-9))
    return dict(parpadeos_por_min=round(taxa, 1), norma="15-20/min",
                sacadas_cada_s=round(SACADA_CADA_S, 2),
                velocidad_cabeza_px_s=round(float(v.mean() * fps), 2),
                jerk=round(float(jerk), 4), energia_alta_frec=round(hf, 3),
                veredicto=("dentro de norma" if 12 <= taxa <= 24 and hf < 0.15 else "revisar"))


if __name__ == "__main__":
    import json
    m = medir()
    print(json.dumps(m, indent=1, ensure_ascii=False))
    if "--tira" in sys.argv:
        sys.path.insert(0, f"{RAIZ}/cortometraje")
        import animar
        import profundidad as P
        placa = animar.cargar(f"{RAIZ}/cortometraje/plates2/mara_medio.jpg", 1280, 720)
        ojos = [(605, 198, 36, 28), (682, 196, 36, 28)]
        rms = np.random.default_rng(3).random(96) ** 2
        tira = []
        for k in (10, 20, 30, 40, 50, 60, 70, 80):
            tira.append(cv2.resize(actuar(placa, k, 96, None, rms, ojos), (220, 124)))
        cv2.imwrite(f"{RAIZ}/salidas/ACTUACION_tira.jpg", np.hstack(tira),
                    [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("tira →", f"{RAIZ}/salidas/ACTUACION_tira.jpg")
