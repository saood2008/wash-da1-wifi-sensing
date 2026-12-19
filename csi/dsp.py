"""
csi/dsp.py - DSP pipeline for CSI presence detection (DA1 WiFi Sensing, prototype v0.1).

Pipeline (each step is explained in docs/dsp-notes.md)
  1. amplitude      |H| per subcarrier (phase is too noisy on ESP32 without calibration)
  2. resample       to a uniform 100 Hz grid (packets arrive every ~12 ms with jitter)
  3. hampel         replace outliers (> 3 MAD from a 0.31 s moving median) per subcarrier
  4. lowpass        4th-order Butterworth, 10 Hz, zero-phase: human motion is < 10 Hz
  5. detrend/scale  remove each subcarrier's mean in the window (static multipath) and scale
  6. pca            principal components across the 52 subcarriers; PC1 carries the common motion
  7. stft           spectrogram of PC1 (1.28 s Hann window, 50 % overlap) -> motion energy 0.3-5 Hz

How it works (5 lines)
  1. A person in the room changes how WiFi bounces around, so the CSI amplitude of many subcarriers
     moves together; an empty room only shows small, uncorrelated noise.
  2. Hampel + low-pass remove spikes and high-frequency noise without smearing real motion.
  3. PCA squeezes 52 noisy subcarriers into one strong signal (PC1) that follows the common change.
  4. The STFT tells us *how much* energy that signal has at body-motion frequencies (0.3-5 Hz).
  5. Presence = this energy is clearly above what we measured in the empty room (see presence.py).
"""
from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfiltfilt, stft, detrend

FS = 100.0


def amplitude(csi: np.ndarray) -> np.ndarray:
    return np.abs(csi).astype(np.float32)


def resample_uniform(t_s: np.ndarray, x: np.ndarray, fs: float = FS) -> tuple[np.ndarray, np.ndarray]:
    """Linear interpolation of every column onto a uniform time grid."""
    t_new = np.arange(t_s[0], t_s[-1], 1.0 / fs)
    y = np.empty((len(t_new), x.shape[1]), dtype=np.float32)
    for k in range(x.shape[1]):
        y[:, k] = np.interp(t_new, t_s, x[:, k])
    return t_new, y


def hampel(x: np.ndarray, half_window: int = 15, n_sigma: float = 3.0) -> tuple[np.ndarray, int]:
    """Hampel filter per column. Returns filtered copy and number of replaced samples."""
    from numpy.lib.stride_tricks import sliding_window_view
    y = x.copy()
    pad = np.pad(x, ((half_window, half_window), (0, 0)), mode="edge")
    win = sliding_window_view(pad, 2 * half_window + 1, axis=0)        # (N, C, W)
    med = np.median(win, axis=2)
    mad = 1.4826 * np.median(np.abs(win - med[..., None]), axis=2)
    out = np.abs(x - med) > n_sigma * np.maximum(mad, 1e-6)
    y[out] = med[out]
    return y, int(out.sum())


def lowpass(x: np.ndarray, cutoff: float = 10.0, fs: float = FS, order: int = 4) -> np.ndarray:
    sos = butter(order, cutoff, btype="low", fs=fs, output="sos")
    return sosfiltfilt(sos, x, axis=0).astype(np.float32)


def pca(x: np.ndarray, n: int = 3, standardize: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """PCA over subcarriers on a (time x subcarrier) window. Returns (scores[time x n], explained_ratio[n]).
    standardize=False keeps the absolute amplitude scale, so a quiet empty room gives a small PC1
    (with standardize=True every window would look equally 'loud' and presence could not be seen)."""
    z = detrend(x, axis=0, type="constant")
    if standardize:
        z = z / (z.std(axis=0, keepdims=True) + 1e-6)
    u, s, vt = np.linalg.svd(z, full_matrices=False)
    var = s ** 2
    return (u[:, :n] * s[:n]).astype(np.float32), (var[:n] / var.sum()).astype(np.float32)


def spectrogram(sig: np.ndarray, fs: float = FS, nperseg: int = 128):
    f, t, z = stft(sig, fs=fs, window="hann", nperseg=nperseg, noverlap=nperseg // 2)
    return f, t, np.abs(z) ** 2


def preprocess(t_s: np.ndarray, csi: np.ndarray, fs: float = FS) -> dict:
    """Run steps 1-4 on a whole capture. Returns intermediate arrays for plots/notes."""
    amp = amplitude(csi)
    tu, au = resample_uniform(t_s, amp, fs)
    ah, n_out = hampel(au)
    al = lowpass(ah, 10.0, fs)
    return {"t": tu, "raw": au, "hampel": ah, "filtered": al, "outliers": n_out}


def motion_energy(window: np.ndarray, fs: float = FS, band=(0.3, 5.0)) -> float:
    """Feature for one window (time x subcarrier, already filtered): STFT energy of PC1 in the motion band,
    normalised by window length so different window sizes are comparable."""
    pc, _ = pca(window, 1)
    f, _, p = spectrogram(pc[:, 0] - pc[:, 0].mean(), fs, nperseg=min(128, len(pc)))
    m = (f >= band[0]) & (f <= band[1])
    return float(p[m].mean())


def window_features(filtered: np.ndarray, fs: float = FS, win_s: float = 2.0, hop_s: float = 1.0) -> np.ndarray:
    w, h = int(win_s * fs), int(hop_s * fs)
    feats = []
    for start in range(0, len(filtered) - w + 1, h):
        seg = filtered[start:start + w]
        # second feature: mean temporal std of amplitude across subcarriers (simple, robust)
        feats.append((motion_energy(seg, fs), float(seg.std(axis=0).mean())))
    return np.array(feats, dtype=np.float64)
