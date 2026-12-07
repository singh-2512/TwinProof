# TwinProof presenter guide

Everything you need to present TwinProof: what to say word by word, what to point at, what is happening
inside the system during each scene, and every technical word in the project explained simply.

* **Part 1** – before the judges arrive
* **Part 2** – the script, word by word (about 6 minutes)
* **Part 3** – what happens behind the scenes in each scene
* **Part 4** – judge questions with honest answers
* **Part 5** – every buzzword, explained
* **Part 6** – if something goes wrong

How to read the script: **CLICK** = do this on the laptop, **POINT** = point at this object,
**SAY** = say these words, *(quiet)* = do not say this, it is a note for you.

All numbers in this guide come from our own live runs on 2–3 December 2026 (stored on the board, page
**Validation**).

---

## Part 1 – Before the judges arrive (15 minutes before)

| # | Do this | You should see |
|---|---|---|
| 1 | Power on: switch, UNO Q (with its USB hub), all four Pis | Pi LEDs on |
| 2 | Laptop Ethernet cable in the lab switch, laptop Wi-Fi on your phone's hotspot | — |
| 3 | Double-click **`start-demo.bat`**, click **Yes** if Windows asks | four Pis `[ ok ]`, dashboard opens; keep the "TwinProof link" window open |
| 4 | Dashboard: click **🔊 Voice on**, then click anywhere on the page once | — |
| 5 | Open the **Hardware** page | ALFA ok, MCU responding, Sensor A and B connected, 3 lab agents ok, phone connected (Sensor C may be red: it is a spare, see Part 4) |
| 6 | Open the **Live demo** page, check the source says **Live hardware**, click **⟲ Reset lab** | screen green |
| 7 | Phone: open TwinProof Alarm → **Tap to arm alerts** → Settings → **Test confirmed** | phone red, siren, vibration, then back to green |
| 8 | Look at the board | LED matrix shows ✓, the small RGB lights are steady green |

Put the phone face up on the table where the judges can see it. Stand so you can reach the laptop and
point at the bench.

---

## Part 2 – The script, word by word

### Opening (30 seconds)

**SAY:**
> "Hi, we are team TwinProof. Our project catches **evil twin** Wi-Fi attacks.
> An evil twin is a fake Wi-Fi network that copies the name of a real one, for example the college
> Wi-Fi. Your phone cannot tell them apart, so it connects to the fake one, and the attacker can steal
> your login or watch your traffic.
> TwinProof does three things: it **watches** the air for copies of our network, it **verifies** a
> suspect by checking its digital certificate, and it **alerts** the guard with a clear reason.
> And it runs entirely on this one board, the Arduino UNO Q, with no cloud."

### Hardware tour (60 seconds)

**POINT** at each item as you say its line.

| Point at | SAY |
|---|---|
| UNO Q | "This is the brain, the Arduino UNO Q. It has two processors: a Qualcomm chip running Linux, where our detection software runs, and an STM32 microcontroller that drives the lights." |
| ALFA adapter (big antenna) | "This is the ear. It is a Wi-Fi adapter in listening mode. It hears every beacon, the 'I am here' message every Wi-Fi network sends about ten times a second. It never transmits." |
| ESP32 sensors | "These small boards are extra ears placed in different spots. They tell us how strongly each network is heard from each place, so we know where a signal comes from." |
| Four Pis | "These four Raspberry Pis are our actors. Each one can become a Wi-Fi network: two are real networks, two are attackers. We switch them on from the dashboard, one per scene." |
| LED matrix + RGB lights | "These lights show the verdict on the board itself: green tick is safe, blue exclamation is suspicious, red cross is a confirmed fake." |
| Phone | "This phone is the security guard's alarm. It turns blue or red, sounds a siren, and the guard can acknowledge it." |
| Laptop | "The laptop is only a screen and a remote control. All the detection happens on the board." |

**SAY:**
> "Our colours are simple. **Green** means a real network. **Blue** means suspicious, something is
> wrong but not proven yet. **Red** means proven fake. We only go red when we have proof."

### Scene 1 – The real network (Pi 1, GREEN) – about 30 seconds

