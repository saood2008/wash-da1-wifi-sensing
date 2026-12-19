"""
csi/presence.py - Threshold presence detector with empty-room calibration and hysteresis.

How it works (5 lines)
  1. Calibrate: record ~30 s of the EMPTY room, compute motion energy for every 2 s window.
  2. Threshold ON  = 2.0 x the 99th percentile of the empty-room energy (safety margin for noise).
     Threshold OFF = 1.2 x that percentile (lower, so the state does not flicker - "hysteresis").
  3. Every 1 s a new 2 s window gives one energy value; the median of the last 3 values is used
     (one noisy window cannot flip the state).
  4. EMPTY -> PRESENT when the smoothed energy > ON; PRESENT -> EMPTY when it drops < OFF.
  5. The detector only knows "someone is moving/breathing in the room or not" - it does not count people.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np


@dataclass
class Calibration:
    p99_empty: float
    thr_on: float
    thr_off: float
    n_windows: int

    @classmethod
    def from_empty(cls, energies: np.ndarray, k_on: float = 2.0, k_off: float = 1.2) -> "Calibration":
        p99 = float(np.percentile(energies, 99))
        return cls(p99, k_on * p99, k_off * p99, int(len(energies)))


class PresenceDetector:
    def __init__(self, cal: Calibration, smooth: int = 3):
        self.cal = cal
        self.buf: deque = deque(maxlen=smooth)
        self.present = False

    def update(self, energy: float) -> bool:
        self.buf.append(energy)
        e = float(np.median(self.buf))
        if not self.present and e > self.cal.thr_on:
            self.present = True
        elif self.present and e < self.cal.thr_off:
            self.present = False
        return self.present

    def reset(self):
        self.buf.clear()
        self.present = False
