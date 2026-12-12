#!/usr/bin/env python3
"""
replay.py - Replay a recorded CSI .jsonl file to MQTT at the original rate (DA1 WiFi Sensing).

Use it to test the processing pipeline with the SAME data every time (synthetic or real recordings).

Examples
  python tools/replay.py samples/sample_10s.jsonl                 # original timing (~100 msg/s)
  python tools/replay.py samples/sample_10s.jsonl --loop          # repeat forever (Ctrl+C to stop)
  python tools/replay.py samples/sample_10s.jsonl --speed 2       # 2x faster (~200 msg/s)
  python tools/replay.py samples/sample_10s.jsonl --rate 100      # ignore timestamps, fixed 100 msg/s

How it works (5 lines)
  1. Reads every line of the .jsonl file (one JSON CSI frame per line) into memory.
  2. Uses each frame's ts_us to know WHEN it should be sent relative to the first frame.
  3. Waits with a deadline-based timer (start + offset/speed), so the rate does not drift.
  4. Re-stamps ts_us with the current time (use --keep-ts to keep the original).
  5. Publishes to the topic built from the frame's site/zone/node, QoS 0, and prints msg/s every second.
"""
import argparse
import json
import signal
import sys
import time

TOPIC_FMT = "wifisense/v1/{site}/{zone}/{node}/csi"


def load(path):
    frames = []
    with open(path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                frames.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"[replay] skip line {ln}: {e}", file=sys.stderr)
    if not frames:
        raise SystemExit("[replay] file has no frames")
    return frames


def make_client(host, port):
    import paho.mqtt.client as mqtt
    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="csi-replay")
    except AttributeError:
        c = mqtt.Client(client_id="csi-replay")
    c.max_queued_messages_set(10000)
    c.connect(host, port, keepalive=30)
    c.loop_start()
    return c


def main():
    ap = argparse.ArgumentParser(description="Replay CSI .jsonl to MQTT")
    ap.add_argument("file")
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--speed", type=float, default=1.0, help="time scale, 2 = twice as fast")
    ap.add_argument("--rate", type=float, default=0, help="fixed msg/s instead of file timestamps")
    ap.add_argument("--loop", action="store_true", help="repeat the file until Ctrl+C")
    ap.add_argument("--keep-ts", action="store_true", help="keep original ts_us")
    ap.add_argument("--topic", help="override topic for every message")
    args = ap.parse_args()

    frames = load(args.file)
    t_first = frames[0]["ts_us"]
    if args.rate > 0:
        offsets = [i / args.rate for i in range(len(frames))]
        span = len(frames) / args.rate
    else:
        offsets = [(fr["ts_us"] - t_first) / 1e6 / args.speed for fr in frames]
        # keep one frame period gap between loops
        gap = (offsets[-1] / max(len(frames) - 1, 1)) if len(frames) > 1 else 0.01
        span = offsets[-1] + gap
    est = len(frames) / span if span > 0 else 0
    print(f"[replay] {len(frames)} frames, {span:.2f}s per pass -> ~{est:.1f} msg/s"
          f"{' (looping)' if args.loop else ''}", flush=True)

    client = make_client(args.host, args.port)
    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *_: stop.__setitem__("flag", True))

    t0 = time.monotonic()
    total = 0
    win_n, win_start = 0, t0
    passes = 0
    while not stop["flag"]:
        base = t0 + passes * span
        for fr, off in zip(frames, offsets):
            if stop["flag"]:
                break
            target = base + off
            now = time.monotonic()
            if target > now:
                time.sleep(target - now)
            msg = dict(fr)
            if not args.keep_ts:
                msg["ts_us"] = int(time.time() * 1e6)
            msg["replay"] = True
            topic = args.topic or TOPIC_FMT.format(site=msg.get("site", "site"),
                                                   zone=msg.get("zone", "z"),
                                                   node=msg.get("node", "node"))
            client.publish(topic, json.dumps(msg, separators=(",", ":")), qos=0)
            total += 1
            win_n += 1
            now = time.monotonic()
            if now - win_start >= 1.0:
                print(f"[replay] {win_n:4d} msgs in {now - win_start:.2f}s -> "
                      f"{win_n / (now - win_start):6.1f} msg/s | total {total}", flush=True)
                win_n, win_start = 0, now
        passes += 1
        if not args.loop:
            break

    elapsed = time.monotonic() - t0
    print(f"[replay] done: {total} msgs in {elapsed:.2f}s = {total / max(elapsed, 1e-9):.1f} msg/s", flush=True)
    time.sleep(0.5)
    client.loop_stop()
    client.disconnect()


if __name__ == "__main__":
    sys.exit(main())