**CLICK:** Live demo page → **▶ Run A** (Normal network).
**POINT:** at Pi 1.

**SAY:**
> "First, our real college Wi-Fi. It is called TwinProof_Lab_Ent and it is coming from Pi 1. It uses
> WPA2-Enterprise, the same kind of login that colleges and offices use.
> TwinProof has already learned what the real one looks like: its address, its settings, its signal
> pattern and even its clock."

**POINT:** at the board (green tick, green lights) and the phone (green).

**SAY:**
> "Everything is green. For twenty seconds TwinProof just watches the real network and checks it raises
> no false alarm. In our tests it ran for half an hour with zero false alarms."

*(quiet: the right-hand panel lists the steps; when it says the run passed, move on.)*

### Scene 2 – A second real access point (Pi 3, GREEN) – about 30 seconds

**CLICK:** **▶ Run E** (Two legitimate APs).
**POINT:** at Pi 3.

**SAY:**
> "Now Pi 3 switches on a second access point with exactly the same name. This is normal: a campus has
> hundreds of access points all called the same thing. The IT team registers this one, and TwinProof
> learns it too.
> It stays green. **The same name alone is not a crime.** A detector that panics at every copy of the name
> would raise false alarms all day, and people would ignore it."

### Scene 3 – The lazy attacker (Pi 4, BLUE) – blue after about 10 seconds

**CLICK:** **▶ Run C** (Security downgrade).
**POINT:** at Pi 4.

**SAY:**
> "Now our first attacker. Pi 4 copies our network name, but it is lazy: it has **no password at all**,
> it is an open network. Many phones would still join it."

*(wait for blue on the screen, the board and the phone)*

**SAY (when it turns blue):**
> "Blue, suspicious, in under a second after its first beacon. TwinProof found four separate
> reasons."

**CLICK:** the alert on the screen (or the **Incidents** page → newest incident) to open **"Why TwinProof
decided this"**.

**SAY (point at the list):**
> "One: an **unknown device** is using our name. Two: **security downgrade**, our network needs a login, this one
> has none. Three: its **beacon fingerprint** is different, its settings are laid out differently from
> our real access points. Four: its **signal comes from the wrong place**. Our model learned where the
> real access points are, and this signal pattern matches none of them.
> But notice: it is blue, not red. An open network has no certificate we can check, so we cannot
> **prove** it is fake. We do not accuse without proof."

### Scene 4 – The clever attacker (Pi 2, BLUE then RED) – blue ~13 s, red ~21 s

**CLICK:** **▶ Run D** (Enterprise certificate check).
**POINT:** at Pi 2.

**SAY:**
> "Now the clever attacker, Pi 2. It copies our name **and** our security. It even has a certificate with
> the same name as ours. To your phone this looks identical to the real network."

*(blue appears)*

**SAY:**
> "Blue: an unknown device is using our name, and its signal comes from the wrong place. That is
> suspicious, but a careful attacker could explain those away. So now TwinProof checks it.
> The UNO Q's own Wi-Fi connects to the suspect like a **decoy user**. We call it the **canary**. It asks
> the network to show its certificate, like asking for an ID card. It uses a dummy test account and
> never sends a real password."

*(red, siren on the laptop and the phone)*

**SAY:**
> "...and it is fake. The certificate has the same name as ours, but a different digital fingerprint. An
> attacker can copy a name; he cannot copy our secret key. That is cryptographic proof:
> **confirmed evil twin.** The whole check took under six seconds."

**CLICK:** the incident → scroll to **Canary verification**.

**SAY (point at the two hashes):**
> "Here are the two fingerprints: the one we expect, and the one the attacker showed. They do not match."

**POINT:** at the board (red X, red lights blinking fast), then pick up the phone.

**SAY:**
> "The board shows a red cross, and the guard's phone is ringing. The guard presses **Acknowledge**."

**CLICK (on the phone):** **ACKNOWLEDGE**.

**SAY:**
> "The siren stops and the system records who acknowledged it and when."

### Scene 5 – The perfect copy (Pi 2, BLUE then RED) – red after about 23 seconds

