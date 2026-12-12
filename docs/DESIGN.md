# DA1 WiFi Sensing — Design document v0.1 (Session 3 · A1)

**Team 2 · WASH 2 (AIVOS × HaUI) · 12/12/2026**
Files in this assignment: `docs/architecture.png`, `docs/BOM.md`, `docs/data-safety.md`, `tools/synth_csi.py`, `tools/replay.py`, `tools/rate_check.py`, `tools/README.md`, `docs/evidence/mosquitto_sub_100msgs.png`. Team roles: `docs/TEAM.md` (from Session 2 · A1).

> **How it works (5 lines)**
> 1. ESP32 boards in a factory zone measure how WiFi signals bounce around the room (CSI). A person standing or moving changes that pattern.
> 2. Each receiver sends 100 CSI frames per second as small JSON messages to an MQTT broker (Mosquitto) on an edge gateway.
> 3. A Python service cuts the stream into 2-second windows (200 frames) every 1 second and computes simple features (how much the signal varies).
> 4. A classifier labels each window **empty / presence / motion** and publishes the zone state once per second, plus an alert if someone enters while the machine runs.
> 5. Until the hardware is ready, `synth_csi.py` and `replay.py` produce the same messages at the same rate, so the rest of the pipeline can be built and tested now.

---

## 1. The factory problem

| | |
|---|---|
| **Problem** | Workers walk into hazardous machine zones (robot cells, CNC areas, AGV lanes). Supervisors want to know *whether someone is inside a zone right now* and get an early warning. Cameras raise privacy concerns under Vietnam's Personal Data Protection Law (Law No. 91/2025/QH15) and struggle with dust, glare and darkness. PIR sensors miss people who stand still. |
| **Our idea** | Camera-free zone monitoring with WiFi Channel State Information (CSI) from low-cost ESP32 boards: detect *empty / presence / motion* per zone, publish over MQTT, show it on a dashboard, and trigger an advisory andon light. |
| **Users** | Shift supervisor (live zone map), EHS / safety officer (event log, audits), maintenance engineer (installs nodes, checks health). |
| **Not in scope** | This is **not a certified safety function**. It never replaces light curtains, e-stops or interlocks. It is an advisory and monitoring layer only. |

**Target KPIs (to be measured from Session 6 onwards)**

| KPI | Target | How we will measure |
|---|---|---|
| Presence detection accuracy (2 s windows) | ≥ 90 % | Labelled test sessions in the lab, confusion matrix |
| End-to-end alert latency (p95) | ≤ 2.0 s | ts_us in message vs. alert publish time |
| False alarms on an empty zone | ≤ 1 per hour | 1 h empty-room recording, replayed |
| MQTT message loss | ≤ 1 % | `seq` gaps counted by the ingest stage |
| Hardware cost per zone (3 ESP32 + cables/power) | ≤ US$ 60 | `docs/BOM.md` |

## 2. End-to-end architecture

![architecture](architecture.png)

Source of the diagram: `docs/architecture.dot` (render with `dot -Tpng -Gdpi=130 docs/architecture.dot -o docs/architecture.png`).

| Block | What it does | Key numbers |
|---|---|---|
| TX node (ESP32-S3) | Sends small WiFi packets on a fixed channel so the receivers always have something to measure | **100 packets/s**, channel 6, 20 MHz (HT20) |
| RX nodes rx1, rx2 (ESP32-S3) | Read CSI for every packet received from our TX (MAC filter = only our TX), add RSSI + timestamp, publish JSON | **100 msg/s each**, 64 subcarriers I/Q int8 |
| MQTT broker (Mosquitto) | Moves messages between all parts; decouples hardware from software | QoS 0 for raw CSI, QoS 1 for state/alerts |
| a. Ingest + buffer | One ring buffer per node; checks `seq` gaps and actual rate | Alarm if rate < 90 msg/s for 5 s |
| b. Windowing | **Window = 2 s = 200 frames, hop = 1 s** (50 % overlap) → one decision per second | 200 × 64 matrix per node |
| c. Pre-processing | Amplitude = √(I² + Q²); drop the 12 null (guard + DC) subcarriers → 52 used; Hampel outlier filter; z-score per subcarrier | |
| d. Features | Variance per subcarrier, total motion energy, band power 0.1–0.5 Hz (breathing-like) and 1–5 Hz (body movement), mean RSSI | ~110 numbers per window |
| e. Classifier | v0: threshold on motion energy (baseline). v1: RandomForest or small 1D-CNN | Output: empty / presence / motion + confidence |
| Outputs | Zone state topic (1 Hz, retained), alert topic (on change), dashboard, andon light, storage | |

