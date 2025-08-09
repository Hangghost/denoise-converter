from __future__ import annotations

import numpy as np
import librosa


def denoise_spectral(
    samples: np.ndarray,
    sample_rate: int,
    strength: str = "medium",
) -> np.ndarray:
    """Simple spectral gating / subtraction.

    Parameters
    ----------
    samples: 1D float32 mono waveform in [-1, 1]
    sample_rate: processing sample rate
    strength: 'low' | 'medium' | 'high'
    """

    assert samples.ndim == 1, "Only mono supported in MVP"
    y = samples.astype(np.float32, copy=False)

    if strength not in {"low", "medium", "high"}:
        strength = "medium"

    if sample_rate >= 48000:
        n_fft = 2048
        hop_length = 512
        win_length = 2048
    else:
        n_fft = 1024
        hop_length = 256
        win_length = 1024

    stft = librosa.stft(y, n_fft=n_fft, hop_length=hop_length, win_length=win_length, window="hann")
    mag, phase = np.abs(stft), np.exp(1j * np.angle(stft))

    # Noise profile via low-percentile across time per frequency bin
    q = {"low": 15.0, "medium": 20.0, "high": 30.0}[strength]
    noise_mag = np.percentile(mag, q=q, axis=1, keepdims=True).astype(np.float32)

    # Soft mask
    eps = 1e-8
    beta = {"low": 0.6, "medium": 0.8, "high": 1.0}[strength]
    floor = {"low": 0.25, "medium": 0.12, "high": 0.06}[strength]

    mask = 1.0 - (noise_mag / (mag + eps)) ** beta
    mask = np.clip(mask, floor, 1.0).astype(np.float32)

    # Temporal smoothing (3-frame moving average)
    kernel = np.array([0.25, 0.5, 0.25], dtype=np.float32)[:, None]
    mask = np.apply_along_axis(lambda m: np.convolve(m, kernel.ravel(), mode="same"), axis=1, arr=mask)
    mask = np.asarray(mask, dtype=np.float32)

    enhanced_mag = mag * mask
    enhanced_stft = enhanced_mag * phase
    y_hat = librosa.istft(enhanced_stft, hop_length=hop_length, win_length=win_length, window="hann", length=len(y))

    # Output normalization to prevent sporadic overs
    peak = np.max(np.abs(y_hat)) + 1e-9
    if peak > 1.0:
        y_hat = (y_hat / peak).astype(np.float32)
    else:
        y_hat = y_hat.astype(np.float32)

    return y_hat


