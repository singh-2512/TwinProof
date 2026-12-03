# Testing and validation

**Honesty rules.** Proposal targets (≥ 95 % detection, < 10 s to flag, < 60 s to confirm, ≤ 1 false alarm/day)
are targets. Results below are labelled by where they were measured. Live-RF results do not exist yet:
they are produced by running the scenarios on the bench and appear on the dashboard's **Validation** page.

## 1. Automated tests — `python3 -m pytest backend/tests -v`

38 tests, all passing on 25 Nov 2026 (development container, Python 3.13):

* parser: radiotap/beacon round-trip, FCS strip, bad-FCS drop, 4 security classes, element-layout hash
  invariance to TSF/seq, deauth parsing, pcap round-trip;
* MCU MessagePack codec (16 value types);
* physics: two transmitters → two TSF tracks; one AP with ±4 ms jitter → one track; skew estimate within 0.2 ppm;
* ML: χ² survival function vs tables (p = 0.001 at 16.266/3 dof, 13.816/2 dof; p = 0.05 at 3.841/1 dof);
  RF model accepts a trusted vector, rejects a vector from elsewhere;
* detection: trusted NORMAL; duplicate SSID SUSPICIOUS (not confirmed); open twin → downgrade;
  canary mismatch + passive anomaly → CONFIRMED; canary mismatch on a clean approved AP → NORMAL;
  canary pass on an unknown BSSID → `rogue_ap`; enterprise decision function (mismatch / pinned ok / unreachable);
* ESP32 summary line → observation;
* end-to-end: engine + simulated RF + scenario D → PASS.

## 2. Scenarios and ground truth

The scenario controller switches the lab APs and records ground truth; the detector never sees it.

