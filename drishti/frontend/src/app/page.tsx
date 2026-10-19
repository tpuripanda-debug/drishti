"use client";
import { useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API || "https://drishti-api-50044165384.development.catalystappsail.in";

type Trace = {
  question: string; path: string | null; sql: string | null; repairs: string[];
  rows: (string | number)[][]; columns: string[]; answer: string | null; error: string | null;
};
type Msg = { role: "user" | "bot"; text: string; trace?: Trace };

const IcSearch = () => (<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>);
const IcShield = () => (<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>);
const IcGraph = () => (<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="5" cy="6" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="12" cy="18" r="2"/><path d="M7 7l4 9m2 0 4-9"/></svg>);
const IcChart = () => (<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 3v18h18"/><path d="M7 14l4-4 3 3 5-6"/></svg>);

function EvidencePanel({ trace }: { trace: Trace }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="mt-2 text-xs">
      <button onClick={() => setOpen(!open)}
        className="flex items-center gap-1.5 text-cyan-400/80 hover:text-cyan-300">
        <IcShield />{open ? "hide evidence" : `show evidence (${trace.path ?? "refused"})`}
      </button>
      {open && (
        <div className="mt-2 space-y-2 rounded-lg border border-white/10 bg-black/40 p-3">
          <div><span className="text-white/40">path </span><span className="text-emerald-300">{trace.path ?? "none"}</span></div>
          {trace.sql && (<div><span className="text-white/40">query executed</span>
            <pre className="mt-1 overflow-x-auto whitespace-pre-wrap break-all text-amber-200/90">{trace.sql}</pre></div>)}
          {trace.repairs.length > 0 && (<div className="text-rose-300/80">repairs: {trace.repairs.join(" | ")}</div>)}
          {trace.rows.length > 0 && (
            <div className="max-h-56 overflow-auto">
              <table className="w-full text-left">
                <thead><tr>{trace.columns.map(c => <th key={c} className="border-b border-white/10 pb-1 pr-3 font-medium text-white/50">{c}</th>)}</tr></thead>
                <tbody>{trace.rows.slice(0, 50).map((r, i) => (
                  <tr key={i}>{r.map((v, j) => <td key={j} className="border-b border-white/5 py-1 pr-3 text-white/80">{String(v)}</td>)}</tr>))}
                </tbody>
              </table>
              {trace.rows.length > 50 && <div className="pt-1 text-white/40">{trace.rows.length - 50} more rows not shown</div>}
            </div>)}
        </div>)}
    </div>
  );
}

function Chat() {
  const [msgs, setMsgs] = useState<Msg[]>([{ role: "bot", text: "Ask the KSP crime database anything. Every answer carries its evidence." }]);
  const [inp, setInp] = useState("");
  const [busy, setBusy] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), [msgs]);

  async function send() {
    const question = inp.trim();
    if (!question || busy) return;
    setInp(""); setBusy(true);
    setMsgs(m => [...m, { role: "user", text: question }]);
    try {
      const history = msgs.filter(m => m.role === "user").slice(-3).map(m => ({ question: m.text }));
      const r = await fetch(`${API}/api/chat`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, history }) });
      const t: Trace = await r.json();
      setMsgs(m => [...m, { role: "bot", text: t.error ? `Cannot answer safely: ${t.error}` : (t.answer ?? "no answer"), trace: t }]);
    } catch {
      setMsgs(m => [...m, { role: "bot", text: "API unreachable. Check the deployment." }]);
    } finally { setBusy(false); }
  }

  const suggestions = ["Top 5 districts by chain snatching this year", "Which accused appear in more than 3 cases?", "How many murders were registered in Mysuru in 2025?", "monthly trend of UPI fraud"];
  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 space-y-4 overflow-y-auto pr-1">
        {msgs.map((m, i) => (
          <div key={i} className={m.role === "user" ? "flex justify-end" : "flex justify-start"}>
            <div className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${m.role === "user" ? "border border-cyan-400/20 bg-cyan-500/15 text-cyan-50" : "border border-white/10 bg-white/[0.06] text-white/90"}`}>
              <div className="whitespace-pre-wrap">{m.text}</div>
              {m.trace && !m.trace.error && <EvidencePanel trace={m.trace} />}
            </div>
          </div>))}
        {busy && <div className="text-sm text-white/40">querying…</div>}
        <div ref={endRef} />
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {suggestions.map(s => (
          <button key={s} onClick={() => setInp(s)} className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-white/60 hover:border-cyan-400/40 hover:text-cyan-200">{s}</button>))}
      </div>
      <div className="mt-3 flex gap-2">
        <input value={inp} onChange={e => setInp(e.target.value)} onKeyDown={e => e.key === "Enter" && send()}
          placeholder="e.g. how many vehicle thefts in Belagavi in 2026?"
          className="flex-1 rounded-xl border border-white/10 bg-white/[0.05] px-4 py-2.5 text-sm text-white outline-none placeholder:text-white/30 focus:border-cyan-400/50" />
        <button onClick={send} disabled={busy} className="rounded-xl border border-cyan-400/30 bg-cyan-500/20 px-5 text-sm font-medium text-cyan-100 hover:bg-cyan-500/30 disabled:opacity-40">Ask</button>
      </div>
    </div>
  );
}

function Analytics() {
  const [trends, setTrends] = useState<{ month: string; crime: string; cases: number }[]>([]);
  const [hots, setHots] = useState<{ lat: number; lon: number; cases: number; top_crime: string }[]>([]);
  useEffect(() => {
    fetch(`${API}/api/analytics/trends`).then(r => r.json()).then(setTrends).catch(() => {});
    fetch(`${API}/api/analytics/hotspots?days=550`).then(r => r.json()).then(setHots).catch(() => {});
  }, []);
  const byMonth: Record<string, number> = {};
  trends.forEach(t => { byMonth[t.month] = (byMonth[t.month] || 0) + t.cases; });
  const months = Object.keys(byMonth).sort();
  const max = Math.max(1, ...months.map(m => byMonth[m]));
  return (
    <div className="space-y-6 overflow-y-auto pr-1">
      <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
        <div className="mb-3 flex items-center gap-2 text-sm text-white/70"><IcChart />All-crime monthly volume</div>
        <svg viewBox={`0 0 ${Math.max(1, months.length) * 14} 120`} className="h-36 w-full">
          {months.map((m, i) => (
            <rect key={m} x={i * 14 + 2} y={110 - (byMonth[m] / max) * 100} width="10"
              height={(byMonth[m] / max) * 100} rx="2" fill="#22d3ee" opacity="0.85">
              <title>{`${m}: ${byMonth[m]} cases`}</title></rect>))}
        </svg>
        <div className="mt-1 text-xs text-white/40">{months[0]} → {months[months.length - 1]} · hover a bar for the count</div>
      </div>
      <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
        <div className="mb-3 text-sm text-white/70">Top spatial hotspot cells (last 18 months)</div>
        <table className="w-full text-left text-xs">
          <thead><tr className="text-white/40"><th className="pb-2">cell (lat, lon)</th><th className="pb-2">cases</th><th className="pb-2">dominant crime</th><th className="pb-2">intensity</th></tr></thead>
          <tbody>{hots.slice(0, 12).map((h, i) => (
            <tr key={i} className="border-t border-white/5 text-white/80">
              <td className="py-1.5">{h.lat.toFixed(2)}, {h.lon.toFixed(2)}</td><td>{h.cases}</td><td>{h.top_crime}</td>
              <td><div className="h-1.5 rounded bg-gradient-to-r from-cyan-400 to-rose-400" style={{ width: `${Math.min(100, (h.cases / (hots[0]?.cases || 1)) * 100)}%` }} /></td>
            </tr>))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Network() {
  const [name, setName] = useState("");
  const [data, setData] = useState<{ center: string; edges: { src: string; dst: string; cases: number }[]; cases: { CrimeNo: string; crime: string; district: string; CrimeRegisteredDate: string }[] } | null>(null);
  const [busy, setBusy] = useState(false);
  async function load() {
    if (!name.trim()) return;
    setBusy(true);
    try { setData(await (await fetch(`${API}/api/graph/network?name=${encodeURIComponent(name.trim())}`)).json()); }
    finally { setBusy(false); }
  }
  const neighbors = data ? Array.from(new Set(data.edges.flatMap(e => [e.src, e.dst]))).filter(n => n !== data.center).slice(0, 14) : [];
  return (
    <div className="space-y-4 overflow-y-auto pr-1">
      <div className="flex gap-2">
        <input value={name} onChange={e => setName(e.target.value)} onKeyDown={e => e.key === "Enter" && load()}
          placeholder="accused name, e.g. from a repeat-offender answer"
          className="flex-1 rounded-xl border border-white/10 bg-white/[0.05] px-4 py-2.5 text-sm text-white outline-none placeholder:text-white/30 focus:border-cyan-400/50" />
        <button onClick={load} disabled={busy} className="rounded-xl border border-cyan-400/30 bg-cyan-500/20 px-5 text-sm text-cyan-100 hover:bg-cyan-500/30 disabled:opacity-40">Map network</button>
      </div>
      {data && (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
            <svg viewBox="0 0 400 340" className="w-full">
              {neighbors.map((n, i) => {
                const a = (i / Math.max(1, neighbors.length)) * Math.PI * 2;
                const x = 200 + Math.cos(a) * 130, y = 170 + Math.sin(a) * 120;
                const e = data.edges.find(e => (e.src === data.center && e.dst === n) || (e.dst === data.center && e.src === n));
                return (<g key={n}>
                  <line x1="200" y1="170" x2={x} y2={y} stroke="#22d3ee" strokeOpacity="0.35" strokeWidth={Math.min(5, (e?.cases || 1))} />
                  <circle cx={x} cy={y} r="14" fill="#0e2230" stroke="#38bdf8" strokeOpacity="0.6" />
                  <text x={x} y={y + 26} textAnchor="middle" fill="#94a3b8" fontSize="8">{n.split(" ")[0]}</text>
                  {e && <text x={(200 + x) / 2} y={(170 + y) / 2} fill="#fbbf24" fontSize="8" textAnchor="middle">{e.cases}</text>}
                </g>);
              })}
              <circle cx="200" cy="170" r="20" fill="#164e63" stroke="#22d3ee" />
              <text x="200" y="205" textAnchor="middle" fill="#e2e8f0" fontSize="9">{data.center}</text>
            </svg>
            <div className="text-center text-xs text-white/40">edge label = shared cases (co-accused)</div>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4 text-xs">
            <div className="mb-2 text-sm text-white/70">Case history of {data.center}</div>
            <div className="max-h-72 space-y-1.5 overflow-y-auto">
              {data.cases.map((c, i) => (
                <div key={i} className="rounded-lg border border-white/5 bg-black/30 px-3 py-1.5 text-white/70">
                  <span className="text-amber-200/80">{c.crime}</span> · {c.district} · {c.CrimeRegisteredDate} · <span className="text-white/40">{c.CrimeNo}</span>
                </div>))}
            </div>
          </div>
        </div>)}
    </div>
  );
}

export default function Home() {
  const [tab, setTab] = useState<"ask" | "analytics" | "network">("ask");
  const tabs = [
    { id: "ask" as const, label: "Ask", icon: <IcSearch /> },
    { id: "analytics" as const, label: "Analytics", icon: <IcChart /> },
    { id: "network" as const, label: "Network", icon: <IcGraph /> },
  ];
  return (
    <main className="mx-auto flex h-screen w-full max-w-5xl flex-col px-4 py-5 text-white">
      <header className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-wide">DRISHTI <span className="text-cyan-400">ದೃಷ್ಟಿ</span></h1>
          <p className="text-xs text-white/40">Conversational crime intelligence · KSP Datathon 2026 · synthetic data, evidence-gated answers</p>
        </div>
        <nav className="flex gap-1 rounded-xl border border-white/10 bg-white/[0.04] p-1">
          {tabs.map(t => (
            <button key={t.id} onClick={() => setTab(t.id)}
              className={`flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-sm ${tab === t.id ? "border border-cyan-400/30 bg-cyan-500/20 text-cyan-100" : "text-white/50 hover:text-white/80"}`}>
              {t.icon}{t.label}</button>))}
        </nav>
      </header>
      <div className="min-h-0 flex-1">
        {tab === "ask" && <Chat />}
        {tab === "analytics" && <Analytics />}
        {tab === "network" && <Network />}
      </div>
    </main>
  );
}
