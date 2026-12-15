#!/usr/bin/env python3
"""
ANIMADOR 2.5D — convierte un fotograma en un plano que se mueve por dentro.

Lo que faltaba y por lo que el corto anterior parecía una presentación de fotos:
1. **Paralaje real**: se separa el sujeto del fondo con GrabCut, se rellena el hueco con
   inpaint y las dos capas se mueven a velocidades distintas. Es la técnica del
   *Cinematic Photo* de Google Fotos, hecha aquí con OpenCV en CPU.
2. **Labios sincronizados**: el mismo plano tiene versión cerrada y abierta de boca; la
   mezcla entre ambas la manda la envolvente de volumen del propio diálogo. Sin GPU, sin
   LivePortrait: es el truco de la animación 2D de toda la vida, bien cronometrado.
3. **Cámara en mano**: deriva suave de 1-2 px por fotograma para que no se vea robótico.

Todo el tratamiento de película (grano, rayas, parpadeo) se aplica después en FFmpeg.
"""
from __future__ import annotations

import os
import wave

import cv2
import numpy as np


# ---------------------------------------------------------------- capas y paralaje

def cargar(path: str, W: int, H: int) -> np.ndarray:
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(path)
    h, w = img.shape[:2]
    esc = max(W / w, H / h)
    img = cv2.resize(img, (int(w * esc + 0.5), int(h * esc + 0.5)), interpolation=cv2.INTER_CUBIC)
    h, w = img.shape[:2]
    x, y = (w - W) // 2, (h - H) // 2
    return img[y:y + H, x:x + W]