| ID | Physical setup | Expected RF observations | Expected verdict | Dashboard / phone | MCU | Evidence recorded |
|---|---|---|---|---|---|---|
| A | Trusted AP 1 (ch 1, WPA2-ENT, lab cert) | one BSSID, one TSF track, RSSI vector matches profile | trusted NORMAL, 0 alarms | green | green lamp, ✓ | — |
| B | + impostor `twin-ent` (ch 6, same SSID+security, own BSSID, rogue cert) | unknown BSSID, different element layout (ath9k vs brcmfmac), vector near Sensor B | impostor SUSPICIOUS, trusted NORMAL | amber / **blue** | amber, chirps | UNKNOWN_BSSID, FINGERPRINT_DEVIATION, RF_LOCATION, OUI |
| C | impostor `twin-open` (OPEN) | as B + no RSN | SUSPICIOUS (HIGH) — canary n/a | amber / blue | amber | + SECURITY_DOWNGRADE, CANARY_NA |
| D | impostor `twin-ent`, canary probes it | cert SHA-256 ≠ pin; issuer *name* identical | CONFIRMED_EVIL_TWIN | red / **red** + siren | red, X, buzzer | + CANARY_CERT, canary transcript, camera still, .pcap |
| E | Trusted AP 2 (ch 6) registered in baseline | two approved BSSIDs, same SSID | both NORMAL, 0 alarms | green | green | — |
| F | impostor `twin-clone` (MAC = Trusted 1's BSSID, ch 1) | 2 TSF tracks, 2 seq counters, ~2× beacon rate, skew differs, RSSI shift | CONFIRMED (physical) | red | red | CLONE_TSF, BEACON_RATE, (SKEW_MISMATCH, RF_LOCATION) |
| G | **simulation only**: forged deauth flood naming Trusted 1 | ≥ 15 deauth/10 s | SUSPICIOUS (`anomalous_trusted`) | amber | amber | DEAUTH_FLOOD |

## 3. Measurement method

* **Detection latency** = time of the SUSPICIOUS alarm − time TwinProof received the impostor's first beacon.
  Also reported from the agent's "AP enabled" response (includes hostapd start and channel hopping).
* **Verification duration** = canary start → result (wpa_supplicant timestamps on the board).
* **Confirmation latency** = SUSPICIOUS → CONFIRMED.
* **False alarms** = alarms on BSSIDs labelled trusted, in scenarios A and E (and in any run).
* **Detection rate** = impostor runs (B, C, D, F) ending SUSPICIOUS or CONFIRMED / all impostor runs.
* All timestamps come from the UNO Q clock; runs are stored in SQLite and exported from the Validation page.

## 4. Results

### 4.1 Simulated RF environment — measured 25 Nov 2026 (development container, not the UNO Q)

13 runs (A×2, B×2, C×2, D×3, E×1, F×2, G×1), all PASS:

| Metric | Value |
|---|---|
| Detection rate | 9/9 impostor runs |
| False alarms on trusted APs (benign runs) | 0 in 3 runs |
| Confirmed by canary (D) | 3/3 |
| Detection latency from first beacon | median 0.53 s (0.37–0.72, n = 7) |
| From AP switch-on | median 0.83 s (0.65–1.75, n = 10) |
| Suspicious → confirmed | 3.0 s (D, auto-verify delay dominates) / ~9 s (F, clone persistence rule) |

What these numbers do **not** show: real RF loss, hostapd start-up (~1–3 s), AWUS1900 hopping on real
hardware, and canary timing — the simulated canary transcript uses fixed delays (2.5 s), so its duration
is meaningless and must not be quoted.

### 4.2 Live RF — measured on the bench, 2–3 Dec 2026 (UNO Q, real radios)

Source **Live hardware**: AWUS1900 hopping 1/6, 3 ESP32 sensors, Trusted AP 1 / impostor / Trusted AP 2 on
Raspberry Pi 5s, canary on the UNO Q's own wlan0. Numbers from `GET /api/metrics` on the board.

| Metric | Value | n | Date |
|---|---|---|---|
| Detection rate | **16/16** impostor runs (B, C, D, F, H) ended SUSPICIOUS or CONFIRMED | 16 | 2–3 Dec |
| False alarms | **0** alarms on trusted APs inside the 20 scored runs; **1 outside them** (2 Dec 18:06:30, blue, see below) | 20 | 2–3 Dec |
| Detection latency from first beacon (median, range) | **0.89 s** (0.23–1.08) | 14 | 2–3 Dec |
| From AP switch-on (incl. hostapd start) | **1.16 s** (0.34–2.20) | 16 | 2–3 Dec |
| Canary duration (probe → `cert_mismatch`) | **5.68 s** (5.66–5.90) | 6 | 2–3 Dec |
| Canary on the trusted AP (`cert_pinned_ok`, full PEAP with dummy account) | 33–46 s (association retries, status 38, before the AP accepts) | 2 | 2–3 Dec |
| Suspicious → confirmed | **7.0 s** median (6.0–18.0) | 8 | 2–3 Dec |
| Scenario D (canary confirm) | 6/8 overall; **3/3 since the fix below** | 8 | 3 Dec |
| Passive soak (trusted only, ≥ 30 min): alarms | **0** in 30.2 min (§4.3) | 170 samples | 3 Dec |

**The two D failures (2 Dec), found and fixed.** wlan0 does one canary at a time. On 2 Dec the
trusted AP had just been flagged by mistake (next paragraph), so the board was checking its certificate (33 s
with association retries); scenario D started during that
check, `canary.request()` handed back the running trusted-AP record, and D waited 60 s for an impostor check
that never started. A second variant: D started 7 s after C's auto-check of the impostor, and switching the
impostor's profile mid-handshake left that check `inconclusive`. Fix (`lab.py`, scenario D): only a canary
record for the impostor started after switch-on counts; if wlan0 is busy D waits and then starts its own
check (limit 120 s). Live D after reset, B→D and D→D all pass since (17–28 s per run).

**The false alarm on the trusted AP (2 Dec 18:06:30), found and fixed in code.** After a lab reset the first report
on Trusted AP 1 came from an ESP32, whose summaries carry no vendor elements. The detector read "not reported" as
"different" and raised SUSPICIOUS (`FINGERPRINT_DEVIATION`). `detection.py` now compares vendor elements only after a
full beacon; a regression test covers it. Run `deploy/laptop/update-board.ps1` to put it on the board.

### 4.3 Passive soak and camera — 3 Dec 2026

| Metric | Value |
|---|---|
| Passive soak, Trusted AP 1 only, live capture | **30.2 min** (3 Dec 2026, from 12:19), no scenarios run |
| Status samples (every 10 s) | 170, all **NORMAL** |
| New incidents / alarms on the trusted AP | **0** |
| Poll errors (laptop → board over the lab switch) | 0 |
| Bench webcam (Pi 4, `twinproof-camera`, port 8781) | **not working** on 3 Dec: the stream refuses connections. Restart the service on the Pi 4 or check the webcam's USB cable. It is used only for the bench view and snapshots; detection does not depend on it |

## 5. Hardware verification checklist (do once on the bench)

Checked 2–3 Dec 2026. ☑ verified on the bench · ☐ not yet verified.

| Check | How | Pass |
|---|---|---|
| AWUS1900 monitor + hopping 1/6 | Hardware page: type monitor, channel alternates | ☑ rtw88_8814au, monitor, hopping [1, 6], 0 hop errors |
| Radiotap TSFT present | AP detail → clock skew column fills after ~20 s | ☑ scenario F confirmed by two clocks on one BSSID |
| ESP32 sensors hello + summaries | Hardware: all "connected", protected beacons rising | ☑ A (ch 1), B (ch 6, via Pi #3), C (ch 11) |
| MCU Bridge | Hardware: MCU responding; matrix follows the verdict | ☑ App Lab UDP relay, matrix NORMAL ↔ CONFIRMED |
| ACK button (bench) | press → incident acknowledged on phone | ☐ |
| ACK on phone | phone ACKNOWLEDGE → incident `ack.via = phone app` | ☑ |
| Canary probe | scenario D → `cert_mismatch` with real SHA-256 values | ☑ observed 659cdbbc…, pinned abb67712… |
| Canary pinned pass | Trusted 1 → `cert_pinned_ok` | ☑ (automatic check after the 2 Dec false alarm) |
| Voice | Dashboard 🔊 Voice on → test alert speaks (board voice is off; laptop speaks) | ☐ |
| Camera | Operations shows the bench | see §4.3 |
| Phone foreground | arm → test confirmed → red + siren + vibration | ☑ Samsung SM-S921B over Wi-Fi via the laptop relay |
| Phone background | screen off → alarm still sounds | ☐ (ntfy replaced by the TwinProof Alarm app) |
| Reboot | power-cycle: service up, monitor mode, MCU green within 60 s | ☐ (service restart verified, 20 s) |

## 6. Safety and data handling (verified by design)

Only our own SSID `TwinProof-Lab` is processed; other APs are counted by hash; probe requests and data frames
never leave the kernel filter; canary uses a dummy lab account and sends nothing but an anonymous identity to
an AP whose certificate does not match; no deauthentication is transmitted; lab Pis are on an isolated switch.