*(Skip this scene if you are short of time.)*

**CLICK:** **▶ Run F** (Cloned BSSID).

**SAY:**
> "Last attack: the perfect copy. Now Pi 2 copies **everything**, even the hardware address of our real
> access point, Pi 1. Name, address, security, all identical. Any check that compares names and
> addresses is blind here, because every label matches."

*(blue appears)*

**SAY:**
> "But every Wi-Fi access point has its own internal **clock**, and it writes the time into every beacon.
> Two different devices cannot share one clock. TwinProof now hears **two different clocks** behind one
> address, which is physically impossible for one device. It keeps watching for fifteen seconds to be sure..."

*(red)*

**SAY:**
> "...and red: confirmed, by physics. Labels can be copied, hardware cannot."

### Closing (30 seconds)

**CLICK:** **⟲ Reset lab** (everything goes green).

**SAY:**
> "To sum up: TwinProof caught every impostor in our tests, 16 out of 16, usually in under a second
> after its first beacon. It proves a fake with a certificate check in about six seconds, and it had no
> false alarms in half an hour of watching. It runs entirely on one Arduino UNO Q, with the board, the
> dashboard and the guard's phone all showing the same verdict and the reason behind it.
> Thank you, we are happy to take questions."

---

## Part 3 – What happens behind the scenes

### Always running in the background

1. **Listening.** The ALFA adapter is in *monitor mode*: it hears all Wi-Fi management frames. It
   **hops** between channel 1 and channel 6, staying 350 ms on each. Sensor A sits on channel 1,
   Sensor B on channel 6 (through Pi 4 or Pi 3).
2. **Filtering.** Only beacons that use our network name (`TwinProof_Lab_Ent`) are kept. Other networks
   are only counted, never stored (privacy by design).
3. **Fingerprinting.** For every address (BSSID) using our name, TwinProof keeps:
   its security settings, the layout of its beacon (which parts come in which order), its channel,
   its **TSF clock** readings, its **sequence numbers**, how many beacons per second arrive, and how
   strongly each listener hears it (**RSSI**).
4. **Judging.** About once a second every address is checked against the **baseline** (what the real
   access points looked like when TwinProof learned them). Each problem found is a piece of
   **evidence**, in one of four classes: identity, configuration, physical, active.
5. **Verdict.** No medium-or-higher evidence → **NORMAL** (green). At least one → **SUSPICIOUS**
   (blue). Suspicious **plus** a failed certificate check, **or** two clocks on one address for 15
   seconds → **CONFIRMED EVIL TWIN** (red).
6. **Alerting.** A verdict change is sent to: the LED matrix and RGB lights (through the STM32), the
   dashboard (live event stream), the laptop voice and siren, and the phone app (through the laptop
   relay). The incident and a `.pcap` copy of the captured frames are saved in the board's database.

**Every scene button** first **resets the lab**: Pi 1 on, all other Pis off, old incidents closed.
Then it checks the baseline exists, switches on the scene's Pi through its **lab agent** (a small program
on each Pi that starts `hostapd`, the access-point software), and finally **scores** the result against
the ground truth (what we know is real or fake). The detector itself never sees the ground truth.

### Scene 1 – Run A, Normal network

| Step | What happens |
|---|---|
| Reset | Pi 1 runs `hostapd` with profile `trusted-ent`: WPA2-Enterprise, channel 1, the lab certificate. |
| Baseline | Already learned: Pi 1's address `2c:cf:67:88:f4:f7`, its settings, its clock skew and its signal pattern. |
| Watch 20 s | Every beacon of Pi 1 matches the baseline: same address, same settings, one clock, one sequence counter, normal beacon rate, signal from the usual place. |
| Score | Pass if Pi 1 stayed NORMAL and no alarm was raised. |

Why it matters: it proves we don't raise false alarms on the real network.

### Scene 2 – Run E, Two legitimate APs

