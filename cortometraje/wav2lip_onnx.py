#!/usr/bin/env python3
"""
WAV2LIP EN ONNX, SOLO CPU — labios de verdad, sin GPU y sin PyTorch.

Contexto: en este entorno no hay `torch` ni GPU, y durante días se dio por imposible el
lip-sync neuronal. **No es imposible**: existe Wav2Lip convertido a ONNX (modelo de
256×256, `instant-high/wav2lip-onnx-256`) y `onnxruntime` corre en CPU a ~0,5 s por
fotograma con 2 núcleos. Para planos de 2-3 s de habla son un par de minutos por plano.

Lo único que NO trae el repo es la parte de audio sin `librosa`, y aquí está reescrita en
numpy/scipy respetando los `hparams` originales de Wav2Lip:

    sr 16000 · n_fft 800 · hop 200 · win 800 · n_mels 80 · fmin 55 · fmax 7600
    preemphasis 0.97 · ref_level_db 20 · min_level_db -100 · max_abs 4

Si el mel no coincide con el que vio el modelo, la boca se mueve al azar: por eso el
front-end va calcado y no "aproximado".
"""
from __future__ import annotations

import os
import wave

import numpy as np
import onnxruntime as ort

SR = 16000
N_FFT, HOP, WIN = 800, 200, 800
N_MELS, FMIN, FMAX = 80, 55, 7600
PREEMPHASIS, REF_DB, MIN_DB, MAX_ABS = 0.97, 20.0, -100.0, 4.0
MEL_STEP = 16

_SESION = None
# Modelo por defecto: wav2lip_gan 96×96 (bluefoxcreation, ONNX ya exportado).
# El de 256 (`instant-high/wav2lip-onnx-256`) se midió el 16-dic y resultó casi mudo:
# desviación media 2,8/255 respecto a la placa y apertura de boca MAR 0,012 (la placa
# quieta da 0,029). El GAN96 da MAR 0,082 con p90 0,22 → 6× más movimiento real.
MODELO = os.environ.get("WAV2LIP_ONNX", "/tmp/wav2lip_gan96.onnx")
URL_MODELO = os.environ.get(
    "WAV2LIP_URL",
    "https://huggingface.co/bluefoxcreation/Wav2lip-Onnx/resolve/main/wav2lip_gan.onnx")
TAM_MODELO = 96


# ------------------------------------------------------------------ modelo
def sesion(modelo: str | None = None) -> ort.InferenceSession:
    global _SESION
    if _SESION is None:
        ruta = modelo or MODELO
        if not os.path.exists(ruta):   # el .onnx pesa 145 MB: vive en /tmp, no en el repo
            import urllib.request
            print(f"    · bajando modelo {os.path.basename(ruta)} (145 MB)…")
            os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
            with urllib.request.urlopen(URL_MODELO, timeout=900) as r, open(ruta, "wb") as f:
                f.write(r.read())
        so = ort.SessionOptions()
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        so.intra_op_num_threads = max(1, (os.cpu_count() or 2))
        _SESION = ort.InferenceSession(ruta, sess_options=so,
                                       providers=["CPUExecutionProvider"])
    return _SESION


# ------------------------------------------------------------------ audio → mel
def _hz_a_mel(f):
    """Escala mel de Slaney, la que usa librosa por defecto (htk=False)."""
    f = np.asarray(f, dtype=np.float64)
    f_sp = 200.0 / 3
    mels = f / f_sp
    min_log_hz = 1000.0
    min_log_mel = min_log_hz / f_sp
    logstep = np.log(6.4) / 27.0
    alto = f >= min_log_hz
    mels = np.where(alto, min_log_mel + np.log(np.maximum(f, 1e-9) / min_log_hz) / logstep, mels)
    return mels


def _mel_a_hz(m):
    m = np.asarray(m, dtype=np.float64)
    f_sp = 200.0 / 3
    freqs = f_sp * m
    min_log_hz = 1000.0
    min_log_mel = min_log_hz / f_sp
    logstep = np.log(6.4) / 27.0
    alto = m >= min_log_mel
    return np.where(alto, min_log_hz * np.exp(logstep * (m - min_log_mel)), freqs)


