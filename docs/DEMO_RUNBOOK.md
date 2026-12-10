> **Full hardware setup: TwinProof hardware runbook** (https://claude.ai/artifact/1D3utuS1ANf1mS1JALF487) and
> `docs/HARDWARE_RUNBOOK.md`. Sections A and B below match the bench as verified on 2–3 Dec 2026.

# Demo runbook

## A. Lab as built (already done; redo only after re-imaging a device)

Lab Ethernet `192.168.50.0/24` on one switch, no router, no internet.

| Device | Address | Role |
|---|---|---|
| UNO Q | 192.168.50.20 | TwinProof service (`/opt/twinproof`), AWUS1900 monitor radio, canary on wlan0, MCU, Sensors A + C |
| Pi 5 #1 | 192.168.50.11 | Trusted AP 1 (`trusted-ent`) |
| Pi 5 #2 | 192.168.50.12 | Impostor (`twin-*` profiles, rogue RADIUS cert) |
| Pi 5 #3 | 192.168.50.13 | Trusted AP 2 (GREEN, scene E) |
| Pi 4 | 192.168.50.14 | blue attacker only (scenes B, C, I), no spare for Pi 2 + Sensor B (ESP32, channel 6) + bench webcam (`twinproof-camera`, port 8781) |
| Laptop | 192.168.50.5 (Ethernet) + any Wi-Fi | dashboard + phone relay |

* Laptop Ethernet address (once, admin PowerShell):
  `Set-NetIPInterface -InterfaceAlias Ethernet -Dhcp Disabled; New-NetIPAddress -InterfaceAlias Ethernet -IPAddress 192.168.50.5 -PrefixLength 24`
  (undo: `Set-NetIPInterface -InterfaceAlias Ethernet -Dhcp Enabled`). `start-twinproof.bat` option 2 offers it too.
* **Phone** (Android): install `TwinProof-Alarm.apk`. No USB, no ntfy, no Chrome flags. The phone and the laptop
  join one Wi-Fi (the phone's own hotspot is safest; BITS-WILP worked on 3 Dec). The laptop relay
  (`deploy/laptop/relay.py --wifi`, started by option 2) forwards to the board and broadcasts the UDP 38080
  beacon, so the app finds the laptop by itself (Wi-Fi devices can only read alerts, acknowledge and send a test alert); otherwise type the address the "TwinProof link" window prints.
* Updating board code: `scp <file> arduino@192.168.50.20:/tmp/` then `sudo cp` into `/opt/twinproof/...` and
  `sudo systemctl restart twinproof` (keep a `.bak`).
* Baseline is stored on the board; to relearn: Demo page → *Reset lab* → *Learn baseline (25 s)*.

## B. Bring-up on demo day (15 min before)

| Step | Check |
|---|---|
| Power the switch, UNO Q (hub), four Pis | — |
| Laptop: Ethernet cable in the lab switch, Wi-Fi on the phone's hotspot (or venue Wi-Fi) | — |
| Double-click **`start-demo.bat`** (sets the laptop's Ethernet to 192.168.50.5, stops the practice copy on the laptop, then runs `start-twinproof.bat` option 2) | four Pis `[ ok ]`, dashboard opens at `http://127.0.0.1:8080`; keep the "TwinProof link" window open. After the demo, **`fix-internet.bat`** gives the Ethernet back to normal internet |
| Dashboard → click 🔊 **Voice on**, then click the page once | browser speaks alerts (board voice is off) |
| Hardware page | AWUS1900 ok · MCU responding · Sensors A/B/C connected · 3 lab agents ok · phone connected |
| Demo page → *Reset lab* | Trusted 1 on, impostor off |
| Phone: open app → **Tap to arm alerts** → Settings → *Test confirmed* | red + siren + vibration, then back to green |
| Bench | lamps green, matrix ✓ |

Scenario buttons reset the lab themselves. Click **Reset lab** at the end and between judges.

## C. Live demonstration script

Follow [DEMO_STORY.md](DEMO_STORY.md): scenes A, E, C, D, F, one Pi per character.

## D. Reset between judges

Demo → **Reset lab** (stops impostor/AP2, starts Trusted 1, resolves incidents, clears canary results) →
phone shows RESOLVED, tap OK → ready in ~5 s. The baseline stays.

## E. Fallback plan

| Problem during the demo | Action (say it plainly) |
|---|---|
| Impostor Pi does not start | Demo → source **Simulated RF** → run B/D. "This is our labelled simulation: synthetic frames through the same detector." Everything is stamped SIMULATED; MCU shows a dot in the matrix corner. |
| Canary fails on hardware | stay live for B/C; run D in Simulated RF |
| AWUS1900 drops | ESP32s still detect B/C; Hardware page shows the fault honestly |
| Phone offline | it reconnects and replays missed alerts; otherwise show the dashboard + bench lamps |
| Phone can't find the laptop on venue Wi-Fi | venue Wi-Fi likely blocks device-to-device traffic: turn on the phone's hotspot, join it from the laptop, wait 5 s (the relay re-announces), or type the address the "TwinProof link" window prints into the app |
| D stays blue (SUSPICIOUS) | wlan0 was busy with another certificate check; D now waits for it (up to 2 min). Keep talking through the evidence; it turns red when the check finishes |
| Backend crash | systemd restarts it in 2 s; the dashboard reconnects by itself (the current App Lab sketch has no separate MCU fault pattern) |
| Total failure | backup video + Walkthrough page (works with the last stored incident) |

## F. Shutdown

`sudo systemctl stop twinproof` · Pis: `sudo systemctl stop twinproof-lab-agent` · power off.
