import React, { useState, useEffect, useMemo } from "react";
import { motion } from "framer-motion";
import { BUILD, cap, emoColor, riskKind, RISK, trendArrow, trendWord, pct, fmtDate, fmtTime, smooth } from "./util";

const sub = "text-slate-500 dark:text-slate-400";
function Card({ i = 0, dark, className = "", children }) {
  return (
    <motion.div initial={{ opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.06, duration: 0.5 }} whileHover={{ y: -3 }}
      className={"rounded-3xl p-6 min-w-0 " + (dark ? "lg-navy text-white " : "lg text-navy dark:text-white ") + className}>{children}</motion.div>
  );
}
const H2 = ({ eyebrow, children }) => (
  <div>{eyebrow && <p className={"uppercase tracking-widest text-xs " + sub}>{eyebrow}</p>}
    <h2 className="font-display font-extrabold text-4xl sm:text-5xl md:text-7xl leading-[.95] text-navy dark:text-white mt-2 max-w-3xl">{children}</h2></div>
);

/* ---------- how it works ---------- */
const CARDS = [
  ["Text emotion", "DistilBERT", "Reads what you write and finds the emotion, with how sure it is."],
  ["Speech emotion", "Librosa + Random Forest", "Looks at the sound of your voice. It is only a rough hint from the tone."],
  ["Risk level", "Low, Moderate or High", "Combines the emotion, its confidence and your recent trend into one simple word."],
  ["Calming tool", "4-7-8 breathing", "A guided breathing exercise you can open any time."],
  ["Safety net", "Crisis detection", "Crisis words show a clear banner with support options and verified helplines."],
  ["Privacy", "Nickname only", "Only emotion and risk are saved, never your text or recording. You can delete everything."],
];
export function Bento() {
  return (
    <section id="how" className="px-6 py-24 max-w-6xl mx-auto">
      <H2 eyebrow="How it works">Listening to words and tone.</H2>
      <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-3 gap-4 sm:auto-rows-[16rem]">
        {CARDS.map((c, i) => (
          <motion.div key={i} initial={{ opacity: 0, y: 30 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.07, duration: 0.5 }} whileHover={{ y: -6 }}
            className={"rounded-3xl p-7 min-h-[14rem] flex flex-col justify-between " + (i % 2 === 0 ? "lg-navy text-white" : "lg text-navy dark:text-white")}>
            <span className="text-xs uppercase tracking-widest opacity-70">{c[0]}</span>
            <div><h3 className="font-display font-extrabold text-3xl leading-tight">{c[1]}</h3><p className="mt-3 text-sm opacity-80">{c[2]}</p></div>
          </motion.div>
        ))}
      </div>
    </section>
  );
}

/* ---------- 4-7-8 breathing ---------- */
const P = [["Inhale", 4], ["Hold", 7], ["Exhale", 8]];
export function Breathe() {
  const [run, setRun] = useState(false), [s, setS] = useState({ ph: 0, left: 4, cyc: 0 });
  useEffect(() => {
    if (!run) return;
    const id = setInterval(() => setS((x) => x.left > 1 ? { ...x, left: x.left - 1 } : { ph: (x.ph + 1) % 3, left: P[(x.ph + 1) % 3][1], cyc: x.cyc + (x.ph === 2 ? 1 : 0) }), 1000);
    return () => clearInterval(id);
  }, [run]);
  return (
    <section id="breathe" className="py-24 px-6">
      <div className="lg-navy text-white rounded-[2.5rem] p-8 md:p-14 max-w-5xl mx-auto grid md:grid-cols-2 gap-12 items-center">
        <div>
          <p className="uppercase tracking-widest text-sm text-white/70">Calm down</p>
          <h2 className="font-display font-extrabold text-4xl sm:text-5xl md:text-7xl leading-[.95] mt-3">Breathe in 4. Hold 7. Out 8.</h2>
          <p className="mt-5 text-white/80 max-w-md">Slow breathing helps the body step down from alert mode. Do a few rounds, at your own pace.</p>
          <button onClick={() => { setS({ ph: 0, left: 4, cyc: 0 }); setRun((r) => !r); }} className="mt-8 rounded-full bg-white text-navy font-semibold px-7 py-3 hover:scale-105 transition">{run ? "Stop" : "Start exercise"}</button>
        </div>
        <div className="flex flex-col items-center">
          <div className="relative w-56 h-56 sm:w-72 sm:h-72 flex items-center justify-center">
            <div className="absolute inset-0 rounded-full border border-white/30" />
            <motion.div className="w-56 h-56 sm:w-72 sm:h-72 rounded-full bg-white/25 absolute" initial={{ scale: 0.55 }} animate={{ scale: run ? (s.ph === 2 ? 0.55 : 1) : 0.55 }} transition={{ duration: run ? P[s.ph][1] : 0.5, ease: "easeInOut" }} />
            <div className="relative text-center"><div className="font-display font-extrabold text-6xl">{run ? s.left : "4-7-8"}</div><div className="text-white/80 mt-1">{run ? P[s.ph][0] : "Ready"}</div></div>
          </div>
          <p className="mt-4 text-white/70 text-sm">Rounds completed: {s.cyc}</p>
        </div>
      </div>
    </section>
  );
}