| Step | What happens |
|---|---|
| Inject | Pi 3 starts `trusted2-ent`: same name and security, channel 6, its own address `…:f4:cc`. |
| Register | The scenario adds Pi 3 to the approved list, like IT registering a new access point, and learns its baseline, **including its signal pattern** (ALFA + Sensor B on channel 6). |
| Watch 20 s | Both addresses are approved, so the same name on two addresses causes no evidence. |
| Score | Pass if both stayed NORMAL. |

Hidden importance: the signal pattern learned here for Pi 3 is what the ML model later uses to say
"the attacker's signal comes from a place where no real access point stands" in scenes 3 and 4.

### Scene 3 – Run C, Security downgrade (Pi 4)

| Time | What happens |
|---|---|
| 0 s | Reset, then Pi 4 starts profile `twin-open`: our name, channel 6, **no security**. |
| ~2 s | First beacons heard (hostapd needs 1–2 s to start). TwinProof waits for at least 3 beacons before judging an unknown address. |
| < 1 s after first beacon | Evidence found (real run, 2 Dec): **UNKNOWN_BSSID** (address `d8:3a:dd:…` not approved), **SECURITY_DOWNGRADE** (WPA2-Enterprise expected, Open seen, severity high), **FINGERPRINT_DEVIATION** (element-layout hash 65b0572b expected, e8faf903 seen: the Pi 4 builds its beacon differently), **RF_LOCATION** (ML: signal pattern matches no approved access point, p ≈ 10⁻¹¹), **OUI_UNFAMILIAR** (vendor prefix D8:3A:DD not in our fleet, low severity). Verdict **SUSPICIOUS**, "High suspicion from 3 independent evidence classes". |
| after | The automatic canary is **not** started: an open network has no certificate or key to check. |

Measured: detection 0.31–0.96 s after the first beacon.

### Scene 4 – Run D, Enterprise certificate check (Pi 2)

| Time | What happens |
|---|---|
| 0 s | Reset, then Pi 2 starts `twin-ent`: our name, WPA2-Enterprise, channel 6, its own address `…:f4:99`, and a **rogue RADIUS certificate**: same names as ours, different key. |
| ~1 s after first beacon | **UNKNOWN_BSSID** + **RF_LOCATION** → **SUSPICIOUS** (blue). Pi 2 is the same model as Pi 1, so its beacon layout and vendor prefix match: only the address and the signal position give it away. That is why we need the canary. |
| +6 s | The **auto-verify** rule starts the canary on suspicious, non-open networks after a 6 s delay. |
| canary, ~5.7 s | The UNO Q's own Wi-Fi (`wlan0`, run by `wpa_supplicant`) tunes to channel 6 and starts a **PEAP** login to the suspect, sending only the anonymous outer identity `anonymous@twinproof.lab`. The fake RADIUS server presents its certificate. TwinProof takes its **SHA-256** hash and compares it with the **pinned** hash of our real certificate. Real run: pinned `abb67712…`, seen `659cdbbc…` → `cert_mismatch`. The exchange stops before any password is sent. |
| red | **CANARY_CERT** (critical) + passive evidence → **CONFIRMED EVIL TWIN**, "Confirmed by cryptographic proof". MCU: red X fast blink; laptop siren + voice; phone siren, long vibration and torch flashing. |
| ACK | Phone ACKNOWLEDGE → the incident records `ack via phone app`; siren stops. |

Measured: suspicious → confirmed 6–7 s; canary 5.65–5.90 s.

### Scene 5 – Run F, Cloned BSSID (Pi 2)

| Time | What happens |
|---|---|
| 0 s | Reset, then Pi 2 sets its own Wi-Fi MAC address to **Pi 1's** address `2c:cf:67:88:f4:f7` and starts `twin-clone` on **channel 1**, the same channel as Pi 1. |
| | Its beacons look identical, so they merge into Pi 1's record. No "unknown address" evidence is possible. |
| ~1–2 s | The **TSF tracker** sorts each beacon by its clock value. Each AP's clock starts at zero when it starts broadcasting, and Pi 1 started a few seconds before Pi 2, so the two clocks show different times. The beacons now fall on **two separate timelines** (real run: 7.3 s apart, seen by the ALFA). **CLONE_TSF** (critical) → **SUSPICIOUS**. Other physical checks can add to it: **BEACON_RATE** (Sensor A, fixed on channel 1, receives about twice the normal ~9.8 beacons/s) and two **sequence-number** counters (**CLONE_SEQ**), but in our live runs the two clocks alone were enough. |
| +15 s | The rule needs both clocks to stay alive for 15 s (`clone_confirm_s`), so one glitch can't cause red. → **CONFIRMED EVIL TWIN**, "Confirmed by physical proof (two clocks on one BSSID)". |
| sometimes | The auto-canary also runs on the suspicious address; if it reaches Pi 2 it adds **CANARY_CERT**. |

