# Problem – User – KPI · DA1 WiFi Sensing

WASH 2 · Common Track · Session 1 · A0.

## Problem

Factories must know whether a person is present, moving or has fallen in each work zone – especially restricted zones, night shifts and remote corners. Cameras cost money, fail in dust and darkness, and workers do not want to be filmed. Wearable tags get forgotten.

WiFi **CSI** (channel state information) describes how the radio signal changed on its way from transmitter to receiver. A person standing or moving in between changes it. So two cheap WiFi devices per zone can sense presence and motion with **no camera and nothing to wear**.

**One-sentence problem:** *Safety supervisors cannot see what happens in unattended factory zones without installing cameras, and today's WiFi-sensing solutions are built for labs or homes, not for factory zones.*

## Users (3 personas)

| Persona | Role | Goal | Pain today | What they need from us |
|---|---|---|---|---|
| **Lan**, 38 | Safety supervisor | Know within seconds if someone enters a restricted zone or falls | Finds out late; false alarms make the team ignore alerts | Zone status at a glance, alerts she can trust |
| **Minh**, 27 | Line worker | Be safe when working alone | Does not want to be filmed or carry another device | Protection without camera or wearable |
| **Hoa**, 31 | Maintenance / IT engineer | Install and keep the system running | New sensors mean cabling, calibration, vendor lock-in | Cheap nodes, setup in minutes, a dashboard that shows why an alert fired |

## KPIs (5, each with a number and a way to measure it)

Targets are **team proposals for the prototype**, not measured results. Source 4 in `comparison.md` reports LSTM fall accuracy of 0.94 in one office room, so 90 % in a new room is ambitious.

| # | KPI | Target | How we measure it | For whom |
|---|---|---|---|---|
| 1 | Presence detection accuracy (empty vs occupied, per zone) | ≥ 95 % | 200 labelled 10-second windows per zone, half empty, half occupied | Lan |
| 2 | Fall detection recall (falls found / falls performed) | ≥ 90 % | 50 staged falls on a mat + 200 normal activities, same zone | Lan, Minh |
| 3 | False alarms per zone | ≤ 1 per 24 h | Log an empty zone for 24 h, count alerts | Lan |
| 4 | Alert latency (event → dashboard) | ≤ 2 s | Timestamp at the node and at the dashboard, 30 events, report the median | Lan |
| 5 | Calibration time for a new zone | ≤ 10 min | Stopwatch from power-on to first correct status, 3 zones | Hoa |

Secondary: hardware cost per zone ≤ US$30 (2 ESP32 boards + power; UNVERIFIED until we buy parts).

## Out of scope for the prototype
Identifying *who* the person is, counting several people in one zone, and medical-grade fall detection.

## How it works (5 lines)
1. The problem is one sentence: unattended factory zones, no cameras wanted.
2. Three people feel it: the supervisor, the worker, the engineer.
3. Each KPI has a target number and a test anyone can repeat.
4. KPIs 1–3 say "is it right", KPI 4 says "is it fast", KPI 5 says "is it easy to install".
5. The targets are our goals for the prototype; we will replace them with measured numbers.
