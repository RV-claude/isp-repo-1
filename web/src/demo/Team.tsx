import { useCallback, useEffect, useRef, useState } from "react";
import { AGENTS, SUP, WORD, agentToolTable, guardrail, offline, okey, parseV, stripLine, supOffline, supPrompt, supervisorReports, AGENT_FMT, AGENT_INTRO, type AgentOut, type Ctx, type Result, type Verdict } from "./engine";

// Optional Claude capability injected by the host page (window.claude.use('sample')). Without it the agents use the rules engine.
export interface SampleTool { name: string; description: string; execute: () => unknown }
export type Sample = (prompt: string, opts: { tools?: SampleTool[]; modelTier: string; cache: boolean; onText?: (x: { text: string }) => void }) => Promise<{ text: string }>;

interface LogLine { who: string; at: number; msg: string }
export type TeamRun = ReturnType<typeof useTeam>;

export function useTeam(ctxFor: () => Ctx, sample: Sample | null, curRes: Result | null) {
  const [state, setState] = useState<Record<string, AgentOut>>({});
  const stateRef = useRef<Record<string, AgentOut>>({});
  const [lines, setLines] = useState<LogLine[]>([]);
  const [mode, setMode] = useState("Press Run agent team to watch the agents work on the current order.");
  const [busy, setBusy] = useState(false);
  const key = useRef<string | null>(null), t0 = useRef(0);
  const put = (id: string, v: AgentOut | null) => { stateRef.current = v ? { ...stateRef.current, [id]: v } : {}; setState(stateRef.current); };
  const log = (who: string, msg: string) => setLines((l) => [...l, { who, msg, at: (performance.now() - t0.current) / 1000 }]);

  // The verdict on screen changed under a finished run: say so and clear the agents.
  const curKey = curRes ? okey(curRes.o, ctxFor()) : null;
  useEffect(() => {
    if (key.current && curKey && key.current !== curKey) { key.current = null; put("", null); setMode("The order changed. Run the agent team again."); }
  }, [curKey]); // eslint-disable-line react-hooks/exhaustive-deps

  const run = useCallback(async (res: Result | null) => {
    if (!res) { setMode("Fill in an order first."); return; }
    const c = ctxFor();
    key.current = okey(res.o, c); put("", null); t0.current = performance.now(); setLines([]);
    setBusy(true);
    setMode(sample ? "Live mode: each agent is Claude with its own instructions and tools. Specialists run in parallel, then the Supervisor decides." : "Offline mode (Claude not available here): each agent falls back to its rule engine, so you can still see who checks what.");
    AGENTS.forEach((a) => put(a.id, { st: "run" })); put("sup", { st: "idle" });
    log("Orchestrator", `started ${AGENTS.length} specialist agents on ${res.o.side} ${res.o.qty} ${res.o.I.name}`);
    await Promise.all(AGENTS.map(async (a) => {
      let out: AgentOut;
      if (sample) {
        try {
          const table = agentToolTable(a, res, c);
          const tools = a.tools.map((n) => ({ name: n, description: table[n][0], execute: () => { log(a.name, "used tool " + n); return table[n][1](); } }));
          const r = await sample(a.role + AGENT_INTRO + AGENT_FMT, { tools, modelTier: "quick", cache: false, onText: ({ text }) => put(a.id, { st: "run", text }) });
          out = { st: parseV(r.text, "VERDICT") || offline(a, res).v, text: stripLine(r.text, "VERDICT") };
        } catch (e) { const f = offline(a, res); out = { st: f.v, text: f.text, off: true }; log(a.name, "Claude unavailable, used rule engine" + ((e as { code?: string })?.code ? ` (${(e as { code: string }).code})` : "")); }
      } else { const f = offline(a, res); out = { st: f.v, text: f.text, off: true }; log(a.name, "ran rule engine"); }
      put(a.id, out); log(a.name, "reported " + WORD[out.st as Verdict]);
    }));
    put("sup", { st: "run" });
    const { reports, mw, hard } = supervisorReports(res, stateRef.current);
    log("Supervisor Agent", `read ${AGENTS.length} agent reports and the rules-engine market checks`);
    let sup: AgentOut | null = null;
    if (sample) {
      try {
        const r = await sample(supPrompt(res, reports, hard), { modelTier: "quick", cache: false, onText: ({ text }) => put("sup", { st: "run", text }) });
        sup = { st: parseV(r.text, "DECISION") || res.lv, text: stripLine(r.text, "DECISION") };
      } catch { sup = null; log("Supervisor Agent", "Claude unavailable, used rule engine"); }
    }
    if (!sup) sup = supOffline(res, stateRef.current, mw, hard, c);
    const g = guardrail(sup, res, hard);
    if (g) { sup = g; log("Guardrail", "raised Supervisor decision to BLOCK"); }
    put("sup", sup); log("Supervisor Agent", "decision " + WORD[sup.st as Verdict]); log("Orchestrator", "done. Waiting for the trader to decide.");
    setBusy(false);
  }, [sample]); // eslint-disable-line react-hooks/exhaustive-deps
  return { state, lines, mode, busy, run };
}

