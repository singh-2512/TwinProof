# TwinProof: Wi-Fi evil-twin detection on the Arduino UNO Q

**Spots a cloned Wi-Fi access point from its radio behaviour, then makes it prove its identity with a
canary login, and explains every alert. Everything runs on one Arduino UNO Q.**

Team project for the IIITB COMET Foundation x Qualcomm Hackathon 2026, Problem Statement 02 (Wi-Fi
Security), built at the Penetration Testing Centre lab, BITS Pilani WILP.

## How it works

1. **Learn** the real network: approved access points, their security settings, beacon layout,
   clock skew and the signal strength each receiver normally sees.
2. **Watch the air** with three receivers (two ESP32-S3 sensors and a monitor-mode adapter) feeding
   one Python service on the UNO Q.
3. **Collect evidence** in four independent classes: identity, configuration, physical and active.
4. **Prove it** with a canary client: the UNO Q's own Wi-Fi starts an enterprise login to the suspect
   and compares the SHA-256 of the RADIUS server certificate with the pinned one. It stops before
   sending any credentials to a mismatching access point.
5. **Explain** each verdict on the dashboard, the phone app and the board's LED matrix.

```mermaid
flowchart LR
  subgraph RF[Isolated lab Wi-Fi]
    T[Trusted APs] ~~~ I[Impostor AP]
  end
  RF --> E[ESP32-S3 sensors A/B]
  RF --> W[Monitor-mode adapter]
  E -->|USB| P
  W -->|USB| P
  subgraph Q[Arduino UNO Q]
    P[capture → parser → fingerprints → detector → incidents] --> B[(SQLite event store)]
    C[canary client] --> P
    P --> M[STM32U585: LED matrix, buzzer, ACK button]
  end
  C -. certificate check .-> I
  P -->|SSE| D[Web dashboard]
  P -->|SSE / push| A[Android alarm app]
```

## Detection

| Evidence class | Examples of rules |
|---|---|
| Identity | protected SSID from an unknown BSSID, locally administered MAC, unfamiliar vendor prefix |
| Configuration | security downgrade (WPA2-Enterprise to open), RSN mismatch, changed beacon element layout, unexpected channel |
| Physical | two beacon clocks (TSF) behind one MAC address, two sequence counters, clock skew mismatch, RF location outside the AP's learned signal profile, deauthentication flood |
| Active | canary certificate hash differs from the pin, or CA validation fails |

An evil twin is **confirmed** only by an active failure together with passive evidence, or by two
beacon clocks persisting for 15 seconds. A canary failure alone never confirms, and alerts state how
many independent evidence classes agree instead of a made-up confidence percentage.

The RF location check is an unsupervised model per approved AP (mean and shrunk covariance of signal
vectors, chi-squared p-value), chosen because a new site never has labelled attack data. Full rules,
thresholds and limits: [docs/DETECTION_ENGINE.md](docs/DETECTION_ENGINE.md).

## Hardware

Arduino UNO Q (Qualcomm QRB2210 running Debian, STM32U585 running Zephyr), ESP32-S3 sensors, a
monitor-mode USB adapter, and Raspberry Pis that play the trusted and impostor access points in the lab.
Details: [docs/HARDWARE_UTILISATION.md](docs/HARDWARE_UTILISATION.md).

## Run it

Without hardware, in labelled simulation mode:

```bash
pip install starlette uvicorn numpy pyyaml
TWINPROOF_SOURCE=simulated TWINPROOF_DATA=/tmp/tp python3 backend/run.py   # http://localhost:8080
python3 -m pytest backend/tests -q
```

On a Windows laptop, `start-twinproof.bat` option 1 runs the backend, dashboard and phone app in
simulated RF. On the real lab hardware, follow [docs/HARDWARE_RUNBOOK.md](docs/HARDWARE_RUNBOOK.md)
and [docs/DEMO_RUNBOOK.md](docs/DEMO_RUNBOOK.md).

The dashboard in `frontend/dist` is prebuilt. To rebuild it: `cd frontend && npm install && npm run build`.

## Layout

```
backend/twinproof   capture, parser, fingerprints, detection, ML, canary, events, store, MCU link, API
backend/tests       pytest suite: frame parsing, evidence rules, verdicts, canary logic, MCU codec
frontend            React dashboard and phone PWA
android             TwinProof Alarm app
firmware            STM32 sketch for the UNO Q microcontroller, ESP32-S3 sensor firmware
lab                 lab AP profiles, Raspberry Pi agent, certificate script
deploy/unoq         install script, systemd unit, kiosk mode
twinproof-main      the team's earlier bring-up work: capture scripts, ESP32 sniffer, board tests
docs                architecture, detection engine, API contract, testing, runbooks
```

## Safety

Tested only on our own isolated lab network with dummy credentials. TwinProof never transmits
deauthentication frames and stores only the protected SSID.

## Team

- [Viren](https://github.com/Anonymous2512)
- [Prabhav Varshney](https://github.com/prabhav001)
