#!/usr/bin/env python3
"""
rate_check.py - Count how many MQTT messages arrive per second (proof of ~100 msg/s).

Example
  python tools/rate_check.py --seconds 10                 # topic filter wifisense/v1/+/+/+/csi
  python tools/rate_check.py --expect 100 --tol 5         # exit code 1 if mean is not 100 +/- 5 %

How it works (5 lines)
  1. Subscribes to the CSI topic filter on the broker.
  2. Each received message adds 1 to a counter (the callback runs in paho's network thread).
  3. Once per second the main loop reads and resets the counter and prints msg/s.
  4. After --seconds it prints mean / min / max.
  5. With --expect it checks the mean is within +/- --tol percent and returns pass/fail.
"""
import argparse
import sys
import threading
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--topic", default="wifisense/v1/+/+/+/csi")
    ap.add_argument("--seconds", type=int, default=10)
    ap.add_argument("--expect", type=float, default=0, help="expected msg/s (0 = no check)")
    ap.add_argument("--tol", type=float, default=5.0, help="allowed error in percent")
    args = ap.parse_args()

    import paho.mqtt.client as mqtt
    lock = threading.Lock()
    count = {"n": 0}

    def on_message(_c, _u, _m):
        with lock:
            count["n"] += 1

    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="rate-check")
    except AttributeError:
        c = mqtt.Client(client_id="rate-check")
    c.on_message = on_message
    c.connect(args.host, args.port, keepalive=30)
    c.subscribe(args.topic, qos=0)
    c.loop_start()
    time.sleep(1.0)                      # warm-up: ignore the first partial second
    with lock:
        count["n"] = 0

    rates = []
    print(f"[rate] listening on '{args.topic}' for {args.seconds}s", flush=True)
    t_prev = time.monotonic()
    for _ in range(args.seconds):
        time.sleep(1.0)
        now = time.monotonic()
        with lock:
            n = count["n"]
            count["n"] = 0
        r = n / (now - t_prev)
        t_prev = now
        rates.append(r)
        print(f"[rate] {n:5d} msgs -> {r:7.1f} msg/s", flush=True)
    c.loop_stop()
    c.disconnect()

    mean = sum(rates) / len(rates)
    print(f"[rate] mean {mean:.1f} msg/s | min {min(rates):.1f} | max {max(rates):.1f}", flush=True)
    if args.expect:
        ok = abs(mean - args.expect) <= args.expect * args.tol / 100.0
        print(f"[rate] expected {args.expect:g} +/- {args.tol:g}% -> {'PASS' if ok else 'FAIL'}", flush=True)
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
