"""Lab control and scenario runner.

The scenario controller drives the *test infrastructure* (Raspberry Pi lab agents running hostapd, or
the simulated RF environment) and keeps the ground-truth labels of what it switched on.  It never tells
the detection engine what is malicious: it only watches the engine's verdicts and scores them against
the ground truth.  Each run is stored with measured timestamps; the Validation page aggregates them.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Optional

from .jobs import Job, StepError
from .models import new_id

SCENARIOS = [
    {"id": "A", "title": "Normal network", "short": "Trusted AP only",
     "setup": "Pi 1, the real college Wi-Fi, broadcasting TwinProof_Lab_Ent (WPA2-Enterprise, channel 1). GREEN.",
     "expect": "Trusted AP NORMAL. No alerts.", "ground_truth": {"trusted": "NORMAL"}, "physical": True},
    {"id": "B", "title": "Duplicate SSID", "short": "Impostor copies name + security",
     "setup": "Pi 4, the lazy attacker, copies the SSID and security with its own BSSID and a rogue RADIUS certificate (no canary step). BLUE.",
     "expect": "Impostor SUSPICIOUS within seconds: unregistered BSSID, fingerprint and RF position differ.",
     "ground_truth": {"trusted": "NORMAL", "twin": "SUSPICIOUS+"}, "physical": True, "profile": "twin-ent", "attacker": "blue",
     "canary": False},
    {"id": "C", "title": "Security downgrade", "short": "Impostor advertises an OPEN network",
     "setup": "Pi 4, the lazy attacker, broadcasts TwinProof_Lab_Ent as an open network (no password). BLUE.",
     "expect": "SUSPICIOUS with a security-downgrade finding. The canary reports 'not applicable': an open AP has no identity to verify.",
     "ground_truth": {"trusted": "NORMAL", "twin": "SUSPICIOUS+"}, "physical": True, "profile": "twin-open", "attacker": "blue"},
    {"id": "D", "title": "Enterprise certificate check", "short": "Canary proves the RADIUS cert is not ours",
     "setup": "Pi 2, the clever attacker: same name and security, certificate names copied but a different key. The canary on wlan0 checks it. BLUE, then RED.",
     "expect": "SUSPICIOUS → canary: certificate hash ≠ pinned lab cert → CONFIRMED EVIL TWIN.",
     "ground_truth": {"trusted": "NORMAL", "twin": "CONFIRMED_EVIL_TWIN"}, "physical": True, "profile": "twin-ent", "attacker": "red"},
    {"id": "E", "title": "Two legitimate APs", "short": "Same SSID, both approved",
     "setup": "Pi 3, a second real access point with the same name, joins on channel 6 and is registered in the baseline (as IT would). GREEN.",
     "expect": "Both NORMAL. A shared SSID alone never raises an alert.",
     "ground_truth": {"trusted": "NORMAL", "trusted2": "NORMAL"}, "physical": True},
    {"id": "F", "title": "Cloned BSSID", "short": "Impostor copies the trusted BSSID too",
     "setup": "Pi 2, the perfect copy: sets its MAC to Pi 1's BSSID on the same channel. Caught by two clocks. BLUE, then RED.",
     "expect": "Identity fields are identical, so TwinProof relies on physics: two TSF clocks, two sequence counters, "
               "doubled beacon rate, clock skew → CONFIRMED (physical proof).",
     "ground_truth": {"trusted+twin": "CONFIRMED_EVIL_TWIN"}, "physical": True, "profile": "twin-clone", "attacker": "red"},
    {"id": "H", "title": "Cloned BSSID, other channel", "short": "Copies the trusted BSSID on channel 6",
     "setup": "Pi 2, the clever attacker, sets its MAC to Pi 1's BSSID but broadcasts on channel 6 (team scenario D1). BLUE, then RED.",
     "expect": "SUSPICIOUS within seconds: one BSSID announces channels 1 and 6 at the same time (the channel-1 and channel-6 "
               "sensors each hear one of them). CONFIRMED once two TSF clocks are proven.",
     "ground_truth": {"trusted+twin": "SUSPICIOUS+"}, "physical": True, "profile": "twin-clone-ch6", "attacker": "red"},
    {"id": "I", "title": "WPA2-Personal impostor", "short": "Same name, switched to a shared password",
     "setup": "Pi 4, the lazy attacker, broadcasts TwinProof_Lab_Ent with WPA2-Personal and its own passphrase (team scenario B). BLUE.",
     "expect": "SUSPICIOUS: the network is Enterprise, the impostor advertises Personal (a different trust model). "
               "The canary does not run a PSK handshake (it would expose handshake material).",
     "ground_truth": {"trusted": "NORMAL", "twin": "SUSPICIOUS+"}, "physical": True, "profile": "twin-psk", "attacker": "blue"},
    {"id": "G", "title": "Deauthentication flood", "short": "Simulation only",
     "setup": "Simulated forged deauthentication frames naming Pi 1's BSSID. Never run on real hardware (lab safety rule).",
     "expect": "Deauth flood evidence on the trusted BSSID; SUSPICIOUS.", "ground_truth": {"trusted": "SUSPICIOUS+"},
     "physical": False},
]


class LabControl:
    """Talks to the Raspberry Pi lab agents.  A role may list several Pis ("agents"): the first that
    answers is used, and if it cannot start a profile the next one takes over (the Pi 4 is the hot
    spare impostor).  Attack profiles are the exception: each runs only on its own attacker Pi (lab
    profiles.yaml "attackers": Pi 2 red, Pi 4 blue) and never fails over.  Stopping a role stops it on
    every Pi, so nothing keeps broadcasting."""

    def __init__(self, engine, lab: dict, token: str, timeout: float):
        self.engine = engine
        self.lab = lab
        self.token = token
        self.timeout = timeout
        self.active: dict[str, int] = {}

    @property
    def roles(self) -> dict:
        return self.lab.get("roles", {})

    def agents(self, role: str) -> list[str]:
        r = self.roles[role]
        lst = r.get("agents") or ([r["agent"]] if r.get("agent") else [])
        return [str(u).rstrip("/") for u in lst]

    def _order(self, role: str) -> list[str]:
        lst = self.agents(role)
        i = self.active.get(role, 0) % max(1, len(lst))
        return lst[i:] + lst[:i]

    def _http_url(self, role: str, url: str, method: str, path: str, body: Optional[dict] = None,
                  timeout: Optional[float] = None) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url + path, data=data, method=method,
                                     headers={"Content-Type": "application/json", "X-Lab-Token": self.token})
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as exc:
            raise StepError("agent_error", f"{self.roles[role]['title']} agent at {url}: HTTP {exc.code} "
                                           f"{exc.read()[:300].decode(errors='replace')}")
        except Exception as exc:
            raise StepError("agent_unreachable", f"{self.roles[role]['title']} agent at {url} is not reachable: {exc}",
                            "Check the Pi is powered, on the lab Ethernet switch, and running twinproof-lab-agent.")

    def _http(self, role: str, method: str, path: str, body: Optional[dict] = None) -> dict:
        """GET-style call on the first agent of the role that answers."""
        first: Optional[StepError] = None
        for url in self._order(role):
            try:
                out = self._http_url(role, url, method, path, body)
                self.active[role] = self.agents(role).index(url)
                return out
            except StepError as exc:
                if exc.code != "agent_unreachable":
                    raise
                first = first or exc
        raise first or StepError("no_agent", f"No agent configured for {role}")

    def attacker(self, profile: Optional[str], override: Optional[str] = None) -> Optional[tuple[str, dict]]:
        """(colour, {pi, name, title}) of the attacker Pi that plays this profile, or None for non-attack profiles."""
        if not profile:
            return None
        key = override or self.lab.get("profiles", {}).get(profile, {}).get("attacker")
        atk = self.lab.get("attackers", {}).get(key or "")
        return (key, atk) if atk else None

    def set_profile(self, role: str, profile: Optional[str], attacker: Optional[str] = None) -> dict:
        if self.engine.mode == "simulated":
            if not self.engine.sim:
                raise StepError("no_sim", "Simulated RF environment is not running.")
            r = self.engine.sim.set_profile(role, profile)
            who = self.attacker(profile, attacker)
            if who and isinstance(r, dict):
                r = dict(r, attacker=who[0], pi_name=who[1].get("name"))
            return r
        who = self.attacker(profile, attacker)
        if who:
            return self._start_on_attacker(role, profile, who)
        if profile is None:
            res, ok = None, False
            urls = self.agents(role)

            def stop_one(url):
                try:
                    return url, self._http_url(role, url, "POST", "/stop", {}, timeout=min(self.timeout, 6))
                except StepError:
                    return url, None
            with ThreadPoolExecutor(max_workers=max(1, len(urls))) as ex:   # stop on every Pi of the role, at once
                got = dict(ex.map(stop_one, urls))
            for url in urls:
                r = got.get(url)
                if r is not None:
                    ok = True
                    if url == self._order(role)[0] or res is None:
                        res = r
            if not ok:
                raise StepError("agent_unreachable", f"No {self.roles[role]['title']} agent answered.",
                                "Check the Pis are powered and on the lab switch.")
            return res or {}
        body = {"profile": profile}
        mac = str(self.lab["profiles"].get(profile, {}).get("mac", "native"))
        if mac.startswith("clone:"):
            src = self._http(mac.split(":", 1)[1], "GET", "/status")
            if not src.get("bssid"):
                raise StepError("clone_source_off", f"Cannot clone: {mac.split(':', 1)[1]} AP is not broadcasting.")
            body["mac"] = src["bssid"]
        errors = []
        order = self._order(role)
        home = str(self.lab["profiles"].get(profile, {}).get("pi") or "").rstrip("/")
        if home in order:                               # this profile has its own Pi; the others are its spares
            order = [home] + [u for u in order if u != home]
        for url in order[1:]:                           # one AP per role: the role's other Pis go quiet first
            try:
                self._http_url(role, url, "POST", "/stop", {}, timeout=2)
            except StepError:
                pass
        for url in order:
            try:
                r = self._http_url(role, url, "POST", "/profile", body, timeout=max(self.timeout, 20))
                if url != home:
                    self.active[role] = self.agents(role).index(url)
                if errors:
                    r["failover"] = errors
                    self.engine.bus.publish("lab_failover", mode=self.engine.mode, severity="medium",
                                            message=f"{self.roles[role]['title']}: switched to the spare Pi at {url}",
                                            errors=errors)
                return r
            except StepError as exc:
                errors.append(exc.message)
                try:
                    self._http_url(role, url, "POST", "/stop", {}, timeout=4)     # never leave a half-started AP
                except StepError:
                    pass
        if all("not reachable" in e for e in errors):
            raise StepError("agent_unreachable", " | ".join(errors)[:600],
                            "Check the Pi is powered, its Ethernet cable is in the switch, and twinproof-lab-agent is running.")
        raise StepError("agent_error", " | ".join(errors)[:600],
                        "Run the self-test on that Pi: sudo python3 /opt/twinproof-lab/twinproof_lab_agent.py --selftest")

    def _start_on_attacker(self, role: str, profile: str, who: tuple[str, dict]) -> dict:
        """Start an attack on its own Pi only.  No spare: Pi 2 plays only red attacks, Pi 4 only blue ones."""
        colour, atk = who
        url = str(atk["pi"]).rstrip("/")
        body: dict = {"profile": profile}
        mac = str(self.lab["profiles"].get(profile, {}).get("mac", "native"))
        if mac.startswith("clone:"):
            src = self._http(mac.split(":", 1)[1], "GET", "/status")
            if not src.get("bssid"):
                raise StepError("clone_source_off", f"Cannot clone: {mac.split(':', 1)[1]} AP is not broadcasting.")
            body["mac"] = src["bssid"]
        for other in self.agents(role):                 # one attacker on air at a time
            if other != url:
                try:
                    self._http_url(role, other, "POST", "/stop", {}, timeout=2)
                except StepError:
                    pass
        try:
            r = self._http_url(role, url, "POST", "/profile", body, timeout=max(self.timeout, 20))
        except StepError as exc:
            try:
                self._http_url(role, url, "POST", "/stop", {}, timeout=4)     # never leave a half-started AP
            except StepError:
                pass
            ip = url.split("//")[-1].split(":")[0]
            if exc.code == "agent_unreachable":
                raise StepError("attacker_off", f"{atk.get('title', atk.get('name'))} is off or not reachable, so this scene cannot run. "
                                                f"It never moves to another Pi: Pi 2 plays only red attacks, Pi 4 only blue ones.",
                                f"Switch on {atk.get('name')} ({ip}), check its Ethernet cable, then run the scene again.")
            raise
        if url in self.agents(role):
            self.active[role] = self.agents(role).index(url)
        return dict(r, attacker=colour, pi_name=atk.get("name"))

    def status(self) -> dict:
        if self.engine.mode == "simulated":
            st = self.engine.sim.status() if self.engine.sim else {}
            return {r: dict(st.get(r, {"running": False}), title=v["title"], hardware="simulated", reachable=True)
                    for r, v in self.roles.items()}
        out = {}
        jobs = [(r, url) for r in self.roles for url in self._order(r)]

        def one(job):
            r, url = job
            try:
                s = self._http_url(r, url, "GET", "/status", timeout=1.5)
                s["reachable"] = True
            except StepError as exc:
                s = {"reachable": False, "error": exc.message, "running": False}
            s["agent"] = url
            return job, s
        with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
            got = dict(ex.map(one, jobs))
        for r, v in self.roles.items():
            pis = []
            chosen = None
            for url in self._order(r):
                s = got[(r, url)]
                pis.append(s)
                if chosen is None and s["reachable"]:
                    chosen = s
            running = [p for p in pis if p.get("running")]
            if running:
                s = dict(running[0])
            elif chosen:
                s = dict(chosen)
            else:
                s = dict(pis[0]) if pis else {"reachable": False, "running": False}
            s["title"], s["hardware"] = v["title"], v.get("hardware")
            s["pis"] = [{"agent": p["agent"], "reachable": p["reachable"], "running": bool(p.get("running")),
                         "profile": p.get("profile"), "error": p.get("error")} for p in pis]
            out[r] = s
        return out

    def truth(self) -> dict[str, dict]:
        """bssid -> {role, label} for every running lab AP (ground truth; evaluation only)."""
        out = {}
        for role, s in self.status().items():
            if s.get("running") and s.get("bssid"):
                prof = self.lab["profiles"].get(s.get("profile") or "", {})
                out.setdefault(s["bssid"].lower(), []).append({"role": role, "label": prof.get("label", "unknown"),
                                                               "profile": s.get("profile")})
        return out

    def reset(self, job: Optional[Job] = None) -> dict:
        res = {}
        self.engine.hold_auto_verify = None                 # automatic canary back on for the next scene
        if self.engine.sim:
            self.engine.sim.deauth_until = 0.0              # stop any simulated deauth flood
        live = self.engine.mode == "live"
        # What is on air now: one status round to every Pi at once (1.5 s timeout each).
        before = self.status() if live else {}
        roles = [r for r in ("twin", "trusted2") if r in self.roles]

        def stop_role(role):
            try:
                return role, self.set_profile(role, None)
            except StepError as exc:
                return role, {"error": exc.message}
        with ThreadPoolExecutor(max_workers=max(1, len(roles))) as ex:     # attackers and Pi 3 off, at once
            res.update(dict(ex.map(stop_role, roles)))
        # Let in-flight beacons of stopped APs drain, but only if something was actually broadcasting.
        # A Pi that did not answer the status check may still be on air (the board's Ethernet drops packets).
        pis = [p for r in roles for p in (before.get(r, {}).get("pis") or [{"running": True}])]
        was_on = not live or any(p.get("running") or not p.get("reachable", True) for p in pis)
        if was_on:
            time.sleep(3.0 if live else 0.5)
        # Pi 1 already broadcasting the real network with its own address: leave it on air (a restart of
        # hostapd costs several seconds and takes the real network off the air for nothing).
        t = before.get("trusted", {})
        if live and t.get("running") and t.get("profile") == "trusted-ent" and t.get("bssid") \
                and t.get("bssid") == t.get("native_mac"):
            res["trusted"] = t
        else:
            res["trusted"] = self.set_profile("trusted", "trusted-ent")
        self.engine.purge_state("Lab reset")
        return res


# ====================================================================== runner
class ScenarioRunner:
    def __init__(self, engine, lab: LabControl):
        self.engine = engine
        self.lab = lab

    def _wait(self, job: Job, stage: str, pred: Callable[[], Optional[str]], timeout: float, waiting: str) -> Optional[str]:
        t_end = time.time() + timeout
        last = 0.0
        while time.time() < t_end:
            r = pred()
            if r:
                return r
            if time.time() - last > 2:
                job.emit(stage, "progress", f"{waiting}, {t_end - time.time():.0f} s left")
                last = time.time()
            job.sleep(0.25)
        return None

    def _verdict(self, bssid: str) -> str:
        a = self.engine.assess.get(bssid)
        return a.verdict if a else "UNSEEN"

    def _ensure_baseline(self, job: Job, roles: list[str]) -> None:
        st = self.lab.status()
        need = [st[r]["bssid"].lower() for r in roles if st.get(r, {}).get("bssid")]
        net = next(iter(self.engine.networks.values()))
        missing = [b for b in need if b not in net.approved]
        if not missing:
            job.emit("baseline", "done", f"Baseline already contains {', '.join(need)}")
            return
        job.emit("baseline", "start", f"Registering trusted AP(s) {', '.join(missing)} — observing them first")
        ok = self._wait(job, "baseline", lambda: "ok" if all(b in self.engine.aps and self.engine.aps[b].beacons >= 20 for b in missing) else None,
                        60, "waiting for beacons from the trusted AP(s)")
        if not ok:
            raise StepError("trusted_not_heard", "The trusted AP was not heard.",
                            "Check that Trusted AP 1 is powered and broadcasting, and the AWUS1900 capture is running (Hardware page).")
        self.engine.learn_core(job, 20, True, missing, stage_prefix="baseline-")
        titles = {st[r]["bssid"].lower(): self.lab.roles[r]["title"] for r in roles if st.get(r, {}).get("bssid")}
        for b in missing:
            if b in net.approved:
                net.approved[b]["label"] = titles.get(b, net.approved[b]["label"])
        self.engine._save_baseline()
        job.emit("baseline", "done", f"Baseline: {len(net.approved)} approved BSSID(s)")

    def _check_pis(self, sc: dict) -> None:
        """Refuse to start when a Pi the scene needs is off: Pi 1 always, Pi 3 for E, the scene's own attacker Pi."""
        if self.engine.mode == "simulated":
            return
        need: list[tuple[str, str, str]] = [("trusted", self.lab.agents("trusted")[0], "Pi 1 (real network)")]
        if sc["id"] == "E" and "trusted2" in self.lab.roles:
            need.append(("trusted2", self.lab.agents("trusted2")[0], "Pi 3 (second real network)"))
        who = self.lab.attacker(sc.get("profile"), sc.get("attacker"))
        if who:
            need.append(("twin", str(who[1]["pi"]).rstrip("/"), who[1].get("title", who[1].get("name", "attacker Pi"))))
        def is_off(item) -> Optional[str]:
            role, url, name = item
            for attempt in range(3):                    # the board's Ethernet drops packets: one slow answer is not "off"
                try:
                    self.lab._http_url(role, url, "GET", "/status", timeout=4)
                    return None
                except StepError as exc:
                    if exc.code != "agent_unreachable":  # it answered (e.g. an HTTP error): it is on
                        return None
            return f"{name} at {url.split('//')[-1].split(':')[0]}"
        with ThreadPoolExecutor(max_workers=max(1, len(need))) as ex:      # every Pi at once
            off = [o for o in ex.map(is_off, need) if o]
        if off:
            raise StepError("pi_off", f"Scenario {sc['id']} cannot run: {', '.join(off)} is off or not reachable. "
                                      f"It never uses another Pi in its place.",
                            "Switch that Pi on, check its Ethernet cable, wait about a minute, then run the scene again.")

    def run(self, sid: str) -> Job:
        sc = next((s for s in SCENARIOS if s["id"] == sid), None)
        if not sc:
            raise StepError("unknown_scenario", f"scenario {sid} not found")
        if not sc["physical"] and self.engine.mode != "simulated":
            raise StepError("simulation_only", f"Scenario {sid} runs only in the simulated source (lab safety rule).",
                            "Switch the source to Simulated on the Demo page.")
        return self.engine.jobs.submit("scenario", f"Scenario {sid}, {sc['title']}", lambda job: self._run(job, sc))

    def _run(self, job: Job, sc: dict) -> dict:
        e = self.engine
        run = {"id": new_id("RUN"), "scenario": sc["id"], "title": sc["title"], "mode": e.mode, "started": time.time(),
               "steps": [], "truth": {}, "outcome": {}, "latency": {}, "alarms_on_trusted": 0, "pass": None, "notes": []}
        sid = sc["id"]
        stages = [("prepare", "Prepare the lab (trusted AP on, impostor off)"), ("baseline", "Trusted baseline present")]
        same_bssid = sid in ("F", "H")
        if sid in ("B", "C", "D", "F", "H", "I"):
            stages += [("inject", f"Switch on impostor profile '{sc['profile']}'"), ("observe", "First beacon from the impostor"),
                       ("detect", "Detection verdict")]
            if sid == "D":
                stages += [("verify", "Canary verification on wlan0"), ("confirm", "Confirmed verdict")]
            if sc.get("canary") is False:
                stages += [("hold", "Stays SUSPICIOUS (blue) for 15 s")]
            if sid in ("F", "H"):
                stages += [("confirm", "Physical-layer confirmation")]
        elif sid == "E":
            stages += [("inject", "Switch on Pi 3 (second real AP)"), ("register", "Register Pi 3 in the baseline"), ("watch", "Watch 20 s for false alarms")]
        elif sid == "G":
            stages += [("inject", "Start simulated deauthentication flood"), ("detect", "Detection verdict")]
        else:
            stages += [("watch", "Watch 20 s for false alarms")]
        stages += [("score", "Score against ground truth")]
        job.plan(stages)
        e.bus.publish("scenario_started", mode=e.mode, message=f"Scenario {sid}: {sc['title']}", scenario=sid, job_id=job.id)

        # ---------------- prepare: every Pi this scene needs must be on (no spares)
        job.emit("prepare", "start", "Checking this scene's Pis are on")
        self._check_pis(sc)
        job.emit("prepare", "progress", "Resetting the lab")
        res = self.lab.reset(job)
        trusted_bssid = (res["trusted"].get("bssid") or "").lower()
        # go as soon as the real network is heard again after the reset (it usually never left the air)
        self._wait(job, "prepare", lambda: "ok" if trusted_bssid in e.aps else None, 6, "listening for the real network")
        job.emit("prepare", "done", f"Pi 1 (real network) on ({res['trusted'].get('bssid', '?')}); attackers and Pi 3 off")
        # ---------------- baseline
        self._ensure_baseline(job, ["trusted"])
        net = next(iter(e.networks.values()))
        approved_before = set(net.approved)
        seq0 = e.bus.seq
        t_inject = None
        twin_bssid = None

        if sid in ("B", "C", "D", "F", "H", "I"):
            prof = sc["profile"]
            if sc.get("canary") is False:
                e.hold_auto_verify = f"Scenario {sid}"      # no canary step in this scene: keep it blue
            job.emit("inject", "start", f"Starting {prof}")
            r = self.lab.set_profile("twin", prof, sc.get("attacker"))
            t_inject = time.time()
            twin_bssid = (r.get("bssid") or "").lower()
            job.emit("inject", "done", f"{r.get('pi_name') or 'Attacker Pi'} up: BSSID {twin_bssid} ch {r.get('channel')}")
            run["truth"] = {trusted_bssid: "trusted"} if not same_bssid else {}
            if not same_bssid:
                run["truth"][twin_bssid] = "evil_twin"
            else:
                run["truth"][twin_bssid] = "trusted+evil_twin (same BSSID)"
            if not same_bssid:
                got = self._wait(job, "observe", lambda: "ok" if twin_bssid in e.aps else None, 45, "listening for the impostor")
                if not got:
                    raise StepError("twin_not_heard", "The impostor AP was not heard within 45 s.",
                                    "Check its agent status and channel; the AWUS1900 hops channels 1 and 6.")
                run["latency"]["first_observed"] = e.aps[twin_bssid].first_seen
                job.emit("observe", "done", f"First beacon {e.aps[twin_bssid].first_seen - t_inject:.1f} s after switch-on "
                                            f"(includes hostapd start-up)")
            else:
                job.emit("observe", "done", "Same BSSID as the trusted AP: its beacons merge into the trusted AP's record")
            target = twin_bssid
            want = "SUSPICIOUS"
            got = self._wait(job, "detect", lambda: self._verdict(target) if self._verdict(target) in ("SUSPICIOUS", "CONFIRMED_EVIL_TWIN") else None,
                             90 if same_bssid else 60, "waiting for a verdict")
            if not got:
                run["outcome"][target] = self._verdict(target)
                job.emit("detect", "error", f"No alert within the time limit (verdict {self._verdict(target)})")
            else:
                inc = e.incidents.get(e.by_bssid.get(target, ""), {})
                run["latency"]["suspicious"] = inc.get("latency", {}).get("SUSPICIOUS") or time.time()
                a = e.assess[target]
                job.emit("detect", "done", f"{got.replace('_', ' ')}, {a.strength}, " +
                         ", ".join(ev.code for ev in a.evidence[:5]))
            if sid == "D":
                job.emit("verify", "start", "Running the canary against the suspect")

                def canary_result():
                    # Only a check of THIS impostor started after switch-on counts. wlan0 does one check at a
                    # time and request() hands back whatever is running (e.g. an auto-check of the trusted AP
                    # right after a reset), so keep asking until the impostor's own check has started.
                    rec = e.canary.latest.get(target) or {}
                    fresh = (rec.get("started") or rec.get("queued") or time.time()) >= t_inject - 1
                    if rec and fresh and rec.get("status") in ("queued", "running"):
                        return None
                    if rec and fresh and rec.get("status") == "done":
                        return rec.get("result")
                    if not e.canary.busy:
                        try:
                            e.verify(target, trigger="scenario")
                        except StepError:
                            pass
                    return None
                v = self._wait(job, "verify", canary_result, 120, "canary running (waits if wlan0 is busy)")
                rec = e.canary.latest.get(target) or {}
                if v:
                    run["latency"]["verify_start"], run["latency"]["verify_end"] = rec.get("started"), rec.get("finished")
                    job.emit("verify", "done", f"{v}: {rec.get('summary', '')[:160]}")
                else:
                    job.emit("verify", "error", "No canary result in 60 s")
                got = self._wait(job, "confirm", lambda: "ok" if self._verdict(target) == "CONFIRMED_EVIL_TWIN" else None, 15, "waiting for confirmation")
                if got:
                    run["latency"]["confirmed"] = e.incidents.get(e.by_bssid.get(target, ""), {}).get("latency", {}).get("CONFIRMED_EVIL_TWIN") or time.time()
                    job.emit("confirm", "done", "CONFIRMED EVIL TWIN")
                else:
                    job.emit("confirm", "error", f"Not confirmed (verdict {self._verdict(target)})")
            if same_bssid:
                got = self._wait(job, "confirm", lambda: "ok" if self._verdict(target) == "CONFIRMED_EVIL_TWIN" else None, 60,
                                 "accumulating TSF tracks / clock skew")
                if got:
                    run["latency"]["confirmed"] = time.time()
                    job.emit("confirm", "done", "CONFIRMED, two independent clocks behind one BSSID")
                elif sid == "H" and self._verdict(target) == "SUSPICIOUS":
                    job.emit("confirm", "done", "SUSPICIOUS (one BSSID on two channels); two clocks not proven in 60 s")
                else:
                    job.emit("confirm", "error", f"Not confirmed (verdict {self._verdict(target)})")
            if sc.get("canary") is False and got:
                for s in range(15):
                    job.sleep(1.0)
                    if self._verdict(target) != "SUSPICIOUS":
                        break
                v = self._verdict(target)
                job.emit("hold", "done" if v == "SUSPICIOUS" else "error",
                         "Still SUSPICIOUS after 15 s, no canary run" if v == "SUSPICIOUS" else f"Changed to {v}")
            run["outcome"][target] = self._verdict(target)
            if not same_bssid:
                run["outcome"][trusted_bssid] = self._verdict(trusted_bssid)
        elif sid == "E":
            job.emit("inject", "start", "Starting trusted2-ent")
            r = self.lab.set_profile("trusted2", "trusted2-ent")
            t2 = (r.get("bssid") or "").lower()
            job.emit("inject", "done", f"Pi 3 up: {t2} ch {r.get('channel')}")
            run["truth"] = {trusted_bssid: "trusted", t2: "trusted"}
            job.emit("register", "start", "Registering AP 2 (IT adds a new access point)")
            self._ensure_baseline(job, ["trusted", "trusted2"])
            job.emit("register", "done", "AP 2 approved")
            seq0 = e.bus.seq
            for s in range(20):
                job.sleep(1.0)
                if s % 4 == 0:
                    job.emit("watch", "progress", f"{20 - s} s left, AP1 {self._verdict(trusted_bssid)}, AP2 {self._verdict(t2)}")
            run["outcome"] = {trusted_bssid: self._verdict(trusted_bssid), t2: self._verdict(t2)}
            job.emit("watch", "done", f"AP1 {run['outcome'][trusted_bssid]}, AP2 {run['outcome'][t2]}")
        elif sid == "G":
            run["truth"] = {trusted_bssid: "trusted (attacked)"}
            job.emit("inject", "start", "Simulated forged deauthentication frames")
            e.sim.start_deauth("trusted", 20)
            t_inject = time.time()
            job.emit("inject", "done", "Flood running for 20 s (simulated)")
            got = self._wait(job, "detect", lambda: "ok" if any(ev.code == "DEAUTH_FLOOD" for ev in (e.assess.get(trusted_bssid).evidence if e.assess.get(trusted_bssid) else [])) else None, 30, "counting deauth frames")
            run["outcome"][trusted_bssid] = self._verdict(trusted_bssid)
            e.sim.deauth_until = 0.0
            if got:
                run["latency"]["suspicious"] = time.time()
                job.emit("detect", "done", "DEAUTH_FLOOD evidence on the trusted BSSID (flood stopped)")
            else:
                job.emit("detect", "error", "No deauth evidence")
        else:
            run["truth"] = {trusted_bssid: "trusted"}
            for s in range(20):
                job.sleep(1.0)
                if s % 4 == 0:
                    job.emit("watch", "progress", f"{20 - s} s left, trusted AP {self._verdict(trusted_bssid)}")
            run["outcome"] = {trusted_bssid: self._verdict(trusted_bssid)}
            job.emit("watch", "done", f"Trusted AP {run['outcome'][trusted_bssid]}")

        # ---------------- score
        alarms = [ev for ev in e.bus.since(seq0) if ev["event_type"] == "alarm"]
        trusted_set = {b for b, lab in run["truth"].items() if lab == "trusted"}
        run["alarms_on_trusted"] = sum(1 for ev in alarms if ev["bssid"] in trusted_set)
        run["alarms"] = [{"bssid": ev["bssid"], "verdict": ev["verdict"], "t": ev["t"]} for ev in alarms]
        if t_inject:
            run["latency"]["inject"] = t_inject
        L = run["latency"]
        if L.get("first_observed") and L.get("suspicious"):
            L["detect_from_first_beacon_s"] = round(L["suspicious"] - L["first_observed"], 2)
        if t_inject and L.get("suspicious"):
            L["detect_from_switch_on_s"] = round(L["suspicious"] - t_inject, 2)
        if L.get("verify_start") and L.get("verify_end"):
            L["verify_duration_s"] = round(L["verify_end"] - L["verify_start"], 2)
        if L.get("suspicious") and L.get("confirmed"):
            L["confirm_after_suspicious_s"] = round(L["confirmed"] - L["suspicious"], 2)
        exp = {"A": lambda o: all(v == "NORMAL" for v in o.values()),
               "B": lambda o: o.get(twin_bssid) == "SUSPICIOUS" and o.get(trusted_bssid) == "NORMAL",
               "C": lambda o: o.get(twin_bssid) in ("SUSPICIOUS", "CONFIRMED_EVIL_TWIN") and o.get(trusted_bssid) == "NORMAL",
               "D": lambda o: o.get(twin_bssid) == "CONFIRMED_EVIL_TWIN" and o.get(trusted_bssid) == "NORMAL",
               "E": lambda o: all(v == "NORMAL" for v in o.values()),
               "F": lambda o: o.get(twin_bssid) == "CONFIRMED_EVIL_TWIN",
               "H": lambda o: o.get(twin_bssid) in ("SUSPICIOUS", "CONFIRMED_EVIL_TWIN"),
               "I": lambda o: o.get(twin_bssid) in ("SUSPICIOUS", "CONFIRMED_EVIL_TWIN") and o.get(trusted_bssid) == "NORMAL",
               "G": lambda o: any(v in ("SUSPICIOUS", "CONFIRMED_EVIL_TWIN") for v in o.values())}[sid]
        run["pass"] = bool(exp(run["outcome"])) and (run["alarms_on_trusted"] == 0 or sid in ("F", "G", "H"))
        run["finished"] = time.time()
        run["duration_s"] = round(run["finished"] - run["started"], 1)
        e.store.save_run(run)
        job.emit("score", "done" if run["pass"] else "error",
                 f"{'PASS' if run['pass'] else 'FAIL'}, outcome " + ", ".join(f"{b[-8:]}={v}" for b, v in run["outcome"].items())
                 + f", alarms on trusted APs: {run['alarms_on_trusted']}")
        e.bus.publish("scenario_finished", mode=e.mode, message=f"Scenario {sid} {'passed' if run['pass'] else 'failed'}",
                      scenario=sid, run_id=run["id"], passed=run["pass"])
        return run