export function TeamCard({ team, onRun, runId }: { team: TeamRun; onRun: () => void; runId: string }) {
  const logRef = useRef<HTMLDivElement>(null);
  useEffect(() => { const el = logRef.current; if (el) el.scrollTop = el.scrollHeight; }, [team.lines.length]);
  const lab = { idle: ["Waiting", ""], run: ["Working…", "run"], ok: ["Clear", "ok"], warn: ["Warning", "warn"], bad: ["Block", "bad"] } as const;
  return (
    <section className="card team" aria-labelledby="tH" aria-live="polite">
      <div className="thead">
        <div><h2 id="tH">AI agent team</h2><p className="small mute" style={{ margin: "4px 0 0" }}>Four agents, each doing a job a person does today, plus a News and Events agent in the live check. They work on the order shown in Agent check. Exchange and market rules are checked by the rules engine, not by an agent. The trader still makes the final call.</p></div>
        <button className="pri" id={runId} onClick={onRun} disabled={team.busy}>Run agent team on this order</button>
      </div>
      <div className="mode" id="mode">{team.mode}</div>
      <div className="agrid" id="agrid">
        {[...AGENTS, SUP].map((a) => {
          const s = team.state[a.id] || { st: "idle" as const }, l = lab[s.st];
          return (
            <div key={a.id} className={"ag" + (a.id === "sup" ? " sup" : "")}>
              <header><h3>{a.name}</h3><span className={"st " + l[1]}>{l[0]}{s.off ? " · rule engine" : ""}</span></header>
              <div className="job">{a.job}</div>
              <div className="out" id={"out_" + a.id}>{s.text}</div>
            </div>
          );
        })}
      </div>
      <div className="ag" style={{ marginTop: 12 }}>
        <header><h3>News and Events Agent</h3><span className="st">Sample</span></header>
        <div className="job">Does the job of: a market-desk analyst who reads today's headlines on the stock before you place the trade.</div>
        <div className="out">{"• Reliance Q3 results due on Friday (sample headline, made up)\n• Company announces a new retail store (sample headline, made up)\nThese headlines are made up for the demo. The live check reads real headlines from trusted outlets only, shows them with source and date, and gives a heads-up for events. It never changes the verdict."}</div>
      </div>
      <h3 style={{ marginTop: 16 }}>Agent activity log</h3>
      <div className="log" id="log" ref={logRef}>
        {team.lines.length ? team.lines.map((l, i) => <div key={i}><b>{`+${l.at.toFixed(1)}s ${l.who}`}</b> <span>{l.msg}</span></div>) : <div>No agents have run yet.</div>}
      </div>
    </section>
  );
}
