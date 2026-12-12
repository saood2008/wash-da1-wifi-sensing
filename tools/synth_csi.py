#!/usr/bin/env python3
"""
synth_csi.py - Synthetic WiFi CSI generator for DA1 WiFi Sensing (smart-factory zone monitoring).

It pretends to be one or more ESP32 "RX" nodes. Every tick it builds one CSI frame per node
(64 subcarriers, I/Q as int8) and publishes it to MQTT as JSON. It can also save the frames
to a .jsonl file so tools/replay.py can play them back later.

Default: 1 node x 100 Hz  ->  ~100 MQTT messages per second.

Examples
  python tools/synth_csi.py                                  # 100 msg/s to localhost:1883, runs until Ctrl+C
  python tools/synth_csi.py --duration 30 --out samples/rec.jsonl
  python tools/synth_csi.py --nodes rx1,rx2 --rate 100       # 2 nodes -> ~200 msg/s total
  python tools/synth_csi.py --no-mqtt --duration 10 --out samples/sample_10s.jsonl   # file only

How it works (5 lines)
  1. A fixed "room" multipath profile gives each of the 64 subcarriers a base amplitude.
  2. The scenario (empty -> presence -> motion, repeating) changes that profile over time:
     presence = small slow breathing-like change, motion = large fast fluctuations.
  3. Amplitude + phase are turned into I/Q integers (-127..127), like a real ESP32 CSI buffer.
  4. A deadline-based timer (start + i/rate) keeps the send rate exact, without drifting.
  5. Each frame is JSON on topic wifisense/v1/<site>/<zone>/<node>/csi (QoS 0).
"""
import argparse
import json
import math
import random
import signal
import sys
import time

N_SC = 64                      # subcarriers per frame (HT20, legacy LTF)
TOPIC_FMT = "wifisense/v1/{site}/{zone}/{node}/csi"
SCENARIO_DEFAULT = "empty:10,presence:10,motion:10"


def parse_scenario(text):
    """'empty:10,presence:10,motion:10' -> [('empty',10.0), ...]"""
    out = []
    for part in text.split(","):
        name, secs = part.split(":")
        name = name.strip()
        if name not in ("empty", "presence", "motion"):
            raise ValueError(f"unknown scenario state: {name}")
        out.append((name, float(secs)))
    return out


def label_at(t, scenario):
    """Which scenario state is active t seconds after start (the list repeats)."""
    total = sum(s for _, s in scenario)
    t = t % total
    for name, secs in scenario:
        if t < secs:
            return name
        t -= secs
    return scenario[-1][0]


class NodeModel:
    """CSI model for one RX node. Each node gets its own random multipath profile."""

    def __init__(self, seed):
        rnd = random.Random(seed)
        # Static multipath: sum of 3 paths -> frequency-selective amplitude over subcarriers.
        self.paths = [(rnd.uniform(0.3, 1.0), rnd.uniform(0, 2 * math.pi), rnd.uniform(0.05, 0.4))
                      for _ in range(3)]
        self.phase_offset = [rnd.uniform(-math.pi, math.pi) for _ in range(N_SC)]
        self.rssi_base = rnd.randint(-60, -45)
        self.rnd = rnd
        self.body_phase = [rnd.uniform(0, 2 * math.pi) for _ in range(N_SC)]

    def base_amp(self, k):
        re = sum(a * math.cos(p + d * k) for a, p, d in self.paths)
        im = sum(a * math.sin(p + d * k) for a, p, d in self.paths)
        return 20.0 + 25.0 * math.hypot(re, im)       # roughly 20..70 (int8-friendly)

    def frame(self, t, label):
        rnd = self.rnd
        iq = []
        amp_noise = 0.8
        for k in range(N_SC):
            if k in (0, 1, 2, 3, 4, 5, 32, 59, 60, 61, 62, 63):   # guard + DC subcarriers are null
                iq.extend((0, 0))
                continue
            a = self.base_amp(k)
            if label == "presence":
                # person standing still: small slow (0.25 Hz breathing-like) change
                a *= 1.0 + 0.04 * math.sin(2 * math.pi * 0.25 * t + self.body_phase[k])
                amp_noise = 1.0
            elif label == "motion":
                # person walking: larger, faster, subcarrier-dependent fluctuation (1-3 Hz)
                f = 1.0 + 2.0 * ((k % 7) / 6.0)
                a *= 1.0 + 0.25 * math.sin(2 * math.pi * f * t + self.body_phase[k])
                amp_noise = 3.0
            a = max(0.0, a + rnd.gauss(0, amp_noise))
            ph = self.phase_offset[k] + 0.05 * k + rnd.gauss(0, 0.05)
            i_val = max(-127, min(127, int(round(a * math.cos(ph)))))
            q_val = max(-127, min(127, int(round(a * math.sin(ph)))))
            iq.extend((i_val, q_val))
        rssi_drop = {"empty": 0, "presence": -2, "motion": -4}[label]
        rssi = self.rssi_base + rssi_drop + int(round(rnd.gauss(0, 1)))
        return rssi, iq


