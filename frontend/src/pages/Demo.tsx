import { useEffect, useState } from "react";
import { api, fmt, type Mode, type Run, type Scenario } from "../lib/api";
import { useTP } from "../lib/store";
import { ErrorBanner, Lamp, ModeStamp, StageList } from "../components/common";
import { APTable, EventFeed, StatusHero, useIncidents } from "./Ops";
import CanaryLive from "../components/CanaryLive";

// The demo story: one Pi per character, no spares. Pi 1 and Pi 3 are the real networks (green),
// Pi 4 plays only the attacks that stay blue, Pi 2 only the attacks that end red.
const STORY_ORDER = ["A", "E", "C", "D", "F"];
const CAST: Record<string, { pi: string; colour: string; lamp: "green" | "blue" | "red" | "grey" }> = {
  A: { pi: "Pi 1", colour: "GREEN", lamp: "green" },
  E: { pi: "Pi 3", colour: "GREEN", lamp: "green" },
  C: { pi: "Pi 4", colour: "BLUE", lamp: "blue" },
  D: { pi: "Pi 2", colour: "BLUE → RED", lamp: "red" },
  F: { pi: "Pi 2", colour: "BLUE → RED", lamp: "red" },
  B: { pi: "Pi 4", colour: "BLUE", lamp: "blue" },
  H: { pi: "Pi 2", colour: "BLUE → RED", lamp: "red" },
  I: { pi: "Pi 4", colour: "BLUE", lamp: "blue" },
  G: { pi: "simulated", colour: "BLUE", lamp: "grey" },
};
const storyRank = (id: string) => (STORY_ORDER.includes(id) ? STORY_ORDER.indexOf(id) : 100 + id.charCodeAt(0));

function LabPanel() {
  const { config, status } = useTP();
  const [lab, setLab] = useState<Record<string, any> | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<{ message: string; hint?: string } | null>(null);
  const load = () => api.lab().then(setLab).catch(() => setLab(null));
  useEffect(() => { load(); const id = setInterval(load, 5000); return () => clearInterval(id); }, [status?.mode]);
  const profiles: Record<string, any> = config?.lab_profiles ?? {};
  const attackers: Record<string, { pi: string; name: string; title?: string }> = (config as any)?.lab_attackers ?? {};
  const set = async (role: string, p: string | null, attacker?: string) => {
    setBusy(true); setErr(null);
    try { await api.labProfile(role, p, attacker); } catch (e: any) { setErr({ message: e.message, hint: e.hint }); }
    setBusy(false); load();
  };
  // The attacker role is shown as one row per Pi: Pi 2 (red attacks only) and Pi 4 (blue attacks only).
  const attackerRows = (s: Record<string, any>) => Object.entries(attackers).filter(([, atk]) => !!atk?.pi).map(([colour, atk]) => {
    const url = atk.pi.replace(/\/$/, "");
    const p = (s.pis ?? []).find((x: any) => x.agent === url);
    const reachable = p ? p.reachable : s.reachable !== false;
    const running: string | null = p ? (p.running ? p.profile : null)
      : s.running && profiles[s.profile]?.attacker === colour ? s.profile : null;
    const mine = Object.entries(profiles).filter(([k, pr]) => pr.role === "twin" && (pr.attacker === colour || (colour === "blue" && k === "twin-ent")));
    return (
      <div key={colour} className="labrow">
        <Lamp color={!reachable ? "red" : running ? (colour === "red" ? "red" : "blue") : "grey"} pulse={!!running} />
        <div style={{ flex: 1, minWidth: 0 }}>
          <div className="small" style={{ fontWeight: 600 }}>{atk.title ?? atk.name}</div>
          <div className="xs mono mute">{!reachable ? `${atk.name} is off or not reachable: its scenes will not run` : running ? `${running}, ${s.bssid ?? ""}, ch ${s.channel ?? "?"}` : "off"}, {url.split("//")[1]}</div>
        </div>
        <select className="input" disabled={busy || !reachable} value={running ?? ""} onChange={(e) => set("twin", e.target.value || null, colour)}>
          <option value="">off</option>
          {mine.map(([k, pr]) => <option key={k} value={k}>{pr.title ?? k}</option>)}
        </select>
      </div>
    );
  });
  return (
    <div className="panel">
      <div className="panel-head"><h3 className="h3">Test access points</h3><span className="spacer" /><ModeStamp mode={status?.mode} /></div>
      <div className="panel-body stack">
        <ErrorBanner err={err} onClose={() => setErr(null)} />
        {lab ? Object.entries(lab).map(([role, s]) => role === "twin" && Object.keys(attackers).length ? attackerRows(s) : (
          <div key={role} className="labrow">
            <Lamp color={s.reachable === false ? "red" : s.running ? (role === "twin" ? (s.profile === "twin-open" ? "blue" : "red") : "green") : "grey"} pulse={s.running} />
            <div style={{ flex: 1, minWidth: 0 }}>
              <div className="small" style={{ fontWeight: 600 }}>{s.title}</div>
              <div className="xs mono mute">{s.reachable === false ? s.error : s.running ? `${s.profile}, ${s.bssid}, ch ${s.channel}` : "off"}, {s.hardware}</div>
            </div>
            <select className="input" disabled={busy || s.reachable === false} value={s.running ? s.profile ?? "" : ""}
              onChange={(e) => set(role, e.target.value || null)}>
              <option value="">off</option>
              {Object.entries(profiles).filter(([, p]) => p.role === role).map(([k, p]) => <option key={k} value={k}>{p.title ?? k}</option>)}
            </select>
          </div>
        )) : <div className="mute small">Loading lab status…</div>}
        <div className="xs mute">Pi 1 and Pi 3 are the real networks (green). Pi 4 plays only the attacks that stay blue (B, C, I), Pi 2 only the
          attacks that end red (D, F, H). There are no spares: if a Pi is off, its scenes refuse to start and say which Pi to switch on.
          Manual control is for rehearsals: the scenario buttons drive the same Pis and keep ground truth for scoring.</div>
      </div>
    </div>
  );
}

