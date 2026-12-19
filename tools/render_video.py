#!/usr/bin/env python3
"""
render_video.py - Render the <=90 s demo video (10 presence trials) from the real pipeline output.

Every number on screen is computed here by csi.parser / csi.dsp / csi.presence from the WiCount
CSV files listed in results/trials.csv - nothing is typed in by hand. It is a REPLAY of a public dataset,
not a live capture (no ESP32 boards were used); the video says so on every frame.

How it works (5 lines)
  1. Reads results/trials.csv (made by tools/evaluate.py) and loads each trial's 6 s clip.
  2. Runs preprocess -> window energies -> PresenceDetector exactly like run_presence.py.
  3. Draws each frame with OpenCV: scrolling CSI heatmap, energy bar vs ON/OFF thresholds, state badge.
  4. Shows truth vs prediction and a running score after each trial.
  5. Encodes with ffmpeg (H.264, 15 fps). Usage: python tools/render_video.py <wicount/data dir> out.mp4
"""
import csv
import glob
import json
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from csi.parser import load            # noqa: E402
from csi.dsp import preprocess, window_features  # noqa: E402
from csi.presence import Calibration, PresenceDetector  # noqa: E402

DATA, OUT = sys.argv[1], sys.argv[2]
ROOT = os.path.join(os.path.dirname(__file__), "..")
FPS, W, H = 15, 1280, 720
ev = json.load(open(os.path.join(ROOT, "results", "eval.json")))
cal = Calibration(**ev["calibration"])
trials = list(csv.DictReader(open(os.path.join(ROOT, "results", "trials.csv"))))
font, AA = cv2.FONT_HERSHEY_SIMPLEX, cv2.LINE_AA
BG, FG, MUT = (24, 22, 20), (240, 240, 240), (150, 150, 150)
GREEN, GREY, RED, ORANGE = (90, 190, 70), (120, 120, 120), (70, 70, 220), (60, 160, 235)

cache = {}
def file_data(name):
    if name not in cache:
        f = glob.glob(os.path.join(DATA, "*", name))[0]
        seq, t, rssi, csi, st = load(f)
        p = preprocess(t, csi)
        cache[name] = (p["filtered"], window_features(p["filtered"])[:, 0])
    return cache[name]

def txt(img, s, x, y, sc=0.7, c=FG, th=1):
    cv2.putText(img, s, (x, y), font, sc, c, th, AA)

def footer(img):
    txt(img, "REPLAY of public dataset WiCount (ESP32 CSI log, 2.4 GHz ch 12, 52 subcarriers) - not a live capture, no boards used",
        30, H - 20, 0.5, MUT)
    txt(img, "DA1 WiFi Sensing - prototype v0.1", W - 330, 32, 0.55, MUT)

frames = []
def card(lines, secs):
    img = np.full((H, W, 3), BG, np.uint8)
    y = 200
    for s, sc, c in lines:
        txt(img, s, 80, y, sc, c, 2 if sc > 1 else 1); y += int(60 * max(sc, 0.8))
    footer(img)
    frames.extend([img] * int(secs * FPS))

links = ev["link"]
rate = np.mean([l["rate_hz"] for l in links]); loss = sum(l["lost_by_seq"] for l in links)
card([("WiFi CSI presence detection - v0.1", 1.3, FG),
      ("Zone monitoring for the smart factory (DA1)", 0.8, MUT),
      ("Pipeline: parse -> 100 Hz resample -> Hampel -> 10 Hz low-pass -> PCA -> STFT energy -> threshold", 0.6, FG),
      (f"Calibrated on 29 s of EMPTY room:  ON > {cal.thr_on:.2f}   OFF < {cal.thr_off:.2f}", 0.7, ORANGE),
      ("10 trials of 6 s each, never used for calibration. Target: >= 8/10 correct", 0.7, FG)], 6)
card([("Link check on all 15 captures", 1.1, FG),
      (f"packets/s: {rate:.1f} average    sequence loss: {loss} packets    malformed data lines: "
       f"{sum(l['malformed_lines'] for l in links)}", 0.7, FG),
      (f"median packet gap {np.median([l['dt_median_ms'] for l in links]):.1f} ms,  "
       f"worst p99 gap {max(l['dt_p99_ms'] for l in links):.1f} ms", 0.7, FG),
      ("(full table in docs/dsp-notes.md)", 0.6, MUT)], 5)

