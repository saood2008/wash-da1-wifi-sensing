# Comparison table – DA1 WiFi Sensing (smart-factory zone monitoring with WiFi CSI)

WASH 2 · Common Track · Session 1 · A0. Seven existing solutions: 4 papers/surveys, 1 benchmark library, 1 open-source hardware kit, 1 commercial product.

Every link was opened and the "Checked fact" was read on the page on **12/12/2026**. Team: open each link once yourselves and tick the last column before submitting.

| # | Type | Name (year) | What it does | Strength for us | Limitation / gap for us | Checked fact (read on the page) | Link | Team opened |
|---|---|---|---|---|---|---|---|---|
| 1 | Benchmark + library | SenseFi – Yang et al. (2022) | Benchmarks MLP, CNN, ResNet, RNN/GRU/LSTM, CNN+GRU and a ViT transformer on four CSI datasets (UT-HAR, Widar, NTU-Fi HAR, NTU-Fi Human-ID) | Open code we can reuse to train a first model | Lab datasets. The paper itself says CSI data is "highly dependent on the training environment" and that ResNet-18 "fails to generalize on Widar" | ResNet-18 reaches 98.11 % on UT-HAR; code at github.com/xyanchen/WiFi-CSI-Sensing-Benchmark | https://ar5iv.labs.arxiv.org/html/2207.07859 | ☐ |
| 2 | Survey | Wi-Fi Sensing Generalizability – Wang et al. (2025) | Reviews 200+ papers, organised by the pipeline: device setup → signal preprocessing → feature learning → model deployment | Gives us the pipeline stages and names the main risk | Survey only, no system to deploy | "performance of Wi-Fi sensing often degrades when applied to new users, devices, or environments" | https://arxiv.org/html/2503.08008v2 | ☐ |
| 3 | Survey | Human Activity Sensing with Wireless Signals – Liu, Teng, Hong (2020) | Reviews wireless activity sensing (RFID, FMCW, Wi-Fi, acoustic…) and lists 7 open challenges | Ready-made risk list: robustness, privacy, multi-user, range, datasets | General, not factory-specific | Seven challenges listed; Wi-Fi sensing range given as 2–8 m | https://pmc.ncbi.nlm.nih.gov/articles/PMC7071003 | ☐ |
| 4 | Survey + experiment | HAR Using WiFi CSI – Yousefi et al. (2017) | Surveys CSI activity recognition and compares random forest, HMM and LSTM on 6 activities, including **fall** | Evidence that a deep model detects falls better | Old (2017), Intel 5300 card, one office room, 6 people | Fall accuracy: random forest 0.60, HMM 0.72, LSTM 0.94 | https://ar5iv.labs.arxiv.org/html/1708.07129 | ☐ |
| 5 | Tutorial-survey | Self-Supervised Learning for Wi-Fi Sensing – Radwan et al. (2025) | Explains CSI basics, tools, datasets and self-supervised methods (SimCLR, VICReg, Barlow Twins, SimSiam) | Shows how to learn from unlabelled CSI, so we label less | Research level; cross-task adaptation still hard | Labelling CSI is described as "exceptionally tedious" | https://arxiv.org/html/2506.12052v1 | ☐ |
| 6 | Open-source + hardware | Espressif ESP-CSI / esp-radar (v0.3.3) | Presence and movement detection on ESP32-family chips, with example apps | Cheap hardware, runs on the chip, Apache-2.0 code | Only presence/movement, no zones or falls; needs on-site training for good thresholds | Supports ESP32, S2, S3, C3, C5, C6, C61; licence Apache-2.0 | https://components.espressif.com/components/espressif/esp-radar/versions/0.3.3/readme and https://github.com/espressif/esp-csi | ☐ |
| 7 | Commercial product | Cognitive Systems – WiFi Motion (2021 article) | Software on home gateways/APs that turns Wi-Fi into a motion sensor, no extra hardware | Proves market demand | Built for homes (security, elder care), closed source, not factory zones | "37 service providers" had deployed it (article dated 19 Feb 2021) | https://wifinowglobal.com/news-and-blog/breakthrough-in-wi-fi-sensing-37-service-providers-deploy-cognitives-wi-fi-motion/ | ☐ |

## What the table tells us

- **Accuracy in the lab is solved; moving to a new place is not.** Sources 1, 2 and 5 all say models drop when the room, people or devices change.
- **Cheap hardware exists** (source 6), but it only says "someone is there / moving".
- **Products exist for homes** (source 7), not for factory zones.

**Gap we target:** zone-level monitoring for factories – low-cost ESP32 nodes, calibration in minutes on site, and alerts for presence, motion and falls per zone, with no camera.

## How it works (5 lines)
1. We searched for papers, open-source kits and products about WiFi CSI sensing.
2. For each one we wrote what it does, its strength and what is missing for a factory.
3. We opened every link and copied one fact we could see on the page.
4. The missing piece in all of them is the same: factory zones and fast on-site setup.
5. That missing piece is our project idea.