**Why these numbers?**
- **100 Hz:** the Nyquist frequency is 50 Hz, far above the 0.1–5 Hz bands we analyse, and it leaves margin when packets are lost. ESP32 CSI rates in practice depend on firmware and WiFi traffic, so the real achievable rate is **UNVERIFIED** until Session 4. The fallback is 50 Hz, which only needs a config change (`--rate 50`, window = 100 frames).
- **2 s window / 1 s hop:** long enough to contain at least one full slow breathing-like cycle component at 0.5 Hz, short enough to keep alert latency ≤ 2 s.
- **Latency budget (target p95 ≤ 2 s):** MQTT on LAN < 0.05 s + waiting for the next hop ≤ 1 s + processing < 0.1 s + publish < 0.05 s ≈ **≤ 1.2 s** after the motion is inside the window.

**Data volume (measured on our synthetic messages: 595,626 bytes / 1,000 messages ≈ 596 B each)**
- Per RX node: 596 B × 100 msg/s ≈ **60 kB/s ≈ 0.48 Mbit/s**, so 2 nodes ≈ 0.96 Mbit/s, easy for 2.4 GHz WiFi.
- Raw storage if everything were recorded: 60 kB/s × 3,600 s ≈ **215 MB per node per hour**. That is why raw CSI is stored **only** for consented recording sessions (see `data-safety.md`).

## 3. MQTT topics and payloads

Topic pattern: `wifisense/v1/<site>/<zone>/<node>/<kind>`, with lab values `site = haui-lab`, `zone = z1`, `node = rx1 | rx2 | tx1`.

| Topic | Publisher → Subscriber | Rate | QoS / retain | Payload (JSON) |
|---|---|---|---|---|
| `wifisense/v1/haui-lab/z1/rx1/csi` | RX node (or synth / replay) → processing, recorder | **100 msg/s** per node | 0 / no | `{"v":1,"site","zone","node","seq","ts_us","rate_hz":100,"ch":6,"bw":20,"rssi":-52,"n_sc":64,"fmt":"iq_int8_interleaved","csi":[I0,Q0,…,I63,Q63]}` (+ `"label","synthetic":true` in test data only) |
| `wifisense/v1/haui-lab/z1/rx1/status` | node → dashboard | every 10 s + Last Will | 1 / yes | `{"node":"rx1","online":true,"fw":"0.1.0","rate_hz":99.6,"rssi":-50,"uptime_s":1234}`. LWT: `{"node":"rx1","online":false}` |
| `wifisense/v1/haui-lab/z1/state` | processing → dashboard, storage | 1 Hz | 1 / yes | `{"zone":"z1","ts_us":…,"state":"motion","conf":0.93,"window_s":2,"nodes":["rx1","rx2"],"model":"v0-threshold"}` |
| `wifisense/v1/haui-lab/z1/alert` | processing → andon, dashboard | on change | 1 / no | `{"zone":"z1","ts_us":…,"type":"entry_while_running","state":"presence","conf":0.88}` |
| `wifisense/v1/haui-lab/cmd/rx1` | dashboard / engineer → node | on demand | 1 / no | `{"cmd":"set_rate","rate_hz":50}` or `{"cmd":"reboot"}` |