/* ---------- insights (mood dashboard) ---------- */
const DAYS = [7, 14, 30, 90];
export function Insights({ hist, days, setDays, loading, last }) {
  const [hv, setHv] = useState(null);
  const recs = useMemo(() => [...hist].sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp)), [hist]);
  const n = recs.length, pts0 = recs.slice(-40);
  const avg = n ? recs.reduce((a, r) => a + r.risk_score, 0) / n : 0;
  const counts = useMemo(() => { const c = {}; recs.forEach((r) => { c[r.emotion] = (c[r.emotion] || 0) + 1; }); return Object.entries(c).sort((a, b) => b[1] - a[1]); }, [recs]);
  const latest = recs[n - 1];
  const lk = latest ? riskKind(latest.risk_level) : "low";
  const trend = last ? last.risk.trend : n > 1 ? (latest.risk_score - recs[n - 2].risk_score > 0.05 ? "rising" : latest.risk_score - recs[n - 2].risk_score < -0.05 ? "falling" : "stable") : "stable";
  const m = pts0.length, X = (i) => 28 + (m > 1 ? i * (284 / (m - 1)) : 142), Y = (r) => 120 - r * 110;
  const pts = pts0.map((r, i) => [X(i), Y(r.risk_score)]), line = m > 1 ? smooth(pts) : "";
  const gx = (d) => 80 - 70 * Math.cos(Math.PI * d), gy = (d) => 85 - 70 * Math.sin(Math.PI * d), cur = latest ? latest.risk_score : 0;
  const C = 251.3; let acc = 0;
  const tiles = [["Check-ins", n, "In this period"], ["Average risk", Math.round(avg * 100) + "%", "Across the period"], ["Latest risk", RISK[lk].word, trendArrow(trend) + " " + trendWord(trend)], ["Most common", counts[0] ? cap(counts[0][0]) : "–", counts[0] ? Math.round((counts[0][1] / n) * 100) + "% of check-ins" : "No data yet"]];
  return (
    <section id="insights" className="px-6 py-24">
      <div className="max-w-6xl mx-auto">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <H2 eyebrow="Mood dashboard">Your mood, at a glance.</H2>
          <div className="lg rounded-full p-1.5 flex gap-1" role="group" aria-label="Date filter">
            {DAYS.map((d) => <button key={d} onClick={() => setDays(d)} aria-pressed={days === d} className={"ni rounded-full px-4 py-2 text-sm font-medium " + (days === d ? "bg-navy text-white dark:bg-steel" : "")}>{d} days</button>)}
          </div>
        </div>
        {n === 0 ? (
          <Card className="mt-10 text-center py-16"><p className="font-display font-extrabold text-2xl">{loading ? "Loading…" : "No check-ins in this period yet."}</p><p className={"mt-2 text-sm " + sub}>Send a message in the chat, or load a demo from the Demo menu.</p></Card>
        ) : (<>
          <div className="mt-10 grid grid-cols-2 md:grid-cols-4 gap-4">{tiles.map((x, i) => (
            <Card key={i} i={i}><div className={"text-xs uppercase tracking-widest " + sub}>{x[0]}</div><div className={"font-display font-extrabold text-3xl sm:text-4xl mt-2 break-words " + (i === 2 ? RISK[lk].text : "")}>{x[1]}</div><div className={"text-xs mt-2 " + sub}>{x[2]}</div></Card>))}</div>
          <div className="mt-4 grid lg:grid-cols-3 gap-4">
            <Card i={4} className="lg:col-span-2">
              <div className="flex justify-between items-center mb-2"><h3 className="font-semibold">Risk over time</h3><span className={"text-xs " + sub}>Hover a point</span></div>
              <svg viewBox="0 0 320 130" className="w-full h-auto" onMouseLeave={() => setHv(null)} role="img" aria-label="Risk over time">
                <defs><linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#567C8D" stopOpacity=".4" /><stop offset="1" stopColor="#567C8D" stopOpacity="0" /></linearGradient></defs>
                {[[0, 0.35, "#10b981"], [0.35, 0.65, "#f59e0b"], [0.65, 1, "#ef4444"]].map((z) => <rect key={z[2]} x="28" y={Y(z[1])} width="284" height={Y(z[0]) - Y(z[1])} fill={z[2]} opacity=".08" />)}
                {[["Low", 0.175], ["Mod", 0.5], ["High", 0.825]].map((l) => <text key={l[0]} x="2" y={Y(l[1]) + 3} fontSize="8" className="fill-slate-400">{l[0]}</text>)}
                {m > 1 && <><path d={line + "L" + pts[m - 1][0].toFixed(1) + ",120L28,120Z"} fill="url(#ag)" /><motion.path key={m} d={line} fill="none" stroke="#567C8D" strokeWidth="3" strokeLinecap="round" initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 1 }} /></>}
                {hv != null && pts[hv] && <g><line x1={pts[hv][0]} x2={pts[hv][0]} y1="10" y2="120" strokeDasharray="3 3" className="stroke-slate-300 dark:stroke-white/30" /><text x={Math.min(290, Math.max(40, pts[hv][0]))} y={Math.max(9, pts[hv][1] - 9)} textAnchor="middle" fontSize="9" fontWeight="700" className="fill-navy dark:fill-white">{Math.round(pts0[hv].risk_score * 100)}%</text></g>}
                {pts.map((q, i) => <g key={i}><circle cx={q[0]} cy={q[1]} r={hv === i || i === m - 1 ? 5 : 3.5} stroke="#567C8D" strokeWidth="2" className="fill-white dark:fill-slate-900" /><circle cx={q[0]} cy={q[1]} r="10" fill="transparent" onMouseEnter={() => setHv(i)} onClick={() => setHv(i)} /></g>)}
              </svg>
              <div className={"flex justify-between text-[11px] pl-7 " + sub}><span>{fmtDate(pts0[0].timestamp)}</span><span>{fmtDate(pts0[m - 1].timestamp)}</span></div>
            </Card>
            <Card i={5} className="flex flex-col items-center">
              <h3 className="font-semibold self-start">Latest risk</h3>
              <svg viewBox="0 0 160 100" className="w-full max-w-[17rem] mt-2" role="img" aria-label={"Latest risk " + RISK[lk].word}>
                <defs><linearGradient id="gg" gradientUnits="userSpaceOnUse" x1="10" y1="0" x2="150" y2="0"><stop offset="0" stopColor="#10b981" /><stop offset=".5" stopColor="#f59e0b" /><stop offset="1" stopColor="#ef4444" /></linearGradient></defs>
                <path d="M10 85 A70 70 0 0 1 150 85" fill="none" stroke="url(#gg)" strokeWidth="12" strokeLinecap="round" opacity=".25" />
                <path d="M10 85 A70 70 0 0 1 150 85" fill="none" stroke="url(#gg)" strokeWidth="12" strokeLinecap="round" strokeDasharray={cur * 219.9 + " 300"} style={{ transition: "stroke-dasharray .6s" }} />
                <circle cx={gx(cur)} cy={gy(cur)} r="8" stroke="#2F4156" strokeWidth="3" className="fill-white" />
              </svg>
              <div className="-mt-10 text-center"><div className="font-display font-extrabold text-5xl">{Math.round(cur * 100)}%</div><div className={"font-semibold " + RISK[lk].text}>{RISK[lk].word} {trendArrow(trend)}</div></div>
            </Card>
          </div>
          <div className="mt-4 grid lg:grid-cols-3 gap-4">
            <Card i={6}>
              <h3 className="font-semibold">Emotion distribution</h3>
              <div className="mt-4 flex flex-wrap items-center justify-center sm:justify-start gap-5">
                <svg viewBox="0 0 100 100" className="w-32 h-32 shrink-0" role="img" aria-label="Emotion distribution"><circle cx="50" cy="50" r="40" fill="none" strokeWidth="12" className="stroke-slate-200/60 dark:stroke-white/10" />
                  {counts.map(([e, c]) => { const l = (c / n) * C, o = acc; acc += l; return <circle key={e} cx="50" cy="50" r="40" fill="none" strokeWidth="12" stroke={emoColor(e)} strokeDasharray={l + " " + (C - l)} strokeDashoffset={-o} transform="rotate(-90 50 50)" />; })}
                  <text x="50" y="54" textAnchor="middle" fontSize="10" fontWeight="700" className="fill-navy dark:fill-white">{cap(counts[0][0])}</text></svg>
                <div className="grid gap-1.5 text-sm flex-1 min-w-[9rem]">{counts.map(([e, c]) => <div key={e} className="flex items-center gap-2"><i className="w-2.5 h-2.5 rounded-full" style={{ background: emoColor(e) }} /><span className="flex-1">{cap(e)}</span><span className="tabular-nums">{Math.round((c / n) * 100)}%</span></div>)}</div>
              </div>
            </Card>
            <Card i={7} className="lg:col-span-2">
              <h3 className="font-semibold">Recent check-ins</h3>
              <ul className="mt-3 divide-y divide-navy/10 dark:divide-white/10 text-sm">{[...recs].reverse().slice(0, 8).map((r, i) => { const R = RISK[riskKind(r.risk_level)]; return (
                <li key={i} className="flex items-center gap-3 py-2"><span className={"w-28 shrink-0 text-xs " + sub}>{fmtTime(r.timestamp)}</span><i className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: emoColor(r.emotion) }} /><span className="flex-1 truncate">{cap(r.emotion)} · {pct(r.confidence)}%</span><span className={"rounded-full px-2.5 py-0.5 text-xs font-medium " + R.chip}>{R.word}</span></li>); })}</ul>
              <p className={"mt-3 text-xs " + sub}>Only emotion and risk are saved, never the text.</p>
            </Card>
          </div>
        </>)}
      </div>
    </section>
  );
}

