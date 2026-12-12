# DA1 WiFi Sensing — Bill of Materials (BOM) v0.1

**Scope:** 1 pilot zone (1 TX + 2 RX nodes), 1 edge gateway, 1 spare board. Prices checked 12/12/2026.

> **How it works (5 lines)**
> 1. One zone needs 3 ESP32-S3 boards: 1 sends WiFi packets (TX) and 2 measure CSI (RX). We add 1 spare.
> 2. The edge gateway runs Mosquitto + Python. A team laptop works at zero cost; a Raspberry Pi 5 is the permanent option.
> 3. "HaUI lab" column: we **prioritise lab hardware**, but we cannot see the lab inventory yet, so every row says **Unverified** until the lab confirms.
> 4. "To buy" shows what we must buy *if* the lab does not have it. Prices with a link come from a page we opened; "est." prices are estimates to check before ordering.
> 5. Totals are given for the best case (lab has everything) and worst case (buy everything).

| # | Item | Qty | Purpose | Unit price | Price source | HaUI lab available? | To buy (if lab doesn't have) | Line total (worst case) |
|---|---|---|---|---|---|---|---|---|
| 1 | ESP32-S3 dev board, DevKitC-1 pinout (e.g. Waveshare ESP32-S3-DEV-KIT-N16R8) | 4 (1 TX + 2 RX + 1 spare) | CSI TX/RX nodes | US$ 9.99 (1 pc); US$ 9.31 at qty 4+ | [Waveshare product page](https://www.waveshare.com/esp32-s3-dev-kit-n8r8.htm?sku=28409) | **Unverified** — ask lab | 4 | US$ 37.24 |
| 2 | Raspberry Pi 5, 4 GB (SC1111) | 1 | Edge gateway: Mosquitto + processing | US$ 110.00, **out of stock**, ~10-week lead time | [Mouser Vietnam](https://www.mouser.vn/c/embedded-solutions/?q=SC1111) | **Unverified** — ask lab | 1, **or use a team laptop (US$ 0)** | US$ 110.00 |
| 3 | USB-C power supply 5 V / 5 A for Pi 5 | 1 | Gateway power | est. US$ 12 | UNVERIFIED (no page opened) | **Unverified** | 1 | US$ 12.00 |
| 4 | microSD card 32 GB (A1/A2) | 1 | Pi OS + data | est. US$ 8 | UNVERIFIED | **Unverified** | 1 | US$ 8.00 |
| 5 | 2.4 GHz WiFi router / access point (fixed channel, separate SSID) | 1 | Isolated IoT network for nodes + gateway | est. US$ 20 | UNVERIFIED | **Unverified** (labs usually have one) | 1 | US$ 20.00 |
| 6 | USB-C data cable 1 m | 4 | Flashing + power for ESP32 | est. US$ 2 | UNVERIFIED | **Unverified** | 4 | US$ 8.00 |
| 7 | USB power adapter 5 V / 1 A (or USB power bank) | 3 | Power for TX/RX nodes at their mounting spot | est. US$ 3 | UNVERIFIED | **Unverified** | 3 | US$ 9.00 |
| 8 | Small tripod / clamp + cable ties + label tape | 3 sets | Mount nodes at ~1.2 m height, keep cables off walkways | est. US$ 4 | UNVERIFIED | **Unverified** | 3 | US$ 12.00 |
| 9 | Measuring tape 5 m | 1 | Record node positions for every session | est. US$ 2 | UNVERIFIED | **Unverified** | 1 | US$ 2.00 |
| 10 | (Phase 2, optional) Andon light / buzzer 12 V + relay module | 1 | Advisory alert output | est. US$ 10 | UNVERIFIED | **Unverified** | later | US$ 10.00 |

### Totals

| Scenario | Calculation | Total |
|---|---|---|
| **Worst case** (buy everything, incl. Pi 5 and phase 2) | 37.24 + 110 + 12 + 8 + 20 + 8 + 9 + 12 + 2 + 10 | **US$ 228.24** |
| **Recommended for Session 4** (team laptop as gateway, lab router; buy boards, cables, power, mounts) | 37.24 + 8 + 9 + 12 + 2 | **US$ 68.24** |
| **Best case** (lab provides everything) | — | **US$ 0** |
| Hardware cost per extra zone (3 boards + 3 cables + 3 adapters + 3 mounts) | 3 × 9.31 + 3 × 2 + 3 × 3 + 3 × 4 | **US$ 54.93** (KPI target ≤ US$ 60 ✓) |

VND: multiply by the bank's USD/VND rate on the order day (rate not fixed here on purpose).

### Notes
- **Why ESP32-S3:** all ESP32 series chips support CSI (per Espressif's esp-csi repository: <https://github.com/espressif/esp-csi>), and the S3 is dual-core with PSRAM, so it has headroom for 100 Hz CSI + MQTT.
- **Pi 5 lead time risk:** Mouser lists it out of stock. Do **not** block Session 4 on it: use a laptop as the gateway first.
- **Before ordering:** (1) ask the lab what they have and fill the "HaUI lab available?" column with *Yes / No / How many*; (2) re-check every "est." price in a Vietnamese shop and paste the link.
