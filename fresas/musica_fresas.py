#!/usr/bin/env python3
"""
MÚSICA DE FRESAS — marimba sintética, sin librerías ni licencias.

Un B2B costarricense no lleva épica de tráiler: lleva marimba suave. Se sintetiza aquí
(notas con ataque de madera y caída exponencial) sobre una progresión I-V-vi-IV en Do,
90 ppm, con un bajo de raíz y un shaker muy bajo. Todo es matemática: cero licencias.
"""
from __future__ import annotations

import os
import wave

import numpy as np

SR = 48000
BPM = 92.0


def _nota(freq: float, dur: float, amp: float = 0.5, brillo: float = 3.0) -> np.ndarray:
    """Golpe de marimba: armónicos impares, caída rápida, sin clic."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    env = np.exp(-t * (6.0 + brillo)) * (1 - np.exp(-t * 900))   # ataque + caída
    x = (np.sin(2 * np.pi * freq * t) * 1.0
         + 0.30 * np.sin(2 * np.pi * freq * 2 * t)
         + 0.12 * np.sin(2 * np.pi * freq * 3.01 * t)
         + 0.05 * np.sin(2 * np.pi * freq * 4.02 * t))
    return (amp * x * env).astype(np.float32)


def _midi(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12.0)


def generar(segundos: float, destino: str) -> str:
    # Do mayor: C G Am F
    acordes = [[60, 64, 67], [59, 62, 67], [57, 60, 64], [57, 60, 65]]
    negra = 60.0 / BPM
    patron = [0, 1, 2, 1]          # arpegio de cuatro corcheas por negra y medio
    dur_total = int(SR * segundos)
    mezcla = np.zeros(dur_total, np.float32)
    t = 0.0
    compas = 0
    while t < segundos:
        ac = acordes[compas % len(acordes)]
        for i, idx in enumerate(patron):
            ini = int(t * SR) + int(i * negra / 2 * SR)
            n = _nota(_midi(ac[idx] + 12), negra * 1.6, amp=0.30, brillo=4.0)
            fin = min(ini + len(n), dur_total)
            if ini < dur_total:
                mezcla[ini:fin] += n[:fin - ini]
        # bajo en la raíz, dos veces por compás
        for k in (0, 2):
            ini = int((t + k * negra) * SR)
            n = _nota(_midi(ac[0] - 12), negra * 1.2, amp=0.22, brillo=2.0)
            fin = min(ini + len(n), dur_total)
            if ini < dur_total:
                mezcla[ini:fin] += n[:fin - ini]
        # shaker: ruido filtrado muy bajo en las corcheas
        rng = np.random.default_rng(compas)
        for k in range(4):
            ini = int((t + k * negra / 2) * SR)
            largo = int(0.05 * SR)
            if ini + largo < dur_total:
                ruido = rng.normal(0, 1, largo).astype(np.float32)
                ruido = np.diff(np.concatenate([[0], ruido]))    # paso alto simple
                env = np.exp(-np.arange(largo) / (0.012 * SR))
                mezcla[ini:ini + largo] += 0.05 * ruido * env
        t += 4 * negra
        compas += 1
    # fundido de entrada y salida
    f = int(0.8 * SR)
    mezcla[:f] *= np.linspace(0, 1, f) ** 2
    mezcla[-f:] *= np.linspace(1, 0, f) ** 2
    mezcla = mezcla / max(float(np.abs(mezcla).max()), 1e-6) * 0.7
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    pcm = (mezcla * 32767).astype(np.int16)
    with wave.open(destino, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return destino


if __name__ == "__main__":
    print(generar(40.0, "/home/user/fresas/build/musica.wav"))


def _pad(freq: float, dur: float, amp: float = 0.10) -> np.ndarray:
    """Colchón de cuerdas sintético: tres sierras desafinadas y filtradas."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for cents in (-7, 0, 7):
        f = freq * 2 ** (cents / 1200.0)
        onda = 2.0 * ((t * f) % 1.0) - 1.0
        x += onda.astype(np.float32)
    # paso bajo de un polo (quita la aspereza de la sierra)
    a = np.exp(-2 * np.pi * 900 / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(n):                      # 66 s a 48 kHz: ~3 M muestras, aceptable
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    ataque = np.minimum(1.0, t / 0.9) ** 1.5
    caida = np.minimum(1.0, (dur - t) / 0.9) ** 1.2
    return (amp * y * ataque * caida).astype(np.float32)


def _reverb(x: np.ndarray, mezcla: float = 0.22) -> np.ndarray:
    """Reverb barata: ruido con caída exponencial, convolucionado por FFT."""
    n_ir = int(1.4 * SR)
    rng = np.random.default_rng(7)
    ir = rng.normal(0, 1, n_ir).astype(np.float32) * np.exp(-np.arange(n_ir) / (0.30 * SR))
    ir /= np.abs(ir).sum() ** 0.5
    n = len(x) + n_ir - 1
    tam = 1 << (n - 1).bit_length()
    conv = np.fft.irfft(np.fft.rfft(x, tam) * np.fft.rfft(ir, tam), tam)[:len(x)]
    return ((1 - mezcla) * x + mezcla * conv).astype(np.float32)


def generar_historia(segundos: float, destino: str) -> str:
    """Tema de la historia «Que no falte»: lento, en la menor, marimba sobre cuerdas.

    No es la música de un anuncio: es la de un corto. 66 pulsaciones, acordes de cuatro
    tiempos, melodía de pocas notas y silencio entre frases — para que la voz mande.
    """
    # Am - F - C - G, cada acorde cuatro tiempos
    acordes = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]
    negra = 60.0 / 66.0
    dur_total = int(SR * segundos)
    mezcla = np.zeros(dur_total, np.float32)

    def suma(sig: np.ndarray, ini: int) -> None:
        fin = min(ini + len(sig), dur_total)
        if ini < dur_total:
            mezcla[ini:fin] += sig[:fin - ini]

    # colchón armónico: un acorde cada cuatro tiempos, encadenados sin hueco
    t, i = 0.0, 0
    while t < segundos:
        raiz, notas = acordes[i % len(acordes)]
        for nt in notas:
            suma(_pad(_midi(nt), 4 * negra + 0.35, amp=0.075), int(t * SR))
        # bajo: la raíz, dos veces por acorde
        for k in (0, 2):
            suma(_nota(_midi(raiz - 12), negra * 2.2, amp=0.18, brillo=1.4),
                 int((t + k * negra) * SR))
        t += 4 * negra
        i += 1

    # melodía: la menor pentatónica, frases cortas, deja respirar
    melodia = [(0.0, 76, 2), (2.0, 72, 2), (4.0, 74, 3), (7.0, 69, 4),
               (12.0, 76, 2), (14.0, 79, 3), (17.0, 76, 4)]
    compas = 0
    while compas * 4 * negra < segundos:
        base = compas * 4 * negra
        for (dt, nota, dur) in melodia:
            ini = base + dt * negra
            if ini < segundos:
                suma(_nota(_midi(nota), negra * dur * 0.9, amp=0.20, brillo=2.6),
                     int(ini * SR))
        compas += 4

    mezcla = _reverb(mezcla, 0.24)
    f = int(2.2 * SR)
    mezcla[:f] *= np.linspace(0, 1, f) ** 1.6
    mezcla[-f:] *= np.linspace(1, 0, f) ** 1.4
    mezcla = mezcla / max(float(np.abs(mezcla).max()), 1e-6) * 0.72
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with wave.open(destino, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mezcla * 32767).astype(np.int16).tobytes())
    return destino
