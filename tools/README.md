# tools/ — synthetic CSI generator, replay and rate check (DA1 · Session 3 · A1)

> **How it works (5 lines)**
> 1. ESP32 receivers will measure WiFi CSI 100 times per second; people change the signal.
> 2. Each frame is a ~600-byte JSON message on MQTT topic `wifisense/v1/<site>/<zone>/<node>/csi` (format in `docs/DESIGN.md` §3).
> 3. `synth_csi.py` creates that exact stream now, without hardware (empty → presence → motion, repeating).
> 4. `replay.py` plays a recorded `.jsonl` file back at its original rate, so tests always use the same data.
> 5. `rate_check.py` (or `mosquitto_sub`) proves the broker really receives ~100 msg/s.

| File | What it does |
|---|---|
| `synth_csi.py` | Synthetic CSI → MQTT and/or `.jsonl`, default **100 msg/s** (1 node × 100 Hz) |
| `replay.py` | Replays a `.jsonl` recording at its original timing (`--speed`, `--rate`, `--loop`) |
| `rate_check.py` | Counts msg/s on the broker; `--expect 100` prints PASS/FAIL (±5 %) |
| `requirements.txt` | Only `paho-mqtt` |
| `../samples/sample_10s.jsonl` | 10 s synthetic recording, 1,000 frames (4 s empty, 3 s presence, 3 s motion). Not stored in Git (600 kB); recreate it exactly (fixed seed) with: `py tools/synth_csi.py --no-mqtt --duration 10 --scenario empty:4,presence:3,motion:3 --out samples/sample_10s.jsonl` |

## Run it on Windows, step by step

**One-time setup**
1. Install **Python 3** from <https://www.python.org/downloads/>. In the installer, tick **"Add python.exe to PATH"**.
2. Install **Mosquitto** from <https://mosquitto.org/download/> (Windows 64-bit installer). Keep the default folder `C:\Program Files\mosquitto`.
3. Open **PowerShell** in the repository folder (in File Explorer: click the address bar, type `powershell`, press Enter).
4. Install the MQTT library:
   ```powershell
   py -m pip install -r tools/requirements.txt
   ```

**Each time (3 PowerShell windows)**
1. Window 1, start the broker and leave it open (skip this if the Mosquitto Windows service is already running):
   ```powershell
   & "C:\Program Files\mosquitto\mosquitto.exe" -v
   ```
2. Window 2, start the generator (100 msg/s, Ctrl+C to stop):
   ```powershell
   py tools/synth_csi.py
   ```
3. Window 3, watch the messages arrive:
   ```powershell
   & "C:\Program Files\mosquitto\mosquitto_sub.exe" -v -t "wifisense/v1/+/+/+/csi"
   ```
   Press Ctrl+C, then measure the rate:
   ```powershell
   py tools/rate_check.py --seconds 10 --expect 100
   ```
   Expected: about 100 msg/s every second, then `PASS`.

**Replay a recording**
```powershell
py tools/replay.py samples/sample_10s.jsonl            # ~100 msg/s for 10 s
py tools/replay.py samples/sample_10s.jsonl --loop     # repeat until Ctrl+C
```

**Record your own file (no broker needed)**
```powershell
py tools/synth_csi.py --no-mqtt --duration 30 --out samples/my_30s.jsonl
```

Options: `--rate 50`, `--nodes rx1,rx2` (2 nodes → 200 msg/s total), `--scenario empty:5,motion:5`, `--host <broker-ip>`.
On Linux/macOS use `python3` instead of `py`, and `mosquitto` / `mosquitto_sub` directly.

## Verified results (12/12/2026, Linux, Mosquitto 2.0.18, Python 3.13, paho-mqtt 2.2.0)
Logs in `docs/evidence/`:
- `synth_csi.py`: 1,600 msgs in 16.00 s = **100.0 msg/s**
- `replay.py`: 1,000 msgs in 9.99 s = **100.1 msg/s** (`--speed 2` → 200.2 msg/s)
- `rate_check.py`: mean **100.0 msg/s** (min 97, max 103) → **PASS** (±5 %)
- `mosquitto_sub`: 96–104 messages in each full second → `docs/evidence/mosquitto_sub_100msgs.png`

The Windows commands above were written for Windows but only run on Linux so far.
