# Prototype v0.1 — CSI presence detection (DA1 WiFi Sensing)

> **v0.1 = replay of the public WiCount dataset. No ESP32 boards were used.** Every number below was produced by running the code in this repo on those files.

## Results
| What | Result | Where |
|---|---|---|
| Packet rate / loss (15 captures) | 80–94 Hz, 0 lost by sequence, 0 malformed data lines | `docs/dsp-notes.md` §1 |
| DSP | resample 100 Hz → Hampel → Butterworth 10 Hz → PCA → STFT, with before/after spectrograms | `docs/dsp-notes.md` §2–3 |
| Presence, 10 trials | **10/10** correct (target ≥ 8/10) | `video/da1_presence_demo_v0.1.mp4`, `results/trials.csv` |
| Presence, all held-out windows | 99.0 % accuracy, 0/29 false alarms, 8/771 misses | `results/eval.json` |
| Tests | 13 pytest tests (parser, malformed lines, loss stats, detector) | `tests/test_parser.py` |

## Run it (Windows / macOS / Linux, Python 3.10+)
```bash
pip install -r requirements.txt
python -m pytest -q                                                    # 13 passed
python tools/run_presence.py samples/sample_2min.csv --calib-seconds 30  # EMPTY ... then PRESENT after 60 s
python tools/make_figures.py                                           # redraws docs/img/*.png
# full evaluation + video need the WiCount files (download: https://huggingface.co/datasets/RS2002/WiCount)
python tools/evaluate.py <path>/WiCount/data
python tools/render_video.py <path>/WiCount/data video/da1_presence_demo_v0.1.mp4
```
Use your own ESP32 capture (esp-csi `CSI_DATA` CSV, saved from serial):
```bash
python tools/run_presence.py my_capture.csv --calib-file my_empty_room.csv [--mqtt localhost]
```
With `--mqtt`, the zone state is published to `wifisense/v1/<site>/<zone>/state` (retained, QoS 1). This is the same topic as in `docs/DESIGN.md`.

## Files
```
csi/parser.py      ESP32 CSI_DATA / JSON parser, malformed-line counting, link stats
csi/dsp.py         resample, Hampel, Butterworth, PCA, STFT, window features
csi/presence.py    empty-room calibration + hysteresis detector
tools/             run_presence.py, evaluate.py, make_figures.py, make_sample.py, render_video.py,
                   serial_logger.py (save ESP32 serial to CSV - not tested with a board yet)
samples/           sample_2min.csv (anonymised: MAC zeroed, fake date) + labels
results/           eval.json, trials.csv (made by evaluate.py)
docs/dsp-notes.md  link table, DSP choices, spectrograms, results, limits
```

## How it works (5 lines)
1. When a person moves in the room, the WiFi signal bounces differently, so the CSI amplitude of many subcarriers changes together.
2. We clean the signal: even 100 Hz timing, spikes removed (Hampel), and noise above 10 Hz removed (low-pass).
3. PCA merges the 52 subcarriers into one signal, and the STFT measures its energy at body-motion frequencies (0.3–5 Hz).
4. The threshold is set from 30 s of the empty room (ON = 2 × its 99th percentile). Hysteresis stops the state from flickering.
5. Limits: one public room, only 60 s of empty data, and not yet run on our boards. v0.2 = our own capture + live MQTT.

## Data and licence
- WiCount: https://huggingface.co/datasets/RS2002/WiCount (paper: CSI-BERT2, arXiv 2412.06861).
- No licence is stated on the page (**UNVERIFIED**). For that reason this repo contains only a 2-minute anonymised excerpt, with credit to the authors.