/* ---------- resources + privacy ---------- */
export function Resources({ helplines, exercises, onNav, onDelete }) {
  return (
    <section id="resources" className="px-6 py-24 max-w-6xl mx-auto">
      <H2 eyebrow="Support">Help, when you want it.</H2>
      <h3 className="font-semibold mt-10 mb-3">Verified helplines</h3>
      {helplines.length ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">{helplines.map((h, i) => (
          <Card key={i} i={i}><div className="font-semibold">{h.title}</div>{h.number && <a href={"tel:" + String(h.number).replace(/[^\d+]/g, "")} className="font-display font-extrabold text-3xl block mt-1">{h.number}</a>}{h.detail && <p className={"text-sm mt-2 " + sub}>{h.detail}</p>}{h.url && <a href={h.url} target="_blank" rel="noopener noreferrer" className="text-sm underline mt-2 inline-block">Website ↗</a>}</Card>))}</div>
      ) : <Card><p className="text-sm">If you may be in danger, contact your local emergency number or someone you trust right now.</p></Card>}
      <h3 className="font-semibold mt-12 mb-3">Short calming exercises</h3>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <Card dark><div className="font-semibold">4-7-8 breathing</div><p className="text-sm opacity-80 mt-2">Breathe in for 4, hold for 7, breathe out for 8.</p><button onClick={() => onNav("breathe")} className="mt-4 rounded-full bg-white text-navy font-semibold px-5 py-2 text-sm">Open the exercise</button></Card>
        {exercises.map((x, i) => (
          <Card key={i} i={i + 1}><div className="font-semibold">{x.title}</div>{x.steps && x.steps.length ? <ol className="mt-2 text-sm space-y-1 list-decimal pl-5">{x.steps.map((s, j) => <li key={j}>{s}</li>)}</ol> : <p className="text-sm mt-2">{x.text}</p>}</Card>))}
      </div>
      <Card className="mt-12 flex flex-wrap items-center justify-between gap-4">
        <div><h3 className="font-semibold">Your data</h3><p className={"text-sm mt-1 max-w-xl " + sub}>Only your nickname, the emotion and the risk level are saved. Your text and voice recordings are never kept. You can delete everything at any time.</p></div>
        <button onClick={onDelete} className="rounded-full border border-red-400/60 text-red-600 dark:text-red-300 px-5 py-2.5 text-sm font-semibold hover:bg-red-500/10">Delete my data</button>
      </Card>
    </section>
  );
}

export function Footer({ disclaimer, mock }) {
  const on = mock && Object.values(mock).some(Boolean);
  return (
    <footer className="px-6 py-12 border-t border-navy/10 dark:border-white/10 text-sm opacity-80">
      <div className="max-w-6xl mx-auto"><p className="max-w-3xl"><b>Support tool, not a diagnosis.</b> {disclaimer}</p>
        {on && <p className="mt-3 text-xs opacity-70">Demo mode: some parts use sample data instead of the trained models.</p>}<p className="mt-3 text-[11px] opacity-50">{BUILD}</p></div>
    </footer>
  );
}