score = 0
for n, tr in enumerate(trials, 1):
    filt, F = file_data(tr["file"])
    s0 = int(tr["start_s"])
    seg_e = F[s0:s0 + 5]
    clip = filt[s0 * 100:(s0 + 6) * 100]                     # 600 x 52 (filtered amplitude)
    z = clip - clip.mean(axis=0)
    z = np.clip((z / 6.0 + 0.5) * 255, 0, 255).astype(np.uint8)   # fixed scale: same for every trial
    heat = cv2.applyColorMap(cv2.resize(z.T, (720, 312), interpolation=cv2.INTER_NEAREST), cv2.COLORMAP_VIRIDIS)
    det = PresenceDetector(cal)
    states = [det.update(e) for e in seg_e]                    # state after 2,3,4,5,6 s
    pred = "presence" if states[-1] else "empty"
    ok = pred == tr["truth"]
    nfr = int(6.5 * FPS)
    for fi in range(nfr):
        tsec = min(6.0, fi / FPS)
        img = np.full((H, W, 3), BG, np.uint8)
        txt(img, f"Trial {n}/10", 30, 60, 1.1, FG, 2)
        txt(img, f"clip: {tr['file'][:23]}  {s0}-{s0+6} s", 30, 95, 0.55, MUT)
        # heatmap reveal
        x0, y0 = 30, 130
        cols = int(720 * tsec / 6)
        img[y0:y0 + 312, x0:x0 + cols] = heat[:, :cols]
        cv2.rectangle(img, (x0, y0), (x0 + 720, y0 + 312), (70, 70, 70), 1)
        txt(img, "filtered |CSI|, 52 subcarriers (rows) x time", x0, y0 + 340, 0.55, MUT)
        txt(img, f"t = {tsec:4.1f} s", x0 + 620, y0 + 340, 0.55, MUT)
        # energy bar (log scale 0.05..50)
        k = min(4, max(-1, int(tsec) - 2))
        e = seg_e[k] if k >= 0 else None
        bx, by, bh = 820, 130, 312
        def ypos(v):
            return int(by + bh - (np.log10(v) - np.log10(0.05)) / 3.0 * bh)
        cv2.rectangle(img, (bx, by), (bx + 60, by + bh), (60, 60, 60), 1)
        if e is not None:
            yy = max(by, ypos(max(e, 0.05)))
            cv2.rectangle(img, (bx + 1, yy), (bx + 59, by + bh - 1), (219, 111, 42), -1)
            txt(img, f"energy {e:.2f}", bx + 75, max(yy, by + 15), 0.6, FG)
        for v, c, lab in ((cal.thr_on, RED, "ON"), (cal.thr_off, ORANGE, "OFF")):
            cv2.line(img, (bx - 8, ypos(v)), (bx + 68, ypos(v)), c, 2, AA)
            txt(img, lab, bx - 50, ypos(v) + 5, 0.5, c)
        txt(img, "motion energy (log)", bx - 10, by + bh + 28, 0.55, MUT)
        # state badge
        st = states[k] if k >= 0 else False
        badge = "PRESENT" if st else ("EMPTY" if k >= 0 else "warming up")
        cv2.rectangle(img, (30, 500), (430, 580), GREEN if st else GREY, -1)
        txt(img, badge, 50, 555, 1.3, FG, 3)
        txt(img, "detector state", 30, 605, 0.55, MUT)
        if fi >= 6 * FPS:
            truth = f"truth: {tr['truth'].upper()} ({tr['people']} people)"
            txt(img, truth, 470, 535, 0.8, FG, 2)
            txt(img, "CORRECT" if ok else "WRONG", 470, 580, 1.0, GREEN if ok else RED, 2)
        txt(img, f"score {score + (ok if fi >= 6 * FPS else 0)}/{n if fi >= 6 * FPS else n - 1}", 1060, 560, 1.0, FG, 2)
        footer(img)
        frames.append(img)
    score += ok

wl = ev["window_level"]
card([(f"Result: {score}/10 trials correct (target >= 8/10)", 1.2, GREEN if score >= 8 else RED),
      (f"All held-out 2 s windows: accuracy {100*wl['accuracy']:.1f} %  false alarms {wl['fp']}/{wl['fp']+wl['tn']}"
       f"  misses {wl['fn']}/{wl['fn']+wl['tp']}", 0.7, FG),
      ("Limits: one room, one session, only 60 s of empty-room data, public replay.", 0.7, ORANGE),
      ("Next (v0.2): our own ESP32 capture in the lab zone, more empty-room data, live MQTT.", 0.7, FG)], 7)

p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                      "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for f in frames:
    p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
print("video", OUT, "frames", len(frames), "seconds", round(len(frames) / FPS, 1), "score", score)
