# Data-flow diagram · DA1 WiFi Sensing

```mermaid
flowchart TD
  TX["Wi-Fi transmitter<br/>(router or ESP32)"] -- "radio signal<br/>through the zone" --> RX["ESP32 receiver<br/>captures CSI packets"]
  RX -- "raw CSI<br/>(amplitude per subcarrier)" --> PRE["Preprocess<br/>remove outliers, low-pass filter"]
  PRE -- "clean signal" --> FEAT["Features<br/>variance, motion energy"]
  FEAT --> DET{"Detector<br/>threshold baseline,<br/>later CNN-LSTM"}
  DET -- "empty / presence / motion / fall" --> EVT["Event + zone + timestamp"]
  EVT -- "MQTT / Wi-Fi" --> DASH["Dashboard<br/>zone status + alert log"]
  DASH --> SUP["Safety supervisor"]
  SUP -- "confirm or reject alert" --> LAB["Labels + recalibration"]
  LAB -.-> DET
```

Rendered image: `dataflow.png`.

**Reading the diagram (5 lines)**
1. A transmitter sends Wi-Fi packets across the zone; the ESP32 receiver measures the channel (CSI) for each packet.
2. The raw numbers are noisy, so we filter them.
3. From the clean signal we compute simple features: how much it varies and how much motion energy it has.
4. The detector turns features into one of four states.
5. Events go to the dashboard; the supervisor's feedback becomes labels that improve the detector.
