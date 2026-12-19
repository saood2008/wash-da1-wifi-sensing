#!/usr/bin/env python3
"""make_figures.py - Figures for docs/dsp-notes.md from samples/sample_2min.csv (before/after filtering).
How it works: loads the sample, runs each DSP step, and saves PNGs to docs/img/. Run: python tools/make_figures.py"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from csi.parser import load
from csi.dsp import preprocess, pca, spectrogram, window_features
from csi.presence import Calibration, PresenceDetector

ROOT = os.path.join(os.path.dirname(__file__), "..")
IMG = os.path.join(ROOT, "docs", "img")
seq, t, rssi, csi, st = load(os.path.join(ROOT, "samples", "sample_2min.csv"))
p = preprocess(t, csi)
tt = p["t"] - p["t"][0]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

# 1 spectrogram of PC1 before vs after filtering (PCA on whole capture, no standardisation)
fig, ax = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True)
for a, key, title in ((ax[0], "raw", "BEFORE: raw amplitude (resampled to 100 Hz only)"),
                      (ax[1], "filtered", "AFTER: Hampel (outliers) + Butterworth 10 Hz low-pass")):
    pc, _ = pca(p[key], 1)
    f, ts, P = spectrogram(pc[:, 0])
    im = a.pcolormesh(ts, f, 10 * np.log10(P + 1e-9), shading="auto", vmin=-30, vmax=40, cmap="viridis")
    a.set_ylabel("Hz"); a.set_title(title, loc="left")
    a.axvline(60, color="w", ls="--", lw=1)
    a.text(30, 45, "empty room", color="w", ha="center"); a.text(90, 45, "1 person", color="w", ha="center")
ax[1].set_xlabel("time in sample (s)")
fig.colorbar(im, ax=ax, label="PC1 power (dB)")
fig.savefig(os.path.join(IMG, "spectrogram_before_after.png"), dpi=130, bbox_inches="tight"); plt.close(fig)

# 2 one subcarrier zoom: raw vs hampel vs low-pass
k = 20
m = (tt > 70) & (tt < 75)
fig, a = plt.subplots(figsize=(9, 3))
a.plot(tt[m], p["raw"][m, k], lw=0.8, color="#bbb", label="raw")
a.plot(tt[m], p["hampel"][m, k], lw=0.9, color="#e07b39", label="after Hampel")
a.plot(tt[m], p["filtered"][m, k], lw=1.6, color="#2a6fdb", label="after Hampel + low-pass")
a.set_xlabel("time (s)"); a.set_ylabel(f"|CSI| subcarrier {k}"); a.legend(frameon=False, ncol=3)
a.set_title("Zoom 70-75 s (person present): spikes removed, noise smoothed, motion kept", loc="left")
fig.savefig(os.path.join(IMG, "subcarrier_zoom.png"), dpi=130, bbox_inches="tight"); plt.close(fig)

# 3 energy + state over time
F = window_features(p["filtered"])[:, 0]
cal = Calibration.from_empty(F[:29]); d = PresenceDetector(cal)
S = [d.update(e) if i >= 30 else False for i, e in enumerate(F)]
x = np.arange(len(F)) + 2
fig, a = plt.subplots(figsize=(9, 3))
a.semilogy(x, F, color="#2a6fdb", lw=1.2, label="motion energy (2 s window)")
a.axhline(cal.thr_on, color="#d33", ls="--", lw=1, label=f"ON {cal.thr_on:.2f}")
a.axhline(cal.thr_off, color="#e9a23b", ls=":", lw=1, label=f"OFF {cal.thr_off:.2f}")
a.axvspan(0, 30, color="#eee", label="calibration (empty)")
a.fill_between(x, 1e-2, 1e2, where=S, color="#2ca02c", alpha=0.12, step="mid", label="state = PRESENT")
a.set_ylim(0.05, 50); a.set_xlabel("time in sample (s)"); a.legend(frameon=False, ncol=3, fontsize=8)
a.set_title("Presence decision on samples/sample_2min.csv", loc="left")
fig.savefig(os.path.join(IMG, "presence_timeline.png"), dpi=130, bbox_inches="tight"); plt.close(fig)
print("figures written to", IMG)