def banco_mel(n_mels: int = N_MELS, n_fft: int = N_FFT, sr: int = SR,
              fmin: float = FMIN, fmax: float = FMAX) -> np.ndarray:
    pesos = np.zeros((n_mels, 1 + n_fft // 2), np.float64)
    fftfreqs = np.linspace(0, sr / 2.0, 1 + n_fft // 2)
    mel_f = _mel_a_hz(np.linspace(_hz_a_mel(fmin), _hz_a_mel(fmax), n_mels + 2))
    fdiff = np.diff(mel_f)
    rampas = mel_f.reshape(-1, 1) - fftfreqs.reshape(1, -1)
    menor = -rampas[:-2] / fdiff[:-1, None]
    mayor = rampas[2:] / fdiff[1:, None]
    pesos = np.maximum(0, np.minimum(menor, mayor))
    pesos *= (2.0 / (mel_f[2:n_mels + 2] - mel_f[:n_mels]))[:, None]   # norm='slaney'
    return pesos.astype(np.float32)


_BANCO = None


def _leer_wav16(path: str) -> np.ndarray:
    with wave.open(path, "rb") as f:
        canales, ancho, sr = f.getnchannels(), f.getsampwidth(), f.getframerate()
        crudo = f.readframes(f.getnframes())
    dtype = {1: np.int8, 2: np.int16, 4: np.int32}.get(ancho, np.int16)
    x = np.frombuffer(crudo, dtype=dtype).astype(np.float32)
    if canales > 1:
        x = x.reshape(-1, canales).mean(axis=1)
    x /= max(np.abs(x).max(), 1e-9)
    if sr != SR:      # remuestreo lineal suficiente para el mel de 80 bandas
        n = int(len(x) * SR / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x


def mel_espectrograma(path_wav: str) -> np.ndarray:
    """Mel normalizado como en `audio.melspectrogram` de Wav2Lip. Shape (80, T)."""
    global _BANCO
    if _BANCO is None:
        _BANCO = banco_mel()
    x = _leer_wav16(path_wav)
    x = np.append(x[0], x[1:] - PREEMPHASIS * x[:-1]).astype(np.float32)   # preemphasis
    pad = WIN // 2
    xp = np.pad(x, (pad, pad), mode="reflect")
    ventana = np.hanning(WIN).astype(np.float32)
    n_frames = 1 + max(0, (len(xp) - WIN)) // HOP
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n_frames)[:, None]
    marcos = xp[idx] * ventana
    esp = np.abs(np.fft.rfft(marcos, n=N_FFT, axis=1)).T.astype(np.float32)   # (freq, T)
    mel = _BANCO @ esp
    S = 20.0 * np.log10(np.maximum(1e-5, mel)) - REF_DB
    S = np.clip((2 * MAX_ABS) * ((S - MIN_DB) / (-MIN_DB)) - MAX_ABS, -MAX_ABS, MAX_ABS)
    return S.astype(np.float32)


def trozos_mel(mel: np.ndarray, fps: float, n_frames: int) -> list[np.ndarray]:
    """Un trozo de 16 columnas por fotograma, con el paso 80/fps de Wav2Lip."""
    mult = 80.0 / fps
    out = []
    for k in range(n_frames):
        a = int(k * mult)
        if a + MEL_STEP > mel.shape[1]:
            out.append(mel[:, max(0, mel.shape[1] - MEL_STEP):])
        else:
            out.append(mel[:, a:a + MEL_STEP])
    return out


# ------------------------------------------------------------------ cara → cara hablando
def caja_parche(img: np.ndarray, caja_cara) -> tuple[int, int, int, int]:
    """Caja (x, y, w, h) del parche que devuelve `hablar(devolver_parche=True)`."""
    return _cuadro_cara(img, caja_cara)


def _cuadro_cara(img: np.ndarray, caja_cara) -> tuple[int, int, int, int]:
    """Wav2Lip necesita ver la barbilla: se estira la caja de la cara hacia abajo."""
    x, y, w, h = caja_cara
    x1, y1 = int(x - 0.10 * w), int(y - 0.12 * h)
    x2, y2 = int(x + 1.10 * w), int(y + 1.18 * h)
    H, W = img.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(W, x2), min(H, y2)
    # cuadrada, que es como entrenó el modelo
    lado = max(x2 - x1, y2 - y1)
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    # el cuadrado se ancla ARRIBA del recorte y crece hacia abajo (barbilla incluida).
    # Centrarlo dejaba fuera la barbilla en caras anchas (barman) y Wav2Lip necesita verla.
    x1, y1 = cx - lado // 2, max(0, min(int(y - 0.12 * h), H - lado))
    x1 = max(0, min(x1, W - lado))
    return x1, y1, min(lado, W - x1), min(lado, H - y1)


def mascara_desde_boca(caja_boca, caja_cara, forma) -> dict:
    """Coloca la elipse del parche donde está la boca de ESTA placa, en coordenadas
    normalizadas del recorte cuadrado. Así el fundido nunca se come el labio."""
    H, W = forma[:2]
    x, y, w, h = _cuadro_cara(np.zeros((H, W, 3), np.uint8), caja_cara)
    bx, by, bw, bh = caja_boca
    cy = (by - y) / max(w, 1)
    return dict(m_cy=float(np.clip(cy, 0.2, 0.95)),
                m_rx=float(np.clip(0.80 * bw / max(w, 1), 0.12, 0.45)),
                m_ry=float(np.clip(0.80 * bh / max(w, 1), 0.08, 0.40)))


def hablar(img: np.ndarray, caja_cara, path_wav: str, fps: float = 24.0,
           n_frames: int | None = None, inicio: float = 0.0, tam: int | None = None,
           progreso=print, ganancia: float = 1.0, grano: float = 0.0, m_cy: float = 0.70,
           m_rx: float = 0.40, m_ry: float = 0.30, m_blur: int = 41,
           retardo_frames: int = 0, devolver_parche: bool = False,
           textura_estable: bool = True) -> list:
    """Devuelve la lista de fotogramas completos (mismo tamaño que `img`) con la boca
    movida por el audio. No toca nada fuera de la caja de la cara salvo el fundido
    del borde, y devuelve la textura original encima (transferencia de alta frecuencia)
    para que el grano de la película no desaparezca dentro de la cara."""
    ss = sesion()
    nombres = [i.name for i in ss.get_inputs()]
    ent_mel = "mel_spectrogram" if "mel_spectrogram" in nombres else "mel"
    ent_img = "video_frames" if "video_frames" in nombres else "vid"
    if tam is None:
        tam = ss.get_inputs()[1].shape[2] or TAM_MODELO
    mel = mel_espectrograma(path_wav)
    if n_frames is None:
        n_frames = max(1, int((mel.shape[1]) / (80.0 / fps)))
    trozos = trozos_mel(mel, fps, n_frames)
    if retardo_frames < 0:     # adelantar la boca: se descartan los primeros trozos
        trozos = trozos[-retardo_frames:] or trozos[-1:]
    if retardo_frames > 0:
        # El modelo mira una ventana de mel de 200 ms hacia DELANTE, así que con el audio
        # alineado la boca se adelanta ~2 fotogramas (83 ms a 24 fps). Retrasar la boca N
        # fotogramas = repetir el primer trozo N veces al principio.
        trozos = [trozos[0]] * retardo_frames + trozos
    x, y, w, h = _cuadro_cara(img, caja_cara)
    cara0 = img[y:y + h, x:x + w]
    cara256 = np.asarray(__import__("cv2").resize(cara0, (tam, tam)), dtype=np.float32)
    # máscara de fundido: 1 en el centro, 0 en el borde
    cv = __import__("cv2")
    # La máscara NO cubre toda la cara: solo boca y barbilla. Si se pega la cara entera,
    # el generador se come el grano y la textura de la placa y el plano parece de plástico.
    mm = np.zeros((tam, tam), np.float32)
    cv.ellipse(mm, (tam // 2, int(tam * m_cy)), (int(tam * m_rx), int(tam * m_ry)), 0, 0, 360, 1.0, -1)
    mm = cv.GaussianBlur(mm, (m_blur, m_blur), 0)[..., None]
    detalle = cara256 - cv.GaussianBlur(cara256, (0, 0), 3)
    # segunda banda: el grano fino de la placa (σ 1,2). Sin esto el parche queda un 55 %
    # más liso que la piel y el ojo lo lee como plástico (medido en qa/qa_cine.py).
    grano_placa = cara256 - cv.GaussianBlur(cara256, (0, 0), 1.2)

    salida = []
    img_masked = cara256.copy()
    img_masked[tam // 2:] = 0
    entrada = np.concatenate([img_masked, cara256], axis=2).transpose(2, 0, 1)[None] / 255.0
    # ── MOVIMIENTO SÍ, TEXTURA NO (en flujo, sin guardar el plano) ───────────────
    # El generador devuelve una cara nueva en cada fotograma: el movimiento de la boca es
    # correcto, pero su TEXTURA tiembla (medido: nervios 1,7-2,4× la piel) y sale más lisa
    # que la placa (textura vs placa 0,61-0,70×). Se separan las dos cosas: se conserva el
    # MOVIMIENTO del modelo (pred - placa) suavizado en el tiempo y se devuelve la TEXTURA
    # estática de la placa (detalle + grano).
    # Se hace con una ventana de 3 fotogramas en memoria: guardar los 108/288 fotogramas de
    # un plano en float32 agotaba los 2 GB de la máquina (exit 137 a mitad de rodaje).
    zona_ref = img[y:y + h, x:x + w].astype(np.float32)   # parche de placa, tamaño real

    def _crudo(k: int) -> np.ndarray:
        m = trozos[min(k, len(trozos) - 1)].reshape(1, 1, N_MELS, MEL_STEP).astype(np.float32)
        pred = ss.run(None, {ent_mel: m, ent_img: entrada.astype(np.float32)})[0][0]
        pred = np.clip(pred.transpose(1, 2, 0) * 255.0, 0, 255).astype(np.uint8)
        return cv.resize(pred, (w, h), interpolation=cv.INTER_LANCZOS4).astype(np.float32)

    def _acabado(pred: np.ndarray) -> np.ndarray:
        pred = np.clip(pred, 0, 255)
        if grano > 0:
            # el grano viene de la PLACA (estático), no del modelo: añade textura sin
            # añadir parpadeo temporal
            pred = np.clip(pred + grano * detalle_escalado(grano_placa, w, h), 0, 255)
        pred = np.clip(pred + (2.2 if textura_estable else 1.10) *
                       detalle_escalado(detalle, w, h), 0, 255)
        pred = np.clip(cv.addWeighted(pred.astype(np.float32), 1.10,
                                      cv.GaussianBlur(pred.astype(np.float32), (0, 0), 1.0),
                                      -0.10, 0), 0, 255)
        mm_local = cv.resize(mm, (w, h), interpolation=cv.INTER_LINEAR)[..., None]
        if ganancia != 1.0:
            # amplifica SOLO el movimiento (diferencia con la placa), no el brillo ni el grano
            pred = np.clip(zona_ref + ganancia * (pred - zona_ref), 0, 255)
        return (pred * mm_local + zona_ref * (1 - mm_local)).astype(np.uint8)

    salida = []
    prev, cur = None, _crudo(0)          # cada fotograma se calcula UNA vez
    for k in range(n_frames):
        nxt = _crudo(k + 1) if k + 1 < n_frames else cur
        p0 = prev if prev is not None else cur
        if textura_estable and n_frames > 2:
            mov = 0.25 * (p0 - zona_ref) + 0.5 * (cur - zona_ref) + 0.25 * (nxt - zona_ref)
            pred = zona_ref + 1.25 * mov
        else:
            pred = cur
        parche = _acabado(pred)
        if devolver_parche:
            # 168×168 en vez de 720×1280: 12 s de diálogo pasaban de 790 MB en RAM y el
            # rodaje entero moría por OOM (exit 137) en una máquina de 2 GB.
            salida.append(parche)
        else:
            cuadro = img.copy()
            cuadro[y:y + h, x:x + w] = parche
            salida.append(cuadro)
        if progreso and (k % 20 == 0 or k == n_frames - 1):
            progreso(f"      · wav2lip {k + 1}/{n_frames}")
        prev, cur = cur, nxt
    return salida


def detalle_escalado(detalle: np.ndarray, w: int, h: int) -> np.ndarray:
    import cv2
    return cv2.resize(detalle, (w, h), interpolation=cv2.INTER_LINEAR)