Security: Mosquitto with `allow_anonymous false`, one username per device, and an ACL so nodes may only publish under their own topic. Use TLS (port 8883) if the broker is ever reachable outside the lab network.

**CSI format note:** our message stores interleaved `[I, Q]` pairs as signed int8. When we write the ESP32 firmware (Session 4), the firmware must convert the ESP-IDF CSI buffer into this order. The exact ESP-IDF buffer layout is **UNVERIFIED**; check the ESP-IDF "Wi-Fi Channel State Information" guide when flashing.

## 4. BOM, data and safety plan

- Bill of materials with prices, sources and **lab available / to buy** columns: [`BOM.md`](BOM.md)
- Data collection, consent, anonymization and storage (Law No. 91/2025/QH15) + physical safety plan: [`data-safety.md`](data-safety.md)

## 5. Synthetic data generator and replay (works today, no hardware)

| Tool | What it does | Verified result (test run 12/12/2026, Linux, Mosquitto 2.0.18) |
|---|---|---|
| `tools/synth_csi.py` | Generates realistic-looking CSI frames (empty → presence → motion, repeating) and publishes them at 100 Hz | 1,600 msgs in 16.00 s = **100.0 msg/s** |
| `tools/replay.py` | Plays a recorded `.jsonl` back at its original timing (or `--speed`, `--rate`, `--loop`) | 1,000 msgs in 9.99 s = **100.1 msg/s**; `--speed 2` → 200.2 msg/s |
| `tools/rate_check.py` | Counts received messages per second, PASS/FAIL vs. expected rate | mean **100.0 msg/s** (min 97, max 103) → **PASS** (±5 %) |
| `mosquitto_sub` | Independent check with the standard Mosquitto client | 97–104 msg per full second (screenshot) |

Logs and the screenshot: `docs/evidence/`. Step-by-step instructions (Windows): [`../tools/README.md`](../tools/README.md).

## 6. Roles

Same four roles as `docs/TEAM.md` (names and GitHub users are kept there, so there is one source of truth). This table says who owns which part of **this** assignment and of the system.

| Role (`docs/TEAM.md`) | Owns in Session 3 · A1 | Owns in the system from Session 4 |
|---|---|---|
| **M1 · Team lead / Git maintainer** | Architecture diagram + MQTT topic table (§2–3), BOM and lab-inventory check (`BOM.md`), reviews every PR | MQTT broker config + ACL, edge gateway, integration |
| **M2 · Research lead** | Data & safety plan (`data-safety.md`), consent form, legal check of Law 91/2025; **data-protection lead** (holds the pseudonym key) | Recording sessions, consent, lab safety checklist |
| **M3 · Signal / ML** | `tools/synth_csi.py`, `tools/replay.py`, `tools/rate_check.py`, windowing/feature design (§2) | ESP32 CSI firmware, pre-processing, features, classifier, benchmarks |
| **M4 · Demo / Docs** | Renders the diagram, takes the `mosquitto_sub` screenshot on a team PC, writes `tools/README.md` | Dashboard, andon output, README, demo video |

Rule: the data-protection lead (M2) is not the only person with raw-data access, and nobody else holds the pseudonym key.

## 7. Risks and next steps

| Risk | Mitigation |
|---|---|
| ESP32 cannot sustain 100 Hz with MQTT over WiFi | Batch 10 frames per message (10 msg/s), or fall back to 50 Hz; measure in Session 4 |
| Results do not transfer from lab to factory (multipath differs) | Per-site calibration recording (5 min empty zone), re-train threshold |
| Interference with other WiFi | Fixed channel, separate SSID; measure packet loss |
| People treat the alert as a safety guarantee | "Advisory only" label on dashboard and andon, stated in all docs |

Next (Session 4, Prototype v0.1): flash TX/RX firmware, record first real 10-minute dataset (with consent), run the v0 threshold classifier on replayed data.