function RunResult({ run }: { run: Run }) {
  const L = run.latency || {};
  return (
    <div className={`banner ${run.pass ? "ok" : "err"}`} style={{ display: "block" }}>
      <div className="row"><b>Scenario {run.scenario}: {run.pass ? "passed" : "failed"}</b><span className="spacer" /><span className="xs mono">{run.mode}, {run.duration_s} s</span></div>
      <div className="small" style={{ marginTop: 6 }}>
        {Object.entries(run.outcome).map(([b, v]) => <div key={b} className="mono xs">{b} → {fmt.verdict(v)} <span className="mute">(truth: {run.truth[b] ?? "-"})</span></div>)}
      </div>
      <div className="row wrap" style={{ marginTop: 8, gap: 6 }}>
        {L.detect_from_first_beacon_s != null && <span className="chip mono">detect {L.detect_from_first_beacon_s}s after first beacon</span>}
        {L.detect_from_switch_on_s != null && <span className="chip mono">{L.detect_from_switch_on_s}s after switch-on</span>}
        {L.verify_duration_s != null && <span className="chip mono">canary {L.verify_duration_s}s</span>}
        {L.confirm_after_suspicious_s != null && <span className="chip mono">confirmed +{L.confirm_after_suspicious_s}s</span>}
        <span className="chip mono">alarms on trusted APs: {run.alarms_on_trusted}</span>
      </div>
    </div>
  );
}

