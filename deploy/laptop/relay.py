#!/usr/bin/env python3
"""Laptop relay: 127.0.0.1:<port> -> the UNO Q's TwinProof server (stdlib only, Windows/Linux/macOS).

    python deploy/laptop/relay.py --board 192.168.50.20 [--port 8080]

Why: with no router there is no Wi-Fi for the phone.  The phone is plugged into the laptop by USB and
`adb reverse tcp:8080 tcp:8080` makes the phone's own 127.0.0.1:8080 reach this relay, which passes the
bytes (including the live event stream) to the board over the lab Ethernet.  The laptop's browser also
opens the dashboard at http://127.0.0.1:8080, which browsers treat as a secure page (sound, speech).

Wireless phone (no USB):  python deploy/laptop/relay.py --board 192.168.50.20 --wifi
Put the laptop and the phone on one Wi-Fi (best: the phone's own hotspot; campus Wi-Fi often blocks
device-to-device traffic).  --wifi listens on every interface and broadcasts the same UDP 38080 beacon
the board uses (backend/twinproof/discovery.py), so the TwinProof Alarm app finds the laptop by itself.
The lab Ethernet is skipped: the board already announces itself there.
TwinProof's API has no login, so devices on the Wi-Fi get only what the alarm app needs (status, alerts,
acknowledge, test alert). The dashboard and the lab controls answer only on this laptop (127.0.0.1).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import socket
import sys
import threading
import time
import urllib.request

DISCOVERY_PORT = 38080


def wifi_addresses(skip_prefix: str) -> list[str]:
    """This machine's IPv4 addresses, without loopback, link-local and the lab subnet."""
    found: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.add(info[4][0])
    except OSError:
        pass
    for probe in ("10.255.255.255", "192.168.255.255", "172.31.255.255"):
        try:                                    # no packet is sent; asks the OS which source it would use
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((probe, 1))
            found.add(s.getsockname()[0])
            s.close()
        except OSError:
            pass
    return sorted(ip for ip in found
                  if not ip.startswith(("127.", "169.254.", "0.", "172.24.")) and not ip.startswith(skip_prefix))


def beacon(board: str, board_port: int, port: int, stop: threading.Event) -> None:
    """Announce this laptop on its Wi-Fi networks once a second, with the board's live level."""
    lab_prefix = board.rsplit(".", 1)[0] + "."
    state = {"mode": None, "level": None}
    last_status, last_ips, shown = 0.0, 0.0, None
    ips: list[str] = []
    while not stop.is_set():
        now = time.time()
        if now - last_status > 3:
            last_status = now
            try:
                with urllib.request.urlopen(f"http://{board}:{board_port}/api/status", timeout=2) as r:
                    st = json.loads(r.read())
                state = {"mode": st.get("mode"), "level": st.get("level")}
            except Exception:                   # noqa: BLE001 - keep announcing even if the board blips
                pass
        if now - last_ips > 5:
            last_ips = now
            ips = wifi_addresses(lab_prefix)
            if ips != shown:
                shown = ips
                for ip in ips:
                    print(f"{time.strftime('%H:%M:%S')} phone on Wi-Fi: http://{ip}:{port}  (app finds it by itself)",
                          flush=True)
                if not ips:
                    print(f"{time.strftime('%H:%M:%S')} no Wi-Fi address yet: join the phone's hotspot", flush=True)
        msg = json.dumps({"twinproof": 1, "port": port, "name": socket.gethostname()[:40], **state},
                         separators=(",", ":")).encode()
        for ip in ips:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.bind((ip, 0))
                s.sendto(msg, ("255.255.255.255", DISCOVERY_PORT))
                s.close()
            except OSError:
                pass
        stop.wait(1.0)


PHONE_REQUESTS = re.compile(
    r"GET /api/(health|status|stream|incidents)(\?\S*)? HTTP/1\.[01]"
    r"|POST /api/(alerts/test|incidents/[A-Za-z0-9-]+/ack) HTTP/1\.[01]")


async def phone_request(r: asyncio.StreamReader) -> bytes | None:
    """One complete request from a Wi-Fi device, or None if it is not one the alarm app makes."""
    head = (await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 10)).decode("latin-1")
    first, *headers = head[:-4].split("\r\n")
    names = [h.split(":", 1)[0].strip().lower() for h in headers]
    if not PHONE_REQUESTS.fullmatch(first) or "transfer-encoding" in names or names.count("content-length") > 1:
        return None
    size = int(headers[names.index("content-length")].split(":", 1)[1]) if "content-length" in names else 0
    if not 0 <= size <= 65536:
        return None
    body = await asyncio.wait_for(r.readexactly(size), 10)
    keep = [h for h, n in zip(headers, names) if n not in ("connection", "keep-alive")]
    return "\r\n".join([first, *keep, "Connection: close", "", ""]).encode("latin-1") + body


async def discard(r: asyncio.StreamReader, w: asyncio.StreamWriter) -> None:
    """Ignore anything after the one allowed request; hang up on the board when the phone leaves."""
    try:
        while await r.read(65536):
            pass
    except (ConnectionError, OSError):
        pass
    w.close()


async def pipe(r: asyncio.StreamReader, w: asyncio.StreamWriter) -> None:
    try:
        while True:
            data = await r.read(65536)
            if not data:
                break
            w.write(data)
            await w.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        try:
            w.close()
        except Exception:                               # noqa: BLE001
            pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", default="192.168.50.20")
    ap.add_argument("--board-port", type=int, default=8080)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--wifi", action="store_true",
                    help="also serve phones on the laptop's Wi-Fi (listen on all interfaces + discovery beacon)")
    a = ap.parse_args()
    host = "0.0.0.0" if a.wifi else "127.0.0.1"
    stats = {"conns": 0, "fail": 0}

    async def handle(cr: asyncio.StreamReader, cw: asyncio.StreamWriter) -> None:
        local = (cw.get_extra_info("peername") or ("?",))[0] == "127.0.0.1"
        request = b""
        if not local:
            try:
                request = await phone_request(cr)
            except (asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, ValueError, OSError):
                request = None
            if request is None:
                cw.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                cw.close()
                return
        try:
            br, bw = await asyncio.wait_for(asyncio.open_connection(a.board, a.board_port), 3)
        except Exception as exc:                        # noqa: BLE001
            stats["fail"] += 1
            print(f"{time.strftime('%H:%M:%S')} board {a.board}:{a.board_port} not reachable: {exc}", flush=True)
            cw.close()
            return
        stats["conns"] += 1
        for s in (cw.get_extra_info("socket"), bw.get_extra_info("socket")):
            try:
                import socket
                s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # alarms must not wait for Nagle
            except Exception:                           # noqa: BLE001
                pass
        if local:
            await asyncio.gather(pipe(cr, bw), pipe(br, cw))
        else:
            bw.write(request)
            await asyncio.gather(discard(cr, bw), pipe(br, cw))

    async def run() -> None:
        srv = await asyncio.start_server(handle, host, a.port)
        print(f"TwinProof link: http://127.0.0.1:{a.port}  ->  http://{a.board}:{a.board_port}   (close this window to stop)",
              flush=True)
        if a.wifi:
            threading.Thread(target=beacon, args=(a.board, a.board_port, a.port, threading.Event()),
                             daemon=True, name="beacon").start()
        async with srv:
            await srv.serve_forever()

    try:
        asyncio.run(run())
    except OSError as exc:
        print(f"cannot listen on {host}:{a.port}: {exc}")
        return 1
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
