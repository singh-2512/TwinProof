import { useEffect, useMemo, useState } from "react";
import { api, type Verification } from "../lib/api";
import { useTP } from "../lib/store";
import { Lamp } from "./common";

/** Live, step-by-step view of the canary check: the UNO Q's wlan0 joins the suspect AP with a dummy lab
 *  identity, asks for the RADIUS certificate, compares it with the pinned one, and only then decides whether
 *  the dummy test account may be sent.  Steps are revealed one at a time so the audience can follow. */

type Lane = 0 | 1 | 2;                                  // 0 canary (UNO Q wlan0), 1 suspect AP, 2 RADIUS server
type Tone = "hw" | "ink" | "warn" | "adv" | "clean" | "mute";
interface Step { from: Lane; to: Lane; label: string; tone: Tone }

const LANE_X = [80, 300, 520];
const TONE: Record<Tone, string> = { hw: "var(--hw)", ink: "var(--ink)", warn: "var(--warn-ink)", adv: "var(--adv)", clean: "var(--clean)", mute: "var(--ink-3)" };
const STEP_MS = 900;

type V = Verification & { accounts?: { outer?: string; inner?: string; pin?: string | null; channel?: number | null } };

function analyse(v: V) {
  const log = v.log ?? [];
  const has = (re: RegExp) => log.some((l) => re.test(l));
  const cert0 = log.map((l) => l.match(/PEER-CERT depth=0 subject='([^']*)'(?: hash=([0-9a-f]+))?/)).find(Boolean);
  const cert1 = log.map((l) => l.match(/PEER-CERT depth=1 subject='([^']*)'/)).find(Boolean);
  const seen: string | null = v.observed?.sha256 ?? cert0?.[2] ?? null;
  const pin: string | null = v.expected?.sha256 ?? v.accounts?.pin ?? null;
  const subject: string | null = v.observed?.subject ?? cert0?.[1] ?? null;
  const issuer: string | null = v.observed?.issuer ?? cert1?.[1] ?? null;
  const match = seen && pin ? seen.toLowerCase() === pin.toLowerCase() : null;
  const auth = v.phases?.some((p) => p.name === "authenticate") ?? false;
  const success = has(/EAP-SUCCESS|CTRL-EVENT-CONNECTED/) || v.result === "cert_pinned_ok";
  const done = v.status === "done";
  const ch = v.accounts?.channel;
  const outer = v.accounts?.outer ?? "anonymous@twinproof.lab";
  const inner = v.accounts?.inner ?? "canary_test_user@twinproof.lab";
  const steps: Step[] = [{ from: 0, to: 1, label: `join ${v.ssid}${ch ? ` on channel ${ch}` : ""}`, tone: "hw" }];
  let reached = 1;
  let creds: "waiting" | "withheld" | "sent" | "rejected" | "unused" = "waiting";
  const ent = /ENT/.test(v.security || "") || !!seen || v.phases?.some((p) => p.name === "probe");
  if (v.result === "not_applicable" && !ent) {
    steps.push({ from: 0, to: 0, label: /PSK/.test(v.security) ? "PSK test disabled: it would leak handshake material" : "open network: no certificate, no key, nothing to prove", tone: "mute" });
    return { steps, reached: 2, creds: "unused" as const, seen, pin, subject, issuer, match, done, outer, inner };
  }
  if (/PSK|SAE/.test(v.security || "")) {
    steps.push({ from: 0, to: 1, label: "4-way handshake with the lab key", tone: "hw" });
    const ok = v.result === "psk_handshake_ok";
    steps.push({ from: 1, to: 0, label: ok ? "handshake completed" : "handshake failed: AP lacks the key", tone: ok ? "clean" : "adv" });
    return { steps, reached: done ? 3 : has(/Associated|Trying/) ? 2 : 1, creds: "unused" as const, seen, pin, subject, issuer, match, done, outer, inner };
  }
  steps.push({ from: 1, to: 0, label: "associated", tone: "ink" });
  if (has(/Trying to associate|Associated with/) || has(/EAP/) || seen || done) reached = 2;
  steps.push({ from: 0, to: 2, label: `EAP-PEAP, dummy outer identity ${outer}`, tone: "hw" });
  if (has(/EAP-STARTED|EAP-METHOD/) || seen) reached = 3;
  steps.push({ from: 2, to: 0, label: `server certificate: ${subject ?? "…"}`, tone: "ink" });
  if (seen) reached = 4;
  steps.push({ from: 0, to: 0, label: "SHA-256 of the certificate = pinned lab certificate?", tone: "warn" });
  if (seen && pin) reached = 5;
  if (match === false || v.result === "cert_mismatch" || v.result === "ca_untrusted") {
    steps.push({ from: 0, to: 1, label: "NO → abort. Dummy test account withheld, never sent", tone: "adv" });
    if (reached >= 5 || done) reached = 6;
    creds = "withheld";
  } else if (match === true || auth) {
    steps.push({ from: 0, to: 2, label: `YES → log in as ${inner} inside the verified TLS tunnel`, tone: "clean" });
    if (auth || done) reached = 6;
    const rejected = v.result === "account_rejected" || (auth && has(/EAP-FAILURE/) && !success);
    steps.push({ from: 2, to: 0, label: success ? "RADIUS accepted the dummy account: the AP is ours"
      : rejected ? "REJECTED: it has our key, but not our account database" : "waiting for RADIUS…", tone: success ? "clean" : rejected ? "adv" : "mute" });
    if (success || rejected || done) reached = 7;
    creds = auth ? (rejected ? "rejected" : "sent") : "waiting";
  } else if (done) {
    steps.push({ from: 1, to: 0, label: v.result === "unreachable" ? "no answer from the AP" : "no certificate presented", tone: "mute" });
    reached = steps.length;
  }
  return { steps, reached, creds, seen, pin, subject, issuer, match, done, outer, inner };
}