def make_client(host, port, client_id):
    import paho.mqtt.client as mqtt
    try:                                   # paho-mqtt 2.x
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    except AttributeError:                 # paho-mqtt 1.x
        c = mqtt.Client(client_id=client_id)
    c.max_queued_messages_set(10000)
    c.connect(host, port, keepalive=30)
    c.loop_start()
    return c


def main():
    ap = argparse.ArgumentParser(description="Synthetic WiFi CSI -> MQTT / JSONL")
    ap.add_argument("--host", default="localhost", help="MQTT broker host (default localhost)")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--site", default="haui-lab")
    ap.add_argument("--zone", default="z1")
    ap.add_argument("--nodes", default="rx1", help="comma list of RX node ids (default rx1)")
    ap.add_argument("--rate", type=float, default=100.0, help="frames per second PER NODE (default 100)")
    ap.add_argument("--duration", type=float, default=0, help="seconds to run, 0 = until Ctrl+C")
    ap.add_argument("--scenario", default=SCENARIO_DEFAULT, help=f"repeating states (default {SCENARIO_DEFAULT})")
    ap.add_argument("--channel", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", help="also write every frame to this .jsonl file")
    ap.add_argument("--no-mqtt", action="store_true", help="do not publish, only write --out")
    ap.add_argument("--quiet", action="store_true", help="no per-second stats")
    args = ap.parse_args()

    if args.no_mqtt and not args.out:
        ap.error("--no-mqtt needs --out")
    scenario = parse_scenario(args.scenario)
    nodes = [n.strip() for n in args.nodes.split(",") if n.strip()]
    models = {n: NodeModel(args.seed + i) for i, n in enumerate(nodes)}
    seq = {n: 0 for n in nodes}

    client = None
    if not args.no_mqtt:
        client = make_client(args.host, args.port, f"synth-csi-{args.zone}")
    out = open(args.out, "w", encoding="utf-8") if args.out else None

    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *_: stop.__setitem__("flag", True))

    period = 1.0 / args.rate
    t0 = time.monotonic()
    wall0 = time.time()
    tick = 0
    sent_window = 0
    win_start = t0
    total = 0
    print(f"[synth] {len(nodes)} node(s) x {args.rate:g} Hz -> {len(nodes) * args.rate:g} msg/s "
          f"| topic {TOPIC_FMT.format(site=args.site, zone=args.zone, node='<node>')} "
          f"| scenario {args.scenario}", flush=True)

    while not stop["flag"]:
        target = t0 + tick * period            # deadline-based: no drift
        now = time.monotonic()
        if target > now:
            time.sleep(target - now)
        elif now - target > 1.0:               # fell >1 s behind (e.g. laptop slept): resync
            t0 = now - tick * period
        t = tick * period
        if args.duration and t >= args.duration:
            break
        label = label_at(t, scenario)
        ts_us = int((wall0 + t) * 1e6)
        for n in nodes:
            rssi, iq = models[n].frame(t, label)
            msg = {
                "v": 1, "site": args.site, "zone": args.zone, "node": n,
                "seq": seq[n], "ts_us": ts_us, "rate_hz": args.rate,
                "ch": args.channel, "bw": 20, "rssi": rssi,
                "n_sc": N_SC, "fmt": "iq_int8_interleaved",
                "label": label, "synthetic": True,
                "csi": iq,
            }
            payload = json.dumps(msg, separators=(",", ":"))
            if client:
                client.publish(TOPIC_FMT.format(site=args.site, zone=args.zone, node=n), payload, qos=0)
            if out:
                out.write(payload + "\n")
            seq[n] += 1
            sent_window += 1
            total += 1
        tick += 1

        now = time.monotonic()
        if now - win_start >= 1.0:
            if not args.quiet:
                print(f"[synth] t={t:6.1f}s state={label:8s} sent {sent_window:4d} msgs in "
                      f"{now - win_start:.2f}s -> {sent_window / (now - win_start):6.1f} msg/s | total {total}",
                      flush=True)
            sent_window = 0
            win_start = now

    elapsed = time.monotonic() - t0
    print(f"[synth] done: {total} msgs in {elapsed:.2f}s = {total / max(elapsed, 1e-9):.1f} msg/s", flush=True)
    if out:
        out.close()
    if client:
        time.sleep(0.5)
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    sys.exit(main())
