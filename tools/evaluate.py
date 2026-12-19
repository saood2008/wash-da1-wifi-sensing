#!/usr/bin/env python3
"""
evaluate.py - Honest evaluation of the v0.1 presence detector on the public WiCount captures.

Protocol (fixed, seed 42)
  * Calibration: first 29 s of the only empty-room file (0 people). Never used for testing.
  * Held-out EMPTY data: seconds 29-59 of that file.  Held-out PRESENCE data: all 14 files with 1-3 people.
  * Window-level test: every 2 s window (1 s hop) -> confusion matrix, accuracy, false-alarm rate, miss rate.
  * Trial test (what the video shows): 10 clips of 6 s, 5 EMPTY (29-35, 35-41 ... 53-59 s) + 5 PRESENCE
    (random 6 s clip from 5 different presence files). Detector is reset before each clip; the answer is
    its state at the end of the clip. Target from the assignment: >= 8/10 correct.
Writes results/eval.json and results/trials.csv.

How it works (5 lines)
  1. Loads every file with csi.parser and runs csi.dsp.preprocess once per file.
  2. Computes 2 s-window motion energies (window_features).
  3. Calibrates ON/OFF thresholds on the empty calibration windows only.
  4. Runs the PresenceDetector over test windows / clips and compares with the folder label (0 = empty).
  5. Saves numbers to results/ so the README and video use exactly the same results.
"""
import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from csi.parser import load, link_stats            # noqa: E402
from csi.dsp import preprocess, window_features      # noqa: E402
from csi.presence import Calibration, PresenceDetector  # noqa: E402

DATA = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/data/wicount/data"
OUT = os.path.join(os.path.dirname(__file__), "..", "results")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(42)

files = sorted(glob.glob(os.path.join(DATA, "*", "*.csv")))
per = {}
links = []
for f in files:
    seq, t, rssi, csi, st = load(f)
    p = preprocess(t, csi)
    F = window_features(p["filtered"])[:, 0]          # F[i] = window [i, i+2) s
    people = int(os.path.basename(os.path.dirname(f)))
    per[f] = (people, F)
    s = link_stats(seq, t, st)
    s.update(file=os.path.basename(f), people=people, hampel_replaced_pct=round(100 * p["outliers"] / p["raw"].size, 2))
    links.append(s)

empty_f = [f for f in files if per[f][0] == 0][0]
E = per[empty_f][1]
cal = Calibration.from_empty(E[:28])                  # windows fully inside 0-29 s
test_empty = E[29:]                                   # windows 29-31 s ... 57-59 s: no overlap with calibration
test_pres = np.concatenate([per[f][1] for f in files if per[f][0] > 0])

# window-level, streaming with hysteresis per file
def stream(F):
    d = PresenceDetector(cal)
    return np.array([d.update(e) for e in F])

pred_e = stream(test_empty)
pred_p = np.concatenate([stream(per[f][1])[3:] for f in files if per[f][0] > 0])  # skip 3 s start-up per file
tn, fp = int((~pred_e).sum()), int(pred_e.sum())
tp, fn = int(pred_p.sum()), int((~pred_p).sum())

# trials
trials = []
for k in range(5):
    seg = E[29 + 6 * k: 29 + 6 * k + 5]               # 5 windows cover 6 s
    assert len(seg) == 5
    trials.append(("empty", 0, os.path.basename(empty_f), 29 + 6 * k, seg))
pres_files = [f for f in files if per[f][0] > 0 and "19-27-21" not in f]   # sample file kept out
chosen = rng.choice(len(pres_files), 5, replace=False)
for idx in chosen:
    f = pres_files[idx]
    F = per[f][1]
    s0 = int(rng.integers(0, len(F) - 5))
    trials.append(("presence", per[f][0], os.path.basename(f), s0, F[s0:s0 + 5]))
order = rng.permutation(10)
rows = []
for n, i in enumerate(order, 1):
    lab, people, fn_, s0, seg = trials[i]
    d = PresenceDetector(cal)
    st_ = [d.update(e) for e in seg][-1]
    pred = "presence" if st_ else "empty"
    rows.append(dict(trial=n, truth=lab, people=people, file=fn_, start_s=s0, end_s=s0 + 6,
                     energy_median=round(float(np.median(seg)), 3), predicted=pred, correct=pred == lab))
with open(os.path.join(OUT, "trials.csv"), "w", newline="") as fo:
    w = csv.DictWriter(fo, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)

res = dict(calibration=cal.__dict__, window_level=dict(
    tn=tn, fp=fp, tp=tp, fn=fn, accuracy=round((tn + tp) / (tn + fp + tp + fn), 4),
    false_alarm_rate=round(fp / max(1, tn + fp), 4), miss_rate=round(fn / max(1, tp + fn), 4)),
    trials_correct=int(sum(r["correct"] for r in rows)), trials_total=len(rows), link=links)
json.dump(res, open(os.path.join(OUT, "eval.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "link"}, indent=1))
for r in rows:
    print(r)
