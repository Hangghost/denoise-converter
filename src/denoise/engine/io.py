from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import numpy as np
import soundfile as sf
import librosa


@dataclass
class AudioData:
    samples: np.ndarray  # shape: (num_samples,)
    sample_rate: int
    num_channels: int
    original_sample_rate: int


def _probe_audio(path: Path) -> Tuple[int, int]:
    """Probe using librosa to be robust to compressed formats."""
    y, sr = librosa.load(str(path), sr=None, mono=False)
    if y.ndim == 1:
        ch = 1
    else:
        ch = y.shape[0]
    return sr, ch


def load_audio(path: Path, target_sr: int = 32000, mono: bool = True) -> AudioData:
    path = Path(path)
    orig_sr, orig_ch = _probe_audio(path)

    # librosa 會自動解碼多數格式；先以原始取樣率讀取後重取樣
    y0, sr0 = librosa.load(str(path), sr=None, mono=False)
    if y0.ndim == 1:
        y_mono = y0
    else:
        y_mono = np.mean(y0, axis=0)
    if target_sr is not None and sr0 != target_sr:
        y = librosa.resample(y_mono, orig_sr=sr0, target_sr=target_sr, res_type="soxr_vhq")
        sr = target_sr
    else:
        y = y_mono
        sr = sr0
    if not mono and orig_ch > 1:
        # MVP 僅輸出單聲道；若未來支援多聲道可在此擴展
        pass
    y = np.asarray(y, dtype=np.float32)
    return AudioData(samples=y, sample_rate=sr, num_channels=1 if mono else orig_ch, original_sample_rate=orig_sr)


def save_audio(path: Path, audio: AudioData, subtype: str = "PCM_16") -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = audio.samples
    if data.ndim == 1:
        sf.write(str(path), data, audio.sample_rate, subtype=subtype)
    else:
        # (num_samples, num_channels)
        sf.write(str(path), data, audio.sample_rate, subtype=subtype)


