# DSP notes — DA1 WiFi Sensing, prototype v0.1

**Data used:** this is a replay of the public **WiCount** dataset (https://huggingface.co/datasets/RS2002/WiCount, linked to the CSI-BERT2 paper, arXiv 2412.06861, DOI 10.1109/TMC.2025.3640420). No ESP32 boards were used for v0.1, and the files were not captured by us.
- Measured from the files: ESP32 `CSI_DATA` log format, channel 12 (2.4 GHz), 104 values per packet (52 subcarriers), about 12 ms between packets.
- There are 15 captures of 60 s each, with 0, 1, 2 or 3 people in the room.
- Licence: **none stated on the dataset page (UNVERIFIED)**. Because of that, we only include a 2-minute anonymised excerpt in `samples/`. The full set has to be downloaded from the link above.
- Room, layout and sensor positions: not described on the pages we opened (**UNVERIFIED**).

## How it works (5 lines)
1. `csi/parser.py` turns every log line into (sequence number, time, RSSI, 52 complex values). It skips broken lines and counts them.
2. `csi/dsp.py` takes the amplitude and resamples it to an even 100 Hz grid. A Hampel filter then removes spikes, and a 10 Hz low-pass removes fast noise.
3. PCA merges the 52 subcarriers into one signal, PC1. The STFT then measures how much energy PC1 has between 0.3 and 5 Hz (body motion).
4. `csi/presence.py` compares that energy with a threshold learned from the empty room. Hysteresis stops the state from flickering.
5. `tools/evaluate.py` tests this on data that was never used for calibration. `tools/render_video.py` turns the same results into the video.

## 1. Capture quality: packet rate and loss (all 15 captures)
Measured by `csi.parser.link_stats` (run `python tools/evaluate.py`; the numbers are saved in `results/eval.json`).
- **Loss** = gaps in the sequence numbers.
- **Malformed** = data lines that could not be parsed. Blank separator lines are not counted.

| File | People | Packets | Rate (Hz) | Lost (seq) | Loss % | Malformed | Median gap ms | p99 gap ms | Gaps >100 ms | Hampel replaced % |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023-12-21_19-23-53-985 | 0 | 5218 | 87.0 | 0 | 0.0 | 0 | 11.99 | 20.4 | 0 | 1.27 |
| 2023-12-21_19-27-21-930 | 1 | 4780 | 79.7 | 0 | 0.0 | 0 | 12.0 | 32.84 | 1 | 1.09 |
| 2023-12-21_19-31-17-706 | 1 | 5189 | 86.5 | 0 | 0.0 | 0 | 12.0 | 20.27 | 0 | 1.13 |
| 2023-12-21_19-34-42-783 | 1 | 5234 | 87.2 | 0 | 0.0 | 0 | 11.99 | 20.31 | 0 | 0.93 |
| 2023-12-21_19-37-36-861 | 1 | 5163 | 86.1 | 0 | 0.0 | 0 | 12.0 | 20.49 | 0 | 1.05 |
| 2023-12-21_19-40-12-110 | 1 | 5421 | 90.4 | 0 | 0.0 | 0 | 11.99 | 20.0 | 0 | 0.8 |
| 2023-12-21_19-42-28-267 | 1 | 5644 | 94.1 | 0 | 0.0 | 0 | 11.99 | 19.75 | 0 | 0.8 |
| 2023-12-21_19-45-07-501 | 1 | 5128 | 85.5 | 0 | 0.0 | 0 | 12.0 | 21.79 | 0 | 0.87 |
| 2023-12-21_19-47-14-669 | 2 | 5376 | 89.6 | 0 | 0.0 | 0 | 11.99 | 20.01 | 0 | 0.8 |
| 2023-12-21_19-49-37-940 | 2 | 5307 | 88.5 | 0 | 0.0 | 0 | 11.99 | 20.02 | 0 | 0.86 |
| 2023-12-21_19-54-01-269 | 2 | 5141 | 85.7 | 0 | 0.0 | 0 | 12.0 | 21.4 | 0 | 0.79 |
| 2023-12-21_19-56-22-903 | 2 | 5467 | 91.1 | 0 | 0.0 | 0 | 11.99 | 20.0 | 0 | 0.85 |
| 2023-12-21_20-02-00-329 | 2 | 5221 | 87.0 | 0 | 0.0 | 0 | 11.99 | 20.84 | 0 | 0.91 |
| 2023-12-21_20-04-39-406 | 2 | 5423 | 90.4 | 0 | 0.0 | 0 | 11.99 | 20.01 | 0 | 0.86 |
| 2023-12-21_20-07-25-709 | 3 | 4906 | 82.0 | 0 | 0.0 | 0 | 12.0 | 20.66 | 1 | 1.01 |

**Reading the table**
- The rate is 80–94 packets/s. That is below a 100 Hz target, but steady (median gap 12 ms).
- No sequence numbers are missing. Only 2 gaps longer than 100 ms appear in 15 minutes.
- In the raw files, about half of the lines are blank separator rows. The parser ignores them, and they are not lost packets.
- **Our own boards will be different.** Once we capture with our ESP32s, this same table must be produced again for our setup. The code for that already exists: `python tools/run_presence.py <capture> ...` prints the `[link]` line.

## 2. Pipeline, step by step (why each step exists)
| Step | Setting | Why |
|---|---|---|
| Amplitude `|H|` | per subcarrier | ESP32 phase jumps between packets: there is no shared clock between TX and RX, so phase needs calibration we do not have yet. |
| Resample | linear interpolation, 100 Hz | Packets arrive at 80–94 Hz with jitter. Filters and the STFT need equal time steps. |
| Hampel | ±15 samples (0.31 s), 3 × MAD | Removes single-packet spikes (about 1 % of samples, see the table) without blurring edges. A moving average would smear them instead. |
| Butterworth low-pass | 4th order, 10 Hz, zero-phase (`sosfiltfilt`) | Human motion and breathing are below about 10 Hz. Zero-phase filtering adds no delay to the signal (the offline replay can use it; live mode would need a causal filter — see Limits). |
| Remove mean | per window | Removes the static multipath (furniture and walls). Only changes remain. |
| PCA | 52 subcarriers → PC1, not standardised | A moving person changes many subcarriers together, and PC1 collects this shared change. We do **not** standardise: standardising would make an empty-room window look as "loud" as one with a person. |
| STFT | Hann 1.28 s, 50 % overlap; energy 0.3–5 Hz | Gives the motion energy in the frequency band of body motion. Very slow drift below 0.3 Hz is ignored. |
| Decision | 2 s window, 1 s hop, median of last 3, ON = 2 × p99(empty), OFF = 1.2 × p99(empty) | The thresholds come from the empty room only. Hysteresis plus the median stop one noisy window from flipping the state. |

## 3. Spectrograms before / after filtering
Made from `samples/sample_2min.csv` (60 s empty + 60 s one person) by `python tools/make_figures.py`.

![Spectrogram of PC1 before and after filtering](img/spectrogram_before_after.png)

**What changes after filtering**
- Before filtering, broadband noise reaches up to 50 Hz in both halves, and the empty room shows vertical spike stripes.
- After Hampel + low-pass, everything above about 10 Hz is gone and so are the stripes.
- The 0–10 Hz energy appears only when the person is there (60–120 s).

![One subcarrier, raw vs filtered](img/subcarrier_zoom.png)

![Energy and decision over time](img/presence_timeline.png)

In the sample, the empty-room energy stays at 0.13–0.6, and with a person it is mostly 2–20. The state switches to PRESENT about 2 s after the person segment begins, and it stays there: the dips to about 0.7 do not fall below OFF for 3 windows in a row.

## 4. Results (held-out data, `python tools/evaluate.py`)
- Calibration: first 29 s of the empty file → p99 = 0.569, **ON > 1.14, OFF < 0.68**.
- **Window level** (2 s windows; empty = 29–59 s of the empty file, presence = all 14 files with 1–3 people):

| | predicted EMPTY | predicted PRESENT |
|---|---|---|
| truly empty (29 windows) | 29 | 0 |
| truly present (771 windows) | 8 | 763 |

  - Accuracy: **99.0 %**.
  - False alarms: **0 %**.
  - Misses: **1.0 %**.
- **Trials** (what the video shows): 10 clips of 6 s each.
  - 5 empty and 5 with 1–3 people, picked with seed 42.
  - The file used for the sample CSV was left out.
  - Clips are shown in random order.
  - Result: **10/10 correct** (target ≥ 8/10). Details are in `results/trials.csv`.

## 5. Limits (be honest in the demo)
- **Only 60 s of empty-room data exist** in WiCount, so the empty side is tested on just 29 windows. A 0 % false-alarm rate on 29 windows is weak evidence: the 95 % upper bound is about 10 % (rule of three, 3 / 29).
- All files come from one room and one session (21 Dec 2023, evening). A different room, people standing still, or machines moving in a factory will behave differently. The threshold **must be re-calibrated on site**.
- Presence here means "someone is moving in the room". A person sitting perfectly still may be missed. That case is not tested here.
- The zero-phase filter looks ahead in time, which is fine for offline replay. The live v0.2 needs a causal `sosfilt` with state, which adds about 50 ms of delay (not measured yet).
- Nothing was run on ESP32 boards. Packet rate and loss with our own hardware: **not measured yet**.