Measured: suspicious → confirmed 12–15 s.

### What we do *not* demo (exists in code)

| Run | What it is | Why not in the main story |
|---|---|---|
| B | Duplicate SSID, same as D without the canary step | D shows the same and more |
| H | Clone on the other channel: one address on channel 1 and 6 at once (**CHANNEL_SPLIT**) | extra variant of F |
| I | WPA2-Personal impostor (**SECURITY_MISMATCH**) | the canary deliberately does not do a password handshake (it would hand the attacker material to crack) |
| G | Deauthentication flood | **simulation only**: transmitting deauth frames is an attack, our lab never sends them |

---

## Part 4 – Judge questions, with honest answers

**"Where is the AI / ML?"**
> "A small model on the UNO Q learns the signal-strength pattern of each real access point, as heard by
> the ALFA and the ESP32 sensors. When a suspect transmits from a place where no real access point
> stands, it adds 'signal from the wrong place' as evidence. You saw it in scenes 3 and 4. It is
> one piece of evidence; we never go red on the model alone. Red needs a certificate check or the
> two-clocks proof." *(It is a Gaussian model with a statistical test, not a neural network. Say so if
> asked.)*

**"Why not just block every network with the same name?"**
> "Because real networks share names. Every campus has hundreds of access points called the same thing.
> Scene 2 showed that. We look at who is transmitting, how, and from where."

**"Can't the attacker copy the certificate?"**
> "He can copy everything that is public: the names on it. He cannot copy the secret key, so his
> certificate has a different fingerprint. Our canary checks that fingerprint."

**"Do you capture people's passwords?"**
> "No. The canary uses a dummy lab account, and against a fake it stops before sending even that. We
> only process our own lab network name; other networks are counted, not stored. No real user data."

**"What if the attacker sets his clock to match?"**
> "Then other checks still catch him: the sequence counter, the doubled beacon rate, the signal
> position, and the certificate check. Matching a clock exactly, continuously, is very hard, but we
> don't rely on one signal."

**"Why is the open network only blue?"**
> "An open network has no certificate or key, so there is nothing to prove. We report it as highly
> suspicious with four reasons, but we only say 'confirmed' with proof."

**"Why does Sensor C show red on the Hardware page?"**
> "It is a spare sensor for channel 11. Our scenes run on channels 1 and 6, so it isn't needed today."

**"Does it work outside the lab?"**
> "Today it is a lab prototype on 2.4 GHz channels 1 and 6, tested with our own access points. A real
> deployment would add 5 GHz, more channels and the organisation's real certificate. The method is the same."

**"How fast is it?"** "Under a second after the attacker's first beacon (median 0.89 s), about six
seconds more to prove it with the certificate."

**"What are the limits?"** "Signal strength changes when people move, so it is never used alone. An
attacker standing right next to the real access point is not separable by signal strength. We need the
real network's certificate pinned in advance."

---

## Part 5 – Every buzzword, explained

### Wi-Fi basics