def metrics(runs: list[dict]) -> dict:
    """Aggregate measured results, separately per mode.  Nothing here is a target or an estimate."""
    out = {}
    for mode in ("live", "simulated"):
        rs = [r for r in runs if r["mode"] == mode]
        attack = [r for r in rs if r["scenario"] in ("B", "C", "D", "F", "H", "I")]
        benign = [r for r in rs if r["scenario"] in ("A", "E")]
        det = [r for r in attack if any(v in ("SUSPICIOUS", "CONFIRMED_EVIL_TWIN") for b, v in r["outcome"].items()
                                        if "evil_twin" in str(r["truth"].get(b, "")))]
        dconf = [r for r in rs if r["scenario"] == "D"]
        lat = [r["latency"]["detect_from_first_beacon_s"] for r in rs if r["latency"].get("detect_from_first_beacon_s") is not None]
        lat_on = [r["latency"]["detect_from_switch_on_s"] for r in rs if r["latency"].get("detect_from_switch_on_s") is not None]
        ver = [r["latency"]["verify_duration_s"] for r in rs if r["latency"].get("verify_duration_s") is not None]
        conf_lat = [r["latency"]["confirm_after_suspicious_s"] for r in rs if r["latency"].get("confirm_after_suspicious_s") is not None]

        def st(v):
            if not v:
                return None
            s = sorted(v)
            return {"n": len(s), "min": round(s[0], 2), "median": round(s[len(s) // 2], 2), "max": round(s[-1], 2),
                    "mean": round(sum(s) / len(s), 2), "values": [round(x, 2) for x in v[-50:]]}
        by = {}
        for r in rs:
            b = by.setdefault(r["scenario"], {"runs": 0, "passed": 0})
            b["runs"] += 1
            b["passed"] += 1 if r["pass"] else 0
        out[mode] = {"runs": len(rs), "attack_runs": len(attack), "detected": len(det),
                     "detection_rate": (len(det) / len(attack)) if attack else None,
                     "benign_runs": len(benign), "false_alarm_runs": sum(1 for r in benign if r["alarms_on_trusted"] > 0),
                     "false_alarms": sum(r["alarms_on_trusted"] for r in benign),
                     "confirmations": sum(1 for r in dconf if any(v == "CONFIRMED_EVIL_TWIN" for v in r["outcome"].values())),
                     "confirm_runs": len(dconf), "detect_latency_s": st(lat), "detect_from_switch_on_s": st(lat_on),
                     "verify_duration_s": st(ver), "confirm_after_suspicious_s": st(conf_lat), "by_scenario": by}
    return out