function Hash({ h, other, label }: { h: string | null; other: string | null; label: string }) {
  if (!h) return <div className="xs mono mute">{label}: waiting…</div>;
  const groups = h.toLowerCase().match(/.{1,8}/g) ?? [];
  const o = (other ?? "").toLowerCase();
  return (
    <div style={{ marginTop: 6 }}>
      <div className="xs mute">{label}</div>
      <div className="mono" style={{ fontSize: 12, lineHeight: 1.6, wordBreak: "break-all" }}>
        {groups.map((g, gi) => (
          <span key={gi} style={{ marginRight: 6 }}>
            {g.split("").map((c, ci) => {
              const i = gi * 8 + ci;
              const same = o ? o[i] === c : null;
              return <span key={ci} style={{ background: same === null ? undefined : same ? "rgba(12,154,75,.14)" : "rgba(226,59,62,.22)",
                color: same === false ? "var(--adv)" : undefined, fontWeight: same === false ? 700 : 400 }}>{c}</span>;
            })}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function CanaryLive() {
  const { aps, status } = useTP();
  const [v, setV] = useState<V | null>(null);
  const [shown, setShown] = useState(0);
  const [replayKey, setReplayKey] = useState(0);
  const [target, setTarget] = useState("");
  const [err, setErr] = useState<string | null>(null);

  // follow the newest canary check (running first, else the last finished one)
  useEffect(() => {
    let stop = false;
    const tick = async () => {
      try {
        const r = await api.verifications();
        const latest = (r.current[0] ?? r.history[0] ?? null) as V | null;
        if (!stop) setV((old) => (latest && old && old.id === latest.id && old.status === latest.status && old.log.length === latest.log.length ? old : latest));
      } catch { /* backend restarting: keep the last view */ }
    };
    tick();
    const id = setInterval(tick, 700);
    return () => { stop = true; clearInterval(id); };
  }, []);

  const a = useMemo(() => (v ? analyse(v) : null), [v]);
  useEffect(() => { setShown(0); }, [v?.id, replayKey]);
  useEffect(() => {                                     // reveal one step at a time
    if (!a || shown >= a.reached) return;
    const id = setTimeout(() => setShown((s) => s + 1), shown === 0 ? 250 : STEP_MS);
    return () => clearTimeout(id);
  }, [a, shown]);

  const allShown = !!a && shown >= a.steps.length && a.done;
  const decided = !!a && a.match !== null && shown >= 5;
  const verdict = !v || !allShown ? null
    : v.result === "cert_mismatch" || v.result === "ca_untrusted" || v.result === "psk_handshake_failed" ? { tone: "err", text: "EVIL TWIN CONFIRMED: the AP could not prove it is ours. The dummy test account was never sent." }
    : v.result === "account_rejected" ? { tone: "err", text: "EVIL TWIN CONFIRMED: it holds our stolen certificate key, but not our account database. Only the dummy account was exposed." }
    : v.result === "cert_pinned_ok" || v.result === "psk_handshake_ok" ? { tone: "ok", text: "GENUINE: the AP proved it is backed by our RADIUS server, using only the dummy test account." }
    : v.result === "not_applicable" ? { tone: "warn", text: "NOT APPLICABLE: an open network has no identity to verify. The passive evidence decides (BLUE)." }
    : { tone: "warn", text: `INCONCLUSIVE: ${v.summary}` };

  const rows = a ? a.steps.slice(0, Math.min(shown, a.steps.length)) : [];
  const H = 70 + Math.max(4, a?.steps.length ?? 4) * 30;
  const candidates = aps.filter((r) => !r.stale);
  const busy = !!status?.canary_busy || v?.status === "running" || v?.status === "queued";
  const run = async () => {
    setErr(null);
    const b = target || candidates.find((r) => r.verdict !== "NORMAL")?.bssid || candidates[0]?.bssid;
    if (!b) { setErr("No access point is being observed yet."); return; }
    try { await api.verify(b); } catch (e: any) { setErr(e.message); }
  };
  const credChip = a?.creds === "withheld" ? <span className="chip adv">WITHHELD, never sent</span>
    : a?.creds === "rejected" ? <span className="chip adv">REJECTED by the AP: it does not know our account</span>
    : a?.creds === "sent" ? <span className="chip clean">sent inside verified TLS</span>
    : a?.creds === "unused" ? <span className="chip">not used</span>
    : <span className="chip replay">held until the certificate checks out</span>;

  return (
    <div className="panel">
      <div className="panel-head"><h3 className="h3">Canary check, live</h3><span className="spacer" />
        {v && <span className="xs mono mute">{v.bssid}{v.mode === "simulated" ? ", SIMULATED" : ""}</span>}</div>
      <div className="panel-body stack">
        <div className="row wrap" style={{ gap: 8 }}>
          <select className="input" value={target} onChange={(e) => setTarget(e.target.value)} style={{ maxWidth: 260 }}>
            <option value="">newest suspect (or the real AP)</option>
            {candidates.map((r) => <option key={r.bssid} value={r.bssid}>{r.bssid} ch {r.channel ?? "?"}, {r.approved ? "approved" : r.verdict.toLowerCase()}</option>)}
          </select>
          <button className="btn dark sm" disabled={busy} onClick={run}>{busy ? "Canary running…" : "▶ Test with the dummy account"}</button>
          <button className="btn sm" disabled={!v || busy} onClick={() => setReplayKey((k) => k + 1)}>↻ Replay slowly</button>
        </div>
        {err && <div className="banner err">{err}</div>}

        {/* the dummy identity the canary carries */}
        <div className="panel" style={{ background: "var(--surface-2)", padding: 12 }}>
          <div className="row" style={{ gap: 8 }}><Lamp color={a?.creds === "withheld" || a?.creds === "rejected" ? "red" : a?.creds === "sent" ? "green" : "yellow"} pulse={busy} />
            <b className="small">Canary test identity (dummy lab account, no real person)</b></div>
          <div className="grid" style={{ gridTemplateColumns: "auto 1fr", gap: "4px 12px", marginTop: 8 }}>
            <span className="xs mute">outer identity</span><span className="mono xs">{a?.outer ?? "anonymous@twinproof.lab"} <span className="mute">(sent to any AP, reveals nothing)</span></span>
            <span className="xs mute">test account</span><span className="mono xs">{a?.inner ?? "canary_test_user@twinproof.lab"}</span>
            <span className="xs mute">password</span><span className="mono xs">●●●●●●●●●● <span className="mute">(dummy, kept on the board)</span></span>
            <span className="xs mute">status</span><span>{credChip}</span>
          </div>
        </div>

        {/* message sequence, revealed step by step */}
        {v ? (
          <svg viewBox={`0 0 600 ${H}`} role="img" aria-label="Canary message sequence" style={{ width: "100%" }}>
            {[{ t: "UNO Q wlan0", s: "canary client" }, { t: "SUSPECT AP", s: v.bssid }, { t: "RADIUS", s: "server behind the AP" }].map((n, i) => (
              <g key={n.t}><rect x={LANE_X[i] - 70} y={8} width={140} height={40} fill="#fff" stroke="var(--ink)" />
                <text x={LANE_X[i]} y={26} textAnchor="middle" style={{ font: "600 10.5px var(--mono)", fill: "var(--ink)" }}>{n.t}</text>
                <text x={LANE_X[i]} y={40} textAnchor="middle" style={{ font: "400 9px var(--mono)", fill: "var(--ink-3)" }}>{n.s}</text>
                <line x1={LANE_X[i]} x2={LANE_X[i]} y1={48} y2={H - 6} stroke="var(--line-3)" strokeDasharray="3 4" /></g>
            ))}
            {rows.map((s, k) => {
              const y = 72 + k * 30, c = TONE[s.tone], a1 = LANE_X[s.from], b1 = LANE_X[s.to], last = k === rows.length - 1;
              if (s.from === s.to) {
                return <g key={k} className="cn-in"><rect x={a1 + 6} y={y - 13} width={420} height={20} fill={s.tone === "warn" ? "var(--warn-soft)" : "#f1f0ec"} />
                  <text x={a1 + 14} y={y + 1} style={{ font: "600 10px var(--mono)", fill: c }}>{s.label}</text></g>;
              }
              const dir = b1 > a1 ? 1 : -1;
              return (
                <g key={k} className="cn-in">
                  <line x1={a1} x2={b1 - dir * 6} y1={y} y2={y} stroke={c} strokeWidth={s.tone === "adv" || s.tone === "clean" ? 2.2 : 1.4} />
                  <path d={`M${b1 - dir * 9},${y - 4} L${b1},${y} L${b1 - dir * 9},${y + 4}`} fill={c} />
                  <text x={(a1 + b1) / 2} y={y - 6} textAnchor="middle" style={{ font: "500 9.8px var(--mono)", fill: s.tone === "adv" ? "var(--adv)" : "var(--ink-2)", fontWeight: s.tone === "adv" || s.tone === "clean" ? 700 : 500 }}>{s.label}</text>
                  {last && !allShown && <circle r={4} cy={y} fill={c}><animate attributeName="cx" from={a1} to={b1} dur="0.8s" repeatCount="indefinite" /></circle>}
                </g>
              );
            })}
          </svg>
        ) : <div className="mute small">No canary check yet. Run scenario D, or pick an access point and press “Test with the dummy account”.</div>}

        {/* certificate fingerprints side by side */}
        {a && (a.seen || a.pin) && shown >= 4 && (
          <div className="cn-in">
            <Hash h={a.pin} other={shown >= 5 ? a.seen : null} label="pinned lab RADIUS certificate (SHA-256, stored on the board)" />
            <Hash h={a.seen} other={shown >= 5 ? a.pin : null} label={`certificate this AP presented${a.subject ? `: ${a.subject}` : ""}`} />
            {decided && <div className={`banner ${a.match ? "ok" : "err"}`} style={{ marginTop: 8 }}>{a.match
              ? "Fingerprints match: this server holds our certificate's private key (ours, or stolen). Next: the dummy account test."
              : "Fingerprints differ: the names can be copied, the private key cannot."}</div>}
          </div>
        )}

        {verdict && <div className={`banner ${verdict.tone} cn-in`}><b>{verdict.text}</b>{v?.duration_s != null && <span className="mono xs" style={{ marginLeft: 8 }}>({v.duration_s} s)</span>}</div>}

        {v && v.log.length > 0 && (
          <details className="disclose"><summary className="small">wpa_supplicant log ({v.log.length} lines)</summary>
            <pre className="mono xs" style={{ whiteSpace: "pre-wrap", margin: "6px 0 0", maxHeight: 160, overflow: "auto" }}>{v.log.slice(-14).join("\n")}</pre></details>
        )}
      </div>
    </div>
  );
}
