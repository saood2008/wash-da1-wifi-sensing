#!/usr/bin/env python3
"""
serial_logger.py - Save CSI lines from an ESP32 (esp-csi "csi_recv" example firmware) to a CSV file.
NOT TESTED WITH A BOARD YET (no boards available for v0.1) - only the parsing path is tested.

Usage:  pip install pyserial
        python tools/serial_logger.py COM5 my_empty_room.csv --seconds 60      (Windows)
        python tools/serial_logger.py /dev/ttyUSB0 capture.csv --seconds 120    (Linux)
Then:   python tools/run_presence.py capture.csv --calib-file my_empty_room.csv

How it works (5 lines)
  1. Opens the serial port (default 921600 baud, as in the esp-csi examples - change with --baud if needed).
  2. Writes the WiCount/esp-csi header once, then every line that starts with CSI_DATA.
  3. Other boot/log lines are skipped and counted.
  4. Every 5 s prints packets/s, so you see at once if the link is stable.
  5. Stops after --seconds or Ctrl+C; the file can be checked with run_presence.py ([link] line).
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from csi.parser import ESP_COLUMNS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port"); ap.add_argument("out")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--seconds", type=float, default=60)
    a = ap.parse_args()
    import serial
    n, other, t0, last = 0, 0, time.time(), time.time()
    with serial.Serial(a.port, a.baud, timeout=1) as s, open(a.out, "w", newline="") as f:
        f.write(",".join(ESP_COLUMNS) + "\n")
        try:
            while time.time() - t0 < a.seconds:
                line = s.readline().decode("utf-8", "replace").strip()
                if line.startswith("CSI_DATA"):
                    f.write(line + "\n"); n += 1
                elif line:
                    other += 1
                if time.time() - last >= 5:
                    print(f"{time.time() - t0:5.0f} s  packets {n}  ({n / (time.time() - t0):.1f}/s)  other lines {other}")
                    last = time.time()
        except KeyboardInterrupt:
            pass
    print(f"saved {n} CSI lines to {a.out}")


if __name__ == "__main__":
    main()