def separar(img: np.ndarray, rect_rel=(0.14, 0.02, 0.72, 0.97), iteraciones: int = 6):
    """Devuelve (sujeto BGRA, fondo relleno). El sujeto es lo que se mueve más rápido."""
    H, W = img.shape[:2]
    x, y, w, h = (int(rect_rel[0] * W), int(rect_rel[1] * H),
                  int(rect_rel[2] * W), int(rect_rel[3] * H))
    mask = np.zeros((H, W), np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(img, mask, (x, y, w, h), bgd, fgd, iteraciones, cv2.GC_INIT_WITH_RECT)
    binaria = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    # limpieza: cierra huecos y suaviza el borde para que no se vea el recorte
    binaria = cv2.morphologyEx(binaria, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    binaria = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    alpha = cv2.GaussianBlur(binaria, (41, 41), 0).astype(np.float32) / 255.0
    fg = np.dstack([img.astype(np.float32), alpha * 255.0])
    hueco = cv2.dilate(binaria, np.ones((21, 21), np.uint8))
    bg = cv2.inpaint(img, hueco, 9, cv2.INPAINT_TELEA)
    return fg, bg


def _mover(img: np.ndarray, W: int, H: int, escala: float, dx: float, dy: float,
           flags=cv2.INTER_LINEAR) -> np.ndarray:
    M = cv2.getRotationMatrix2D((W / 2.0, H / 2.0), 0.0, escala)
    M[0, 2] += dx
    M[1, 2] += dy
    return cv2.warpAffine(img, M, (W, H), flags=flags, borderMode=cv2.BORDER_REFLECT)


def _deriva(i: int, amplicion: float = 1.6) -> tuple[float, float]:
    """Cámara en mano: dos senos desfasados, no aleatorio puro (el azar puro tiembla feo)."""
    dx = amplicion * (np.sin(i * 0.37) * 0.6 + np.sin(i * 1.13) * 0.4)
    dy = amplicion * (np.cos(i * 0.29) * 0.6 + np.cos(i * 0.91) * 0.4)
    return float(dx), float(dy)


MOVIMIENTOS = {
    # (zoom inicial fondo, zoom final fondo, zoom sujeto extra, desplazamiento sujeto x, y)
    "in":     (1.02, 1.06, 0.10, 0.0, 0.0),
    "out":    (1.08, 1.02, 0.12, 0.0, 0.0),
    "der":    (1.03, 1.05, 0.10, -26.0, 0.0),
    "izq":    (1.03, 1.05, 0.10, 26.0, 0.0),
    "sube":   (1.03, 1.05, 0.10, 0.0, -22.0),
    "fijo":   (1.02, 1.03, 0.06, 0.0, 0.0),
}


def desenfocar_fondo(bg: np.ndarray, radio: int = 3) -> np.ndarray:
    """Falsa profundidad de campo: el fondo vive en otro plano, así que va ligeramente
    desenfocado. Es lo que hace que el ojo lea 2.5D y no 'recorte pegado'."""
    if radio <= 0:
        return bg
    return cv2.GaussianBlur(bg, (radio * 2 + 1, radio * 2 + 1), 0)


def paralaje(fg, bg, W: int, H: int, mov: str, progreso: float, i: int,
             suave: float = 1.0, respirar: bool = True) -> np.ndarray:
    """Compone las dos capas con velocidades distintas: aquí nace el 2.5D."""
    zb0, zb1, zf_extra, fdx, fdy = MOVIMIENTOS.get(mov, MOVIMIENTOS["in"])
    zb = zb0 + (zb1 - zb0) * progreso
    zf = 1.0 + (zb - 1.0) * 2.4 + zf_extra * progreso * suave   # el sujeto se acerca más
    dxb, dyb = _deriva(i, 1.2)
    dxf, dyf = _deriva(i + 7, 2.0)
    dxf += fdx * progreso
    dyf += fdy * progreso
    if respirar:                       # el pecho sube y baja cada ~4 s: pulso de vida
        dyf -= 1.5 * np.sin(i * (2 * np.pi / (4.2 * 24.0)))
    fondoT = _mover(bg, W, H, zb, dxb * suave, dyb * suave)
    sujetoT = _mover(fg, W, H, zf, dxf * suave, dyf * suave)
    a = (sujetoT[..., 3:4] / 255.0)
    return (sujetoT[..., :3] * a + fondoT.astype(np.float32) * (1 - a))


# ---------------------------------------------------------------- labios

def caja_boca(rel_centro: tuple[float, float], rel_tam: tuple[float, float],
              W: int, H: int) -> tuple[int, int, int, int]:
    cx, cy = int(rel_centro[0] * W), int(rel_centro[1] * H)
    w, h = int(rel_tam[0] * W), int(rel_tam[1] * H)
    return cx - w // 2, cy - h // 2, w, h


def _mascara_boca(caja, W: int, H: int) -> np.ndarray:
    x, y, w, h = caja
    m = np.zeros((H, W), np.float32)
    cv2.ellipse(m, (x + w // 2, y + h // 2), (w // 2, h // 2), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (31, 31), 0)
    return m[..., None]


def envolvente(wav: str, fps: int, dur: float, inicio: float) -> np.ndarray:
    """Volumen por fotograma del diálogo, colocado en su sitio dentro del plano."""
    n = max(1, int(round(dur * fps)))
    env = np.zeros(n, np.float32)
    try:
        with wave.open(wav, "rb") as f:
            canales, ancho, sr = f.getnchannels(), f.getsampwidth(), f.getframerate()
            crudo = f.readframes(f.getnframes())
        dtype = {1: np.int8, 2: np.int16, 4: np.int32}.get(ancho, np.int16)
        datos = np.frombuffer(crudo, dtype=dtype).astype(np.float32)
        if canales > 1:
            datos = datos.reshape(-1, canales).mean(axis=1)
        datos /= max(np.abs(datos).max(), 1e-6)
        paso = max(1, int(sr / fps))
        for k in range(n):
            a = int((inicio + k / fps) * sr)
            b = min(a + paso, len(datos))
            if a >= len(datos):
                break
            env[k] = float(np.sqrt(np.mean(datos[a:b] ** 2))) if b > a else 0.0
    except Exception:
        return env
    if env.max() > 0:
        env /= env.max()
    # suavizado: la boca no tiene que vibrar con cada muestra
    k = np.hanning(7)
    k /= k.sum()
    env = np.convolve(env, k, mode="same")
    # umbral: solo abre cuando hay voz de verdad
    env = np.clip((env - 0.10) / 0.55, 0, 1)
    return env.astype(np.float32)


def aplicar_boca(base: np.ndarray, cerrado: np.ndarray, abierto: np.ndarray,
                 m: np.ndarray, a: float, i: int) -> np.ndarray:
    if a <= 0.002:
        return base
    temblor = 0.12 * np.sin(i * 1.9) * a
    aa = float(np.clip(a + temblor, 0, 1))
    mezcla = cerrado * (1 - aa) + abierto * aa
    return base * (1 - m) + mezcla * m


# ---------------------------------------------------------------- boca y ojos procedurales

def _bump(W: int, H: int, cx: float, cy: float, sx: float, sy: float):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.exp(-(((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2)).astype(np.float32), yy, xx


def abrir_boca(img: np.ndarray, caja: tuple[int, int, int, int], apertura: float) -> np.ndarray:
    """Baja la mandíbula y abre la boca con un hueco de color sacado de la propia sombra
    del sujeto y una insinuación de dientes arriba.

    Tres decisiones que separan esto de un borrón negro (que es como salía antes):
    - el desplazamiento empieza EN LA LÍNEA DE LOS LABIOS, así el labio superior no se
      arrastra hacia abajo (eso era lo que producía el "bigote" oscuro);
    - el hueco se rellena con el color real de la sombra de la boca, no con negro;
    - arriba del hueco va una banda clara: los dientes. Es la pista que hace que el ojo
      lea "está hablando" y no "tiene un agujero".
    """
    if apertura <= 0.02:
        return img
    x, y, w, h = caja
    H, W = img.shape[:2]
    cx, cy = x + w / 2.0, y + h / 2.0
    peso, yy, xx = _bump(W, H, cx, cy, w * 0.62, h * 0.85)
    # la rampa arranca en la comisura, no en la nariz
    rampa = np.clip((yy - cy) / (h * 0.55), 0.0, 1.0)
    rampa = rampa * rampa * (3 - 2 * rampa)
    peso = peso * rampa
    dy = min(apertura, 1.0) * h * 0.40 * peso
    fuera = cv2.remap(img, xx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    roi = img[max(0, y):y + h, max(0, x):x + w].reshape(-1, 3).astype(np.float32)
    if len(roi) == 0:
        roi = img.reshape(-1, 3).astype(np.float32)
    lum = roi.mean(axis=1)
    oscuro = roi[lum < np.percentile(lum, 18)]
    color = (oscuro.mean(axis=0) * 0.55) if len(oscuro) else np.array([24, 18, 22], np.float32)
    color = np.clip(color, 8, 255)

    cyc = int(cy - h * 0.02)
    eje_a = (max(2, int(w * 0.34)), max(2, int(h * (0.05 + 0.18 * min(apertura, 1.0)))))
    cav = np.zeros_like(img)
    cav[:] = color.astype(np.uint8)
    alfa = np.zeros((H, W), np.float32)
    cv2.ellipse(alfa, (int(cx), cyc), eje_a, 0, 0, 360, 1.0, -1)
    r = max(5, int(eje_a[1] * 1.2))
    alfa = cv2.GaussianBlur(alfa, (r * 2 + 1, r * 2 + 1), 0)[..., None] * min(0.95, apertura * 1.05)
    out = fuera.astype(np.float32) * (1 - alfa) + cav.astype(np.float32) * alfa

    if apertura > 0.35:                       # dientes
        claro = roi[lum > np.percentile(lum, 88)]
        d_col = claro.mean(axis=0) if len(claro) else np.array([150, 145, 140], np.float32)
        d = np.zeros((H, W), np.float32)
        cv2.ellipse(d, (int(cx), int(cyc - eje_a[1] * 0.55)),
                    (int(eje_a[0] * 0.86), max(2, int(eje_a[1] * 0.42))), 0, 0, 360, 1.0, -1)
        d = cv2.GaussianBlur(d, (9, 9), 0)[..., None] * min(0.60, apertura * 0.60)
        out = out * (1 - d) + d_col.astype(np.float32) * d
    return np.clip(out, 0, 255).astype(np.uint8)


def _dentro_caja(W: int, H: int, caja, margen: float = 0.2) -> np.ndarray:
    """Máscara 1 dentro de la caja y 0 fuera, con borde suave: el efecto no se sale de sitio."""
    x, y, w, h = caja
    m = np.zeros((H, W), np.float32)
    x0, y0 = max(0, int(x - w * margen)), max(0, int(y - h * margen))
    x1, y1 = min(W, int(x + w * (1 + margen))), min(H, int(y + h * (1 + margen)))
    if x1 <= x0 or y1 <= y0:
        return m
    m[y0:y1, x0:x1] = 1.0
    r = max(1, int(min(w, h) * 0.25))
    return cv2.GaussianBlur(m, (2 * r + 1, 2 * r + 1), 0)


def parpadear(img: np.ndarray, ojos: list[tuple[int, int, int, int]], cierre: float) -> np.ndarray:
    """Cierra los ojos: aplasta la franja del ojo y la rellena con la piel del párpado
    (sacada de la franja que hay justo encima del ojo y espejada). Antes se veía un
    brochazo negro que parecía una cicatriz; la piel es lo que hace que lea como párpado.
    """
    if cierre <= 0.03 or not ojos:
        return img
    out = img.copy()
    H, W = out.shape[:2]
    for (ex, ey, ew, eh) in ojos:
        ex, ey, ew, eh = int(ex), int(ey), max(4, int(ew)), max(4, int(eh))
        cx, cy = ex + ew / 2.0, ey + eh / 2.0
        peso, yy, xx = _bump(W, H, cx, cy, ew * 0.34, eh * 0.30)
        peso *= _dentro_caja(W, H, (ex, ey, ew, eh), 0.25)
        comprime = max(1.0 - cierre * 0.55, 0.45)
        ny = (cy + (yy - cy) / comprime).astype(np.float32)
        aplastado = cv2.remap(out, xx, ny, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # piel del párpado: franja de arriba del ojo, espejada hacia abajo
        ty0, ty1 = max(0, ey - int(eh * 0.95)), max(1, ey - 1)
        if ty1 - ty0 > 3 and ex + ew <= W:
            piel = out[ty0:ty1, ex:ex + ew][::-1]
            piel = cv2.resize(piel, (ew, eh), interpolation=cv2.INTER_LINEAR)
        else:
            piel = out[ey:ey + eh, ex:ex + ew]
        cerrado = aplastado.astype(np.float32).copy()
        sub = cerrado[ey:ey + eh, ex:ex + ew]
        cerrado[ey:ey + eh, ex:ex + ew] = 0.28 * sub + 0.72 * piel.astype(np.float32)
        out = (cerrado * (peso * cierre)[..., None] + out * (1 - (peso * cierre)[..., None])).astype(np.uint8)
        if cierre > 0.6:      # pliegue del párpado: línea suave, no brochazo
            capa = out.copy()
            cv2.line(capa, (int(cx - ew * 0.36), int(cy)), (int(cx + ew * 0.36), int(cy)),
                     (int(30), int(24), int(26)), max(1, int(eh * 0.10)), cv2.LINE_AA)
            capa = cv2.GaussianBlur(capa, (5, 5), 0)
            a = (_dentro_caja(W, H, (ex, ey, ew, eh), 0.10) * 0.55 * cierre)[..., None]
            out = (capa.astype(np.float32) * a + out.astype(np.float32) * (1 - a)).astype(np.uint8)
    return out


def detectar_ojos(img: np.ndarray, cara: tuple[int, int, int, int]) -> list[tuple[int, int, int, int]]:
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
    x, y, w, h = cara
    roi = gris[y:y + int(h * 0.62), x:x + w]
    ojos = cas.detectMultiScale(roi, 1.08, 4, minSize=(18, 18))
    out = []
    for (ex, ey, ew, eh) in ojos[:2]:
        out.append((x + ex, y + ey, ew, eh))
    if len(out) < 2:   # respaldo geométrico si el detector falla con grano
        out = [(x + int(w * 0.14), y + int(h * 0.30), int(w * 0.28), int(h * 0.16)),
               (x + int(w * 0.58), y + int(h * 0.30), int(w * 0.28), int(h * 0.16))]
    return out
