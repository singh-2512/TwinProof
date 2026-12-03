# Demo story: one Pi, one character

**GREEN** = real network. **BLUE** = suspicious, not proven. **RED** = proven fake.

All four Pis stay powered on. Each starts broadcasting only when its scene begins. Every scene button resets the
lab first, so the screen turns green for a few seconds before the new scene starts. No Reset click is needed
between scenes.

## The cast

| Pi | Character | Colour it causes |
|---|---|---|
| **Pi 1** (192.168.50.11) | The real college Wi-Fi | GREEN |
| **Pi 3** (192.168.50.13) | A second real access point, same name | GREEN |
| **Pi 4** (192.168.50.14) | The lazy attacker: same name, no password | BLUE |
| **Pi 2** (192.168.50.12) | The clever attacker: same name, same security, fake certificate | BLUE, then RED |

## The story (about 4 minutes)

Open the **Live demo** page on the laptop, source **Live hardware**. Phone armed and on the table.

### Scene 1: the real network. Pi 1, GREEN. Click **Run A** (31 s)
> "This is our college Wi-Fi, coming from Pi 1. TwinProof has learned what the real one looks like. Green means safe."

### Scene 2: a second real one. Pi 3, GREEN. Click **Run E** (31 s)
> "Now Pi 3 starts another access point with the same name. A campus has many of these. IT has registered it, so it
> stays green. The same name alone is not a crime."

### Scene 3: the lazy attacker. Pi 4, BLUE. Click **Run C** (blue after about 10 s)
> "Now Pi 4 copies our Wi-Fi name, but with no password. TwinProof turns blue: suspicious. It is not red, because
> an open network has no certificate we can check. We do not accuse without proof."

### Scene 4: the clever attacker. Pi 2, BLUE then RED. Click **Run D** (blue at about 13 s, red at about 21 s)
> "Pi 2 copies the name and the security. To your phone it looks identical. Blue: an unknown device is using our
> name. Now the UNO Q connects to it like a decoy user and asks for its certificate..."
>
> *(red, siren)* "...and it is fake. It copied the name on our certificate but not the key. Confirmed evil twin."

Press **ACKNOWLEDGE** on the phone: "The guard has seen it."

### Scene 5, if there is time: the perfect copy. Pi 2, BLUE then RED. Click **Run F** (red at about 23 s)
> "Now Pi 2 even copies Pi 1's hardware address. Every label is identical. But two devices cannot share one clock.
> TwinProof hears two clocks behind one address. Caught."

### End: click **Reset lab**. Everything returns to GREEN.

## What each piece of hardware does

| Hardware | Its job in one line |
|---|---|
| **Arduino UNO Q** | The brain: runs TwinProof and decides green, blue or red |
| **ALFA AWUS1900** (USB Wi-Fi adapter) | The ears: listens to every Wi-Fi access point nearby; never transmits |
| **UNO Q's built-in Wi-Fi** | The decoy user (canary): connects to a suspect and checks its certificate with a dummy account |
| **UNO Q's LED matrix** | The sign on the board: tick, !, X |
| **3 ESP32 sensors** | Extra ears in fixed spots: measure signal strength, which shows a fake is in the wrong place |
| **Pi 1, 2, 3, 4** | The actors: two real access points and two attackers (table above) |
| **Ethernet switch** | The private wiring between the UNO Q, the Pis and the laptop |
| **Laptop** | The control room: dashboard, scene buttons, siren and voice; passes alerts to the phone |
| **Android phone** | The guard's alarm: turns blue or red, sounds the siren, and acknowledges |

## Backup

* If Pi 4 cannot start its access point, Pi 2 plays scene 3 by itself; if Pi 2 fails, Pi 4 plays scenes 4 and 5.
* The "judge order" line on the Live demo page shows an older order. Follow this page.
