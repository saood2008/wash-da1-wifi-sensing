#!/usr/bin/env python3
"""
run_presence.py - Run the DSP pipeline + presence detector on a CSI capture and display the zone state.

Examples
  python tools/run_presence.py samples/sample_2min.csv --calib-seconds 30
  python tools/run_presence.py my_capture.csv --calib-file empty_room.csv
  python tools/run_presence.py samples/sample_2min.csv --calib-seconds 30 --mqtt localhost   # also publish state

How it works (5 lines)
  1. Parses the file with csi/parser.py and prints packet rate / loss / malformed lines.
  2. Runs amplitude -> 100 Hz resample -> Hampel -> 10 Hz low-pass (csi/dsp.py).
  3. Calibrates the threshold on an empty-room recording (first N seconds or a separate file).
  4. Every 1 s computes the motion energy of the last 2 s and updates the PresenceDetector.
  5. Prints "t=..s  energy  EMPTY/PRESENT" lines (and publishes JSON to wifisense/v1/<site>/<zone>/state).
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from csi.parser import load, link_stats            # noqa: E402
from csi.dsp import preprocess, window_features      # noqa: E402
from csi.presence import Calibration, PresenceDetector  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--calib-seconds", type=float, default=0, help="use the first N s of FILE as empty-room calibration")
    ap.add_argument("--calib-file", help="separate empty-room capture for calibration")
    ap.add_argument("--mqtt", help="broker host to publish the state to (optional)")
    ap.add_argument("--site", default="haui-lab")
    ap.add_argument("--zone", default="z1")
    args = ap.parse_args()

    seq, t, rssi, csi, st = load(args.file)
    print("[link]", json.dumps(link_stats(seq, t, st)))
    p = preprocess(t, csi)
    feats = window_features(p["filtered"])            # one row per 1 s hop: (motion_energy, mean_std)

    if args.calib_file:
        s2, t2, _, c2, st2 = load(args.calib_file)
        cal_e = window_features(preprocess(t2, c2)["filtered"])[:, 0]
        start = 0
    elif args.calib_seconds:
        n = int(args.calib_seconds) - 1               # windows fully inside the calibration part
        cal_e = feats[:n, 0]
        start = n + 1                                 # first test window starts after calibration ends
    else:
        ap.error("give --calib-seconds or --calib-file (the detector needs an empty-room reference)")
    cal = Calibration.from_empty(cal_e)
    print(f"[calib] {cal.n_windows} empty windows, p99={cal.p99_empty:.3f}, ON>{cal.thr_on:.3f}, OFF<{cal.thr_off:.3f}")

    client = None
    if args.mqtt:
        import paho.mqtt.client as mqtt
        try:
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="presence")
        except AttributeError:
            client = mqtt.Client(client_id="presence")
        client.connect(args.mqtt, 1883)
        client.loop_start()

    det = PresenceDetector(cal)
    for i in range(start, len(feats)):
        state = det.update(feats[i, 0])
        t_end = i + 2.0
        print(f"t={t_end:6.1f}s  energy={feats[i, 0]:7.3f}  {'PRESENT' if state else 'EMPTY'}")
        if client:
            client.publish(f"wifisense/v1/{args.site}/{args.zone}/state",
                           json.dumps({"zone": args.zone, "t_s": t_end, "state": "presence" if state else "empty",
                                       "energy": round(float(feats[i, 0]), 4), "model": "v0.1-threshold"}),
                           qos=1, retain=True)
    if client:
        time.sleep(0.5)
        client.loop_stop()


if __name__ == "__main__":
    main()