| Word | Simple meaning |
|---|---|
| **Wi-Fi / 802.11** | The standard wireless network. "802.11" is its official name. |
| **Access point (AP)** | The box that creates a Wi-Fi network (a router's wireless part). Our Pis act as APs. |
| **SSID** | The network's name, what you see in the Wi-Fi list. Ours: `TwinProof_Lab_Ent`. Anyone can copy it. |
| **BSSID** | The hardware address of one access point. Many APs can share an SSID; each has its own BSSID. |
| **MAC address** | A device's hardware address, six pairs like `2c:cf:67:88:f4:f7`. An AP's BSSID is its MAC address. It can be changed in software. |
| **OUI** | The first half of a MAC address, which identifies the maker (e.g. `2C:CF:67` = our Pi 5s). |
| **Locally administered MAC** | A MAC address set by software rather than the factory; a hint of tampering (evidence LAA_BSSID). |
| **Frame** | One Wi-Fi message. |
| **Management frame** | A control message (announce, join, leave), not user data. We only read these. |
| **Beacon / beacon frame** | The "I am here" message every AP sends, about 10 times a second, containing its name, address, security and clock. TwinProof's main input. |
| **Beacon interval** | Time between beacons, normally 100 **TU** (1 TU = 1.024 ms), so ~9.8 beacons per second. |
| **Channel** | Which radio frequency the AP uses. On 2.4 GHz, channels 1, 6 and 11 don't overlap. We use 1 and 6. |
| **2.4 GHz / 5 GHz** | The two common Wi-Fi bands. Our lab uses 2.4 GHz. |
| **Information elements (IEs)** | The parts inside a beacon (name, rates, security, vendor extras). |
| **Element layout / fingerprint hash** | Which IEs appear and in what order, turned into a short code. Different hardware/software builds beacons differently. |
| **RSN element** | The part of a beacon describing its security (ciphers, login type). |
| **Sequence number** | A counter in every frame, going up by one each time. One device = one counter. |
| **RSSI / dBm** | Received signal strength. −30 dBm is very strong, −80 dBm weak. |

### Security words

| Word | Simple meaning |
|---|---|
| **Evil twin** | A fake AP that copies a real network's name (and maybe more) to trick devices into joining it. |
| **Rogue AP** | Any unauthorised AP on a network. An evil twin is a rogue AP that imitates a real one. |
| **Open network** | No password, no encryption. Can't prove who it is. |
| **WPA2-Personal (PSK)** | One shared password for everyone (home Wi-Fi). PSK = pre-shared key. |
| **WPA2-Enterprise** | Each user logs in with their own account, checked by a RADIUS server (college/office Wi-Fi). |
| **Security downgrade** | The fake offers weaker security than the real one (e.g. open instead of Enterprise). |
| **802.1X** | The standard behind Enterprise login. |
| **EAP** | The login conversation used by 802.1X. |
| **PEAP / MSCHAPv2** | A common EAP method: first a secure tunnel (TLS), then the username/password inside it. |
| **Outer / anonymous identity** | The harmless name sent before the tunnel opens. Our canary sends only `anonymous@twinproof.lab` to a suspect. |
| **RADIUS server** | The server that checks Enterprise logins and proves the network is real with its certificate. |
| **Certificate** | A digital ID card. It has names (copyable) and a public key tied to a secret private key (not copyable). |
| **CA (certificate authority)** | Who signs certificates. Our lab has its own CA. |
| **SHA-256 hash** | A 64-character fingerprint of a file. Change one bit and the fingerprint changes completely. |
| **Certificate pinning** | Writing down the exact fingerprint of the real certificate in advance and accepting only that one. |
| **4-way handshake** | How a WPA2 device and AP prove they both know the key. Our canary does not do this against suspects (it would give an attacker cracking material). |
| **Deauthentication (deauth) frame / flood** | A "you are disconnected" message. Attackers forge many to push users off the real AP onto the twin. |
| **PMF / 802.11w** | Protected management frames: a feature that blocks forged deauths. |
| **hostapd** | The Linux program that turns a Wi-Fi chip into an access point. Runs on our Pis; its built-in RADIUS server is our real/fake RADIUS. |
| **wpa_supplicant** | The Linux program that connects to Wi-Fi as a user. Our canary uses it. |

### TwinProof's detection words

| Word | Simple meaning |
|---|---|
| **Monitor mode** | A Wi-Fi adapter listening to everything in the air without joining any network. Our ALFA does this. |
| **Promiscuous mode** | The ESP32 version of monitor mode. |
| **Channel hopping / dwell** | The ALFA switches between channels 1 and 6, staying 350 ms on each (dwell). |
| **Radiotap** | Extra information the adapter adds to each captured frame: signal strength, channel, time. |
| **tcpdump / BPF** | The capture tool and its kernel filter. It hands TwinProof only management frames. |
| **Baseline / Learn** | Recording what the real APs look like (addresses, settings, clock, signal pattern). The **Learn baseline (25 s)** button. |
| **Approved / registered AP** | An AP in the baseline, allowed to use our name. |
| **TSF (Timing Synchronization Function)** | A microsecond clock inside every AP, written into every beacon. It starts at zero when the AP starts. |
| **TSF track / timeline** | A series of beacons whose clock values fit one running clock. One AP = one track. |
| **Two clocks on one BSSID (CLONE_TSF)** | Beacons with the same address but two separate timelines = two devices sharing an address. Physical proof of a clone. |
| **Clock skew** | Every clock runs a tiny bit fast or slow because its quartz crystal is imperfect. |
| **ppm (parts per million)** | How skew is measured: 10 ppm = 10 microseconds gained per second. A stable hardware property: cloning an address does not copy it (SKEW_MISMATCH). |
| **Crystal oscillator** | The quartz part that sets a chip's clock speed; each one is slightly different. |
| **Beacon rate (BEACON_RATE)** | Beacons per second heard on one channel. Two transmitters on one address roughly double it. |
| **Sequence counter (CLONE_SEQ)** | Two independent counters on one address = two devices. |
| **RSSI vector** | The signal strengths of one AP as heard by several listeners at once, e.g. ALFA −31 dBm, Sensor B −37 dBm. Acts like a location. |
| **RF signature** | The learned, typical RSSI vector of a real AP. |
| **Edge ML / on-device ML** | Machine learning running on the board itself, not in the cloud. |
| **Gaussian model** | A bell-curve model of what normal signal strengths look like for each real AP. |
| **Mahalanobis distance** | How far a new signal pattern is from the learned normal one, in "typical spreads". |
| **Chi-square test / p-value** | Turns that distance into a probability: p = 0.001 means "this would happen by chance only 1 time in 1000". We flag below 0.001. |
| **Unsupervised** | The model learns only from normal data; it needs no attack examples. |
| **Canary** | Our decoy client: the UNO Q's own Wi-Fi connects to a suspect with a dummy account to check its certificate. Named after the canaries miners used as early warnings. |
| **Active verification** | Talking to the suspect (the canary) instead of only listening. |
| **Auto-verify** | The canary starts by itself 6 s after an AP turns suspicious (not for open networks). |
| **Evidence** | One finding with a code, a severity and a plain-English reason. |
| **Evidence classes** | Identity (who it claims to be), configuration (what it advertises), physical (what its radio does), active (what the canary proved). |
| **Severity** | info, low, medium, high, critical. Medium or higher counts toward a verdict. |
| **Corroboration** | On an approved AP a single noisy physical finding is only shown as "low" until a second independent finding agrees. Prevents false alarms. |
| **Verdict** | NORMAL (green), SUSPICIOUS (blue), CONFIRMED_EVIL_TWIN (red). |
| **Incident** | The record of one alert: evidence, timeline, canary result, timings, acknowledgement. |
| **Acknowledge (ACK)** | The guard confirms they have seen the alert. |
| **Ground truth** | What we know is real or fake in each scenario. Used only for scoring, never shown to the detector. |
| **Detection latency** | Time from the attacker's first beacon to the blue alert. |
| **False alarm** | An alert on a real AP. |
| **.pcap / Wireshark** | The standard file of captured frames, saved with each incident; opens in Wireshark. |

### Evidence codes you may see on screen

| Code | Meaning | Severity |
|---|---|---|
| UNKNOWN_BSSID | An unregistered address is using our name | medium |
| LAA_BSSID | The address was set in software | low |
| OUI_UNFAMILIAR | Maker prefix not in our fleet | low |
| SECURITY_DOWNGRADE | Weaker security than ours | high |
| SECURITY_MISMATCH | Different security type | medium/high |
| CONFIG_VARIANTS | One address announcing two security settings | high |
| RSN_MISMATCH | Same security type, different details | medium |
| FINGERPRINT_DEVIATION | Beacon layout/settings differ from the real AP | medium |
| UNEXPECTED_CHANNEL | On a channel our network doesn't use | low |
| CHANNEL_SPLIT | One address on two channels at once | high |
| CLONE_TSF | Two clocks behind one address | critical |
| CLONE_SEQ | Two sequence counters behind one address | high |
| BEACON_RATE | More beacons than one AP can send | medium |
| SKEW_MISMATCH | Clock speed differs from the real AP's | high |
| RF_LOCATION | Signal comes from the wrong place (ML) | medium |
| DEAUTH_FLOOD | Many disconnect messages naming our AP | medium |
| CANARY_CERT | Certificate fingerprint is not ours | critical |
| CANARY_PSK | Password handshake failed | high |
| CANARY_PASS | The AP proved it has our credentials | info |
| CANARY_NA | Nothing to verify (open network) | info |
| CANARY_INCONCLUSIVE | The check could not finish | info |

### Hardware and software words

| Word | Simple meaning |
|---|---|
| **Arduino UNO Q** | Our board: Qualcomm **QRB2210** processor running **Debian Linux**, plus an **STM32U585** microcontroller. |
| **MCU (microcontroller)** | A small, simple processor for real-time jobs; ours drives the LED matrix and RGB lights. |
| **Zephyr** | The small real-time operating system on the STM32. |
| **App Lab / Bridge / RPC** | Arduino's tool and link that lets Linux call functions on the STM32 (`set_state`). |
| **ALFA AWUS1900** | USB Wi-Fi adapter (Realtek RTL8814AU chip, `rtw88` driver) used in monitor mode. |
| **ESP32 / ESP32-S3** | Small, cheap Wi-Fi chips used as fixed-channel sensors. |
| **UDP forwarding** | Pi 3/Pi 4 send Sensor B's readings to the board over Ethernet (UDP port 5005). |
| **Raspberry Pi 5 / Pi 4** | Small Linux computers; our test APs. Pi 5 Wi-Fi chip: CYW43455 (`brcmfmac` driver). |
| **Lab agent** | Small program on each Pi (port 8780, token-protected) that starts/stops allow-listed AP profiles. |
| **Profile** | A preset AP setup: `trusted-ent`, `trusted2-ent`, `twin-ent`, `twin-open`, `twin-clone`, … |
| **Ethernet switch / lab network** | Wired network 192.168.50.x linking board, Pis and laptop. No internet. |
| **Relay** | Laptop program that passes the dashboard and phone traffic to the board and announces the laptop to the phone (UDP 38080). |
| **systemd service** | Linux keeps TwinProof running and restarts it in 2 s if it crashes. |
| **Python / Starlette / Uvicorn** | The backend language and web server. |
| **React** | The dashboard's web framework. |
| **SQLite** | The small database on the board storing baseline, incidents and runs. |
| **NumPy** | Maths library for the ML model. |
| **Simulated RF** | A labelled practice mode: fake frames through the same detector. Everything is stamped SIMULATED. Use only as a fallback. |

---

## Part 6 – If something goes wrong

| Problem | Do this, and say it plainly |
|---|---|
| A scene stays blue in scene 4 | Keep talking through the evidence; the canary may be waiting for the Wi-Fi radio. It waits up to 2 minutes. |
| A Pi does not start | Scenes swap Pis automatically (Pi 2 and Pi 4 cover each other). |
| Phone offline | Show the board lights and the dashboard; the phone replays missed alerts when it reconnects. |
| ALFA missing on the Hardware page | Unplug and replug it in the UNO Q's hub, wait 10 s. |
| Everything fails | Live demo page → source **Simulated RF** → run C and D. Say: "This is our labelled simulation: synthetic frames through the same detector." |
| After the demo | **⟲ Reset lab**. To get internet back on the laptop's Ethernet: double-click **`fix-internet.bat`**. |

Full checklist and fallback table: [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md). Story outline: [DEMO_STORY.md](DEMO_STORY.md).
