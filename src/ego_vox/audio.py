from __future__ import annotations
import numpy as np
import soundfile as sf
from pathlib import Path


def load_audio(path: str):
    data, sr = sf.read(path, dtype="float32", always_2d=True)
    return data, int(sr)


def save_audio(path: str, data: np.ndarray, sr: int):
    data = np.asarray(data, dtype=np.float32)
    peak = float(np.max(np.abs(data))) if data.size else 0.0
    if peak > 1.0:
        data = data / peak * 0.999
    sf.write(path, data, sr, subtype="PCM_24")


def apply_basic_chain(data: np.ndarray, sr: int, gain_db=0.0, pan=0.0,
                      delay_ms=0.0, delay_mix=0.0, reverb_mix=0.0,
                      width=1.0, comp=0.0):
    x = np.asarray(data, dtype=np.float32).copy()
    if x.ndim == 1:
        x = np.column_stack([x, x])
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    # Simple peak compressor; intentionally transparent at zero.
    if comp > 0:
        threshold = 10 ** (-18 / 20)
        mag = np.abs(x)
        over = mag > threshold
        x[over] = np.sign(x[over]) * (threshold + (mag[over] - threshold) / (1 + comp * 4))
    # Mid/side stereo width.
    mid = (x[:, 0] + x[:, 1]) * 0.5
    side = (x[:, 0] - x[:, 1]) * 0.5 * float(width)
    x[:, 0], x[:, 1] = mid + side, mid - side
    # Equal-power pan.
    p = float(np.clip(pan, -1, 1))
    x[:, 0] *= np.cos((p + 1) * np.pi / 4) * np.sqrt(2)
    x[:, 1] *= np.sin((p + 1) * np.pi / 4) * np.sqrt(2)
    # Feedback-free delay.
    if delay_ms > 0 and delay_mix > 0:
        n = max(1, int(sr * delay_ms / 1000))
        delayed = np.zeros_like(x)
        if n < len(x):
            delayed[n:] = x[:-n]
        x = x * (1 - delay_mix) + delayed * delay_mix
    # Lightweight diffuse reverb from short decorrelated taps.
    if reverb_mix > 0:
        wet = np.zeros_like(x)
        for ms, gain in ((31, .28), (47, .20), (71, .14), (113, .09)):
            n = int(sr * ms / 1000)
            if n < len(x):
                wet[n:, 0] += x[:-n, 1] * gain
                wet[n:, 1] += x[:-n, 0] * gain
        x = x * (1 - reverb_mix) + wet * reverb_mix
    x *= 10 ** (float(gain_db) / 20)
    return np.clip(x, -1.0, 1.0)


def mix_tracks(tracks, sr):
    active = [t for t in tracks if t.get("audio") is not None]
    if not active:
        return np.zeros((1, 2), dtype=np.float32)
    end = max(int(t.get("offset", 0)) + len(t["audio"]) for t in active)
    out = np.zeros((end, 2), dtype=np.float32)
    for t in active:
        a = t["audio"]
        if a.ndim == 1: a = np.column_stack([a, a])
        if a.shape[1] == 1: a = np.repeat(a, 2, axis=1)
        start = int(t.get("offset", 0))
        out[start:start+len(a)] += apply_basic_chain(
            a, sr, gain_db=t.get("gain_db", 0), pan=t.get("pan", 0),
            delay_ms=t.get("delay_ms", 0), delay_mix=t.get("delay_mix", 0),
            reverb_mix=t.get("reverb_mix", 0), width=t.get("width", 1),
            comp=t.get("comp", 0))
    peak = np.max(np.abs(out))
    if peak > .99: out *= .99 / peak
    return out