export default function Demo() {
  const { status, aps, job, jobEvents, jobError, clearJobError, runJob } = useTP();
  const incidents = useIncidents();
  const [scen, setScen] = useState<Scenario[]>([]);
  const [lastRun, setLastRun] = useState<Run | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    api.scenarios().then((r) => setScen([...r.scenarios].sort((a, b) => storyRank(a.id) - storyRank(b.id)))).catch(() => {});
  }, []);
  const running = job?.status === "running";
  const mode = status?.mode;

  const run = async (id: string) => {
    setLastRun(null);
    const done = await runJob(() => api.runScenario(id));
    if (done?.result) setLastRun(done.result as Run);
  };
  const switchMode = async (m: Mode) => { setMsg(null); try { await api.setMode(m); } catch (e: any) { setMsg(e.message); } };
  // Reset lab: show that it started, then what it did (it takes a few seconds: Pis off, wait, Pi 1 back on).
  const [reset, setReset] = useState<{ phase: "busy" | "ok" | "warn" | "err"; text: string } | null>(null);
  const resetLab = async () => {
    setReset({ phase: "busy", text: "Resetting the lab: switching off the attacker Pis and Pi 3, then turning Pi 1 (real network) back on…" });
    const t0 = Date.now();
    try {
      const r = await api.labReset();
      const failed = ["twin", "trusted2"].filter((k) => r?.[k]?.error).map((k) => (k === "twin" ? "attacker Pis" : "Pi 3"));
      const secs = ((Date.now() - t0) / 1000).toFixed(1);
      setReset(failed.length
        ? { phase: "warn", text: `Lab reset done in ${secs} s, but the ${failed.join(" and ")} did not answer; check their power and Ethernet. Pi 1 is on, alerts cleared.` }
        : { phase: "ok", text: `Lab reset done in ${secs} s: Pi 1 (real network) on, attackers and Pi 3 off, alerts cleared. Ready for the next scene.` });
    } catch (e: any) {
      setReset({ phase: "err", text: `Lab reset failed: ${e.message}${e.hint ? ` ${e.hint}` : ""}` });
    }
  };
  useEffect(() => {                                     // let a finished message fade after 15 s
    if (!reset || reset.phase === "busy") return;
    const id = setTimeout(() => setReset(null), 15000);
    return () => clearTimeout(id);
  }, [reset]);

  const open = incidents.filter((i) => !i.resolved);
  const stepState = [
    (status?.approved_total ?? 0) > 0 ? "ok" : status?.learning ? "on" : "",
    aps.length ? "ok" : "on",
    open.some((i) => i.verification) ? "ok" : open.length ? "on" : "",
    open.some((i) => i.verdict === "CONFIRMED_EVIL_TWIN") ? "ok" : open.length ? "on" : "",
    open.some((i) => i.ack) ? "ok" : "",
  ];

  return (
    <>
      <section className="pad" style={{ paddingBottom: 18 }}>
        <div className="row wrap" style={{ marginTop: 10, gap: 14, alignItems: "flex-end" }}>
          <h1 className="h1" style={{ margin: 0 }}>Live demonstration</h1>
          <span className="spacer" />
          <div className="seg" role="tablist" aria-label="Data source">
            <button className={mode === "live" ? "on" : ""} disabled={running} onClick={() => switchMode("live")}><Lamp color="blue" />Live hardware</button>
            <button className={mode === "simulated" ? "on" : ""} disabled={running} onClick={() => switchMode("simulated")}><Lamp color="yellow" />Simulated RF</button>
          </div>
        </div>
        {mode === "simulated" && <div className="banner warn" style={{ marginTop: 12 }}><b>Simulated RF environment.</b>&nbsp;Frames and sensor
          summaries are synthesised and pass through the same parser, fingerprints, model and rules. Alerts, MCU, voice and phone are real. Every view is stamped SIMULATED.</div>}
        {msg && <div className="banner err" style={{ marginTop: 12 }}>{msg}</div>}
        <div className="steprail steprail5" style={{ marginTop: 16 }}>
          {[["Learn", "trusted baseline"], ["Watch", "3 receivers"], ["Verify", "canary on wlan0"], ["Respond", "MCU, voice, phone"], ["Explain", "evidence"]].map(([t, s], i) => (
            <div key={t} className={stepState[i]}><span className="n">{i + 1}</span><div><div className="t">{t}</div><div className="s">{s}</div></div></div>
          ))}
        </div>
      </section>

      <section className="band pad" style={{ paddingTop: 22 }}>
        <StatusHero incidents={incidents} />
        <div className="grid" style={{ gridTemplateColumns: "minmax(0, 1.1fr) minmax(0, 1fr)", gap: 16, marginTop: 16 }} id="demo-grid">
          <div className="stack">
            <div className="panel">
              <div className="panel-head"><h3 className="h3">Scenarios</h3><span className="spacer" />
                <span className="xs mono mute">story order: {STORY_ORDER.join(" → ")}, then extras</span></div>
              <div className="panel-body">
                <div className="scen-grid">
                  {scen.map((s) => {
                    const disabled = running || (!s.physical && mode !== "simulated");
                    return (
                      <div key={s.id} className={`scen ${job?.title?.startsWith(`Scenario ${s.id} `) && running ? "on" : ""}`}>
                        <div className="row"><span className="scen-id">{s.id}</span><b className="small" style={{ fontWeight: 620 }}>{s.title}</b>
                          <span className="spacer" />{!s.physical && <span className="chip mono replay" style={{ height: 20 }}>Simulation only</span>}
                          {s.physical && !STORY_ORDER.includes(s.id) && <span className="chip mono" style={{ height: 20 }}>Extra</span>}</div>
                        {CAST[s.id] && <div className="row xs mono" style={{ marginTop: 6, gap: 6 }}><Lamp color={CAST[s.id].lamp} />
                          <b>{CAST[s.id].pi}</b><span className="mute">·</span><span>{CAST[s.id].colour}</span></div>}
                        <div className="xs mute" style={{ marginTop: 6 }}>{s.setup}</div>
                        <div className="xs" style={{ marginTop: 6 }}><b>Expected:</b> {s.expect}</div>
                        <button className={`btn sm ${s.id === "D" || s.id === "F" ? "dark" : ""}`} style={{ marginTop: 10 }} disabled={disabled} onClick={() => run(s.id)}>
                          ▶ Run {s.id}</button>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
            <div className="panel">
              <div className="panel-head"><h3 className="h3">Live RF, protected SSID</h3></div>
              <APTable rows={aps} />
            </div>
          </div>
          <div className="stack">
            <div className="panel">
              <div className="panel-head"><h3 className="h3">{job ? job.title : "No scenario running"}</h3><span className="spacer" />
                {running && <button className="btn sm" onClick={() => api.cancelJob()}>Cancel</button>}</div>
              <div className="panel-body">
                <ErrorBanner err={jobError} onClose={clearJobError} />
                {job ? <StageList events={jobEvents.length ? jobEvents : job.events} /> : <div className="mute small">Pick a scenario. Each one resets the lab to the trusted AP, makes sure the baseline exists, then switches on the test AP and scores the verdict against ground truth.</div>}
                {lastRun && <div style={{ marginTop: 12 }}><RunResult run={lastRun} /></div>}
              </div>
            </div>
            <CanaryLive />
            <div className="panel">
              <div className="panel-head"><h3 className="h3">Controls</h3></div>
              <div className="panel-body">
                <div className="row wrap" style={{ gap: 8 }}>
                  <button className="btn" disabled={running} onClick={() => runJob(() => api.learn(25))}>Learn baseline (25 s)</button>
                  <button className="btn" disabled={running || reset?.phase === "busy"} onClick={resetLab}>
                    {reset?.phase === "busy" ? "⟲ Resetting…" : "⟲ Reset lab"}</button>
                  <button className="btn" onClick={() => api.ackAll("demo console")}>Acknowledge all</button>
                  <button className="btn ghost" onClick={() => api.alertTest("SUSPICIOUS")}>Test alert</button>
                  <label className="row small" style={{ gap: 6, marginLeft: 6 }}>
                    <input type="checkbox" checked={!!status?.auto_verify} onChange={(e) => api.settings({ auto_verify: e.target.checked })} />
                    auto-verify suspects with the canary
                  </label>
                </div>
                {reset && <div className={`banner ${reset.phase === "busy" ? "warn" : reset.phase}`} style={{ marginTop: 10 }}>
                  {reset.phase === "busy" && <Lamp color="yellow" pulse />}{reset.phase === "busy" ? <>&nbsp;</> : null}{reset.text}</div>}
                <div className="xs mute" style={{ marginTop: 10 }}>Alarm phone: the TwinProof Alarm app (android/TwinProof-Alarm.apk) on USB or the same Wi-Fi; the Hardware page shows it as connected. Browser version: <span className="mono">{location.origin}/#/m</span></div>
              </div>
            </div>
            <LabPanel />
            <div className="panel">
              <div className="panel-head"><h3 className="h3">Threat timeline</h3></div>
              <div className="panel-body" style={{ maxHeight: 300, overflow: "auto" }}><EventFeed n={14} /></div>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
