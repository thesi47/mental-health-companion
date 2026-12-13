import React, { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { cap, emoColor, riskKind, RISK, trendArrow, trendWord, pct } from "./util";

function Wave({ voice }) {
  const c = useRef(null), live = voice.phase === "rec";
  useEffect(() => {
    const cv = c.current, x = cv && cv.getContext && cv.getContext("2d");
    if (!x) return;
    let raf, data;
    const A = voice.auraRef.current, O = voice.orbRef.current;
    const paint = (bars) => {
      const W = cv.clientWidth * 2, H = cv.clientHeight * 2;
      if (cv.width !== W) cv.width = W;
      if (cv.height !== H) cv.height = H;
      x.clearRect(0, 0, W, H);
      const g = x.createLinearGradient(0, 0, W, 0);
      g.addColorStop(0, "#4285f4"); g.addColorStop(0.5, "#9b72cb"); g.addColorStop(1, "#f9ab00");
      x.fillStyle = bars ? g : document.documentElement.classList.contains("dark") ? "rgba(255,255,255,.25)" : "rgba(47,65,86,.25)";
      const n = 40, bw = W / n;
      for (let i = 0; i < n; i++) { const b = bars ? bars[i] : 0, bh = Math.max(6, b * H * 0.95); x.fillRect(i * bw + bw * 0.2, (H - bh) / 2, bw * 0.6, bh); }
    };
    if (!live || !voice.analyserRef.current) { paint(null); if (A) A.style.opacity = 0; if (O) O.style.transform = "scale(1)"; return; }
    const an = voice.analyserRef.current; data = new Uint8Array(an.frequencyBinCount);
    const loop = () => {
      an.getByteFrequencyData(data);
      const bars = Array.from({ length: 40 }, (_, i) => data[Math.floor((i * data.length) / 40)] / 255);
      const l = Math.min(1, data.reduce((a, b) => a + b, 0) / data.length / 110);
      paint(bars);
      if (A) { A.style.opacity = 0.5 + l * 0.5; A.style.transform = "scale(" + (1 + l * 0.05) + ")"; }
      if (O) O.style.transform = "scale(" + (1 + l * 0.25) + ")";
      raf = requestAnimationFrame(loop);
    };
    loop();
    return () => cancelAnimationFrame(raf);
  }, [live]);
  return <canvas ref={c} className="w-full h-16" aria-hidden="true" />;
}

function TurnCard({ turn }) {
  const k = riskKind(turn.risk.level), R = RISK[k], col = emoColor(turn.emotion.label), tips = turn.reply.tips || [];
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="max-w-[92%] w-fit rounded-2xl bg-navy/10 dark:bg-white/10 px-4 py-3 text-sm space-y-2">
      {turn.reply.text && <p>{turn.reply.text}</p>}
      {tips.length > 0 && <ul className="space-y-1 text-[13px] opacity-90">{tips.map((t, i) => <li key={i} className="flex gap-2"><span aria-hidden="true">•</span><span>{t}</span></li>)}</ul>}
      <div className="flex flex-wrap gap-2 pt-1 text-xs">
        <span className="rounded-full px-2.5 py-1 font-medium" style={{ background: col + "33" }}>{cap(turn.emotion.label)} · {pct(turn.emotion.confidence)}%</span>
        <span className={"rounded-full px-2.5 py-1 font-medium " + R.chip}>Risk: {R.word} {trendArrow(turn.risk.trend)}</span>
        {turn.emotion.source === "speech" && <span className="rounded-full px-2.5 py-1 bg-navy/10 dark:bg-white/10">Speech emotion is only a rough hint from the tone</span>}
      </div>
    </motion.div>
  );
}

function Snapshot({ last }) {
  if (!last) return <p className="text-xs opacity-60 text-left w-full">Send a message or a voice note to see your emotion and risk here.</p>;
  const R = RISK[riskKind(last.risk.level)], col = emoColor(last.emotion.label), c = pct(last.emotion.confidence);
  return (
    <div className="w-full text-left text-sm space-y-3">
      <div>
        <div className="flex justify-between text-xs opacity-70"><span>Emotion</span><span>{c}% sure</span></div>
        <div className="font-display font-extrabold text-2xl">{cap(last.emotion.label)}</div>
        <div className="h-2 rounded-full bg-navy/10 dark:bg-white/10 overflow-hidden mt-1"><div className="h-full rounded-full transition-all duration-500" style={{ width: c + "%", background: col }} /></div>
      </div>
      <div>
        <div className="text-xs opacity-70">Risk level</div>
        <div className={"font-display font-extrabold text-2xl " + R.text}>{R.word} <span className="text-base">{trendArrow(last.risk.trend)} {trendWord(last.risk.trend)}</span></div>
        {last.risk.reasons.length > 0 && <ul className="mt-1 space-y-1 text-xs opacity-80">{last.risk.reasons.slice(0, 3).map((r, i) => <li key={i}>• {r}</li>)}</ul>}
      </div>
    </div>
  );
}

export default function Home({ full, setFull, msgs, busy, send, last, crisis, dismissCrisis, helplines, voice, analyse, user, restart, onNav, appName }) {
  const [inp, setInp] = useState(""), box = useRef(null), file = useRef(null);
  useEffect(() => { box.current && (box.current.scrollTop = box.current.scrollHeight); }, [msgs, busy]);
  const submit = () => { const t = inp.trim(); if (!t || busy) return; setInp(""); send(t); };
  const rec = voice.phase === "rec";
  return (
    <section id="chat" className={"text-navy dark:text-white " + (full ? "fixed inset-0 z-40 overflow-y-auto bg-gradient-to-b from-mist to-sand dark:from-[#16212d] dark:to-[#101923] pt-24 pb-6 px-4 md:px-6" : "relative overflow-hidden pt-36 pb-24 px-6")}>
      <div className="absolute -top-10 -left-24 w-[50rem] h-48 -rotate-[18deg] streak s1" />
      <div className="absolute top-1/3 -right-32 w-[48rem] h-44 rotate-[14deg] streak s2" />
      <div className={"relative mx-auto " + (full ? "max-w-7xl" : "max-w-6xl")}>
        <div className={full ? "hidden" : ""}>
          <p className="uppercase tracking-widest text-xs opacity-60">Final-year CSE project · Text + speech emotion analysis</p>
          <h1 className="font-display font-extrabold leading-[.9] tracking-tight mt-3" style={{ fontSize: "clamp(2.8rem,10vw,8rem)" }}>Feel heard.<br /><span className="opacity-35">Before it gets heavy.</span></h1>
          <p className="mt-5 max-w-xl opacity-70">Write how you feel or send a voice message. {appName} shows the emotion it hears, a simple risk level, and a calmer next step.</p>
        </div>
        {crisis && (
          <div role="alert" className="mt-8 rounded-3xl border border-red-400/50 bg-red-500/15 p-5">
            <div className="flex justify-between gap-3">
              <h2 className="font-display font-extrabold text-2xl">You are not alone.</h2>
              <button onClick={dismissCrisis} className="text-xs rounded-full border border-current/30 px-3 py-1 h-fit">Dismiss</button>
            </div>
            <p className="mt-2 text-sm">{crisis.message || "It sounds like things feel very heavy right now. Please reach out to someone you trust or a helpline. If you may be in danger, contact your local emergency number now."}</p>
            {helplines.length > 0 && (
              <ul className="mt-3 grid sm:grid-cols-2 gap-2 text-sm">{helplines.slice(0, 4).map((h, i) => (
                <li key={i} className="rounded-2xl bg-white/50 dark:bg-white/10 px-4 py-2"><b>{h.title}</b>{h.number && <span className="block font-display font-extrabold text-lg">{h.number}</span>}{h.detail && <span className="block text-xs opacity-70">{h.detail}</span>}</li>))}</ul>
            )}
            <div className="mt-3 flex gap-2 text-sm"><button onClick={() => onNav("breathe")} className="rounded-full bg-navy text-white dark:bg-steel px-4 py-2">Try a breathing exercise</button><button onClick={() => onNav("resources")} className="rounded-full border border-current/30 px-4 py-2">All support options</button></div>
          </div>
        )}
        <div className={(full ? "mt-0 " : "mt-10 ") + "grid md:grid-cols-5 gap-6"}>
          <div className={"glass rounded-3xl p-5 md:col-span-3 flex flex-col " + (full ? "h-[calc(100dvh-8rem)]" : "h-[34rem]")}>
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm opacity-60">Chat · {user}</span>
              <div className="flex gap-2">
                <button onClick={restart} className="text-xs rounded-full border border-navy/20 dark:border-white/20 px-3 py-1.5">Start over</button>
                <button onClick={() => setFull((x) => !x)} className="text-xs rounded-full border border-navy/20 dark:border-white/20 px-3 py-1.5">{full ? "Exit full screen ✕" : "Full screen ⤢"}</button>
              </div>
            </div>
            <div ref={box} className="scroll flex-1 overflow-y-auto pr-1 space-y-3" aria-live="polite">
              <AnimatePresence initial={false}>
                {msgs.map((m, i) => m.r === "a" ? <TurnCard key={i} turn={m.turn} /> : m.r === "e" ? (
                  <div key={i} role="alert" className="max-w-[92%] w-fit rounded-2xl bg-red-500/15 border border-red-400/40 px-4 py-3 text-sm">{m.t}<button onClick={restart} className="ml-3 underline">Start over</button></div>
                ) : (
                  <motion.div key={i} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className={"max-w-[85%] w-fit rounded-2xl px-4 py-2.5 text-sm " + (m.r === "u" ? "ml-auto bg-navy text-white dark:bg-steel" : "bg-navy/10 dark:bg-white/10")}>{m.t}</motion.div>
                ))}
              </AnimatePresence>
              {busy && <div className="bg-navy/10 dark:bg-white/10 rounded-2xl px-4 py-2.5 text-sm w-16 animate-pulse" aria-label="Thinking">···</div>}
            </div>
            <div className="mt-3 flex gap-2">
              <input value={inp} onFocus={() => setFull(true)} onChange={(e) => setInp(e.target.value)} onKeyDown={(e) => e.key === "Enter" && submit()} disabled={busy}
                placeholder="How are you feeling?" aria-label="Message" className="flex-1 bg-navy/10 dark:bg-white/10 rounded-full px-5 py-3 text-sm outline-none placeholder:text-navy/40 dark:placeholder:text-white/40 focus:ring-2 ring-steel" />
              <button onClick={submit} disabled={busy || !inp.trim()} className="rounded-full bg-navy dark:bg-steel text-white px-6 text-sm font-semibold disabled:opacity-50">Send</button>
            </div>
          </div>

          <div className="md:col-span-2 relative">
            <div ref={voice.auraRef} className={"aura" + (rec ? " on" : "")} />
            <div className="glass relative rounded-3xl p-6 h-full flex flex-col items-center text-center">
              <div ref={voice.orbRef} className={"orb w-20 h-20 rounded-full shadow-2xl" + (rec ? " live" : "")} />
              <div className="mt-4 font-display font-extrabold text-2xl">{rec ? "Listening…" : "Send a voice message"}</div>
              <p className="text-xs opacity-60 mt-1 min-h-[2rem]">{voice.error || (rec ? "Speak naturally, then tap stop." : voice.phase === "ready" ? "Listen back, then analyse it." : "Record, or upload a short audio file.")}</p>
              <div className="w-full mt-2"><Wave voice={voice} /></div>
              {voice.phase === "ready" && voice.data && <audio controls src={voice.data.url} className="w-full mt-2 h-10" />}
              <div className="mt-3 flex flex-wrap justify-center gap-2">
                {voice.phase === "idle" && <button onClick={voice.start} disabled={busy} className="rounded-full bg-navy text-white dark:bg-white dark:text-[#101923] px-6 py-2.5 text-sm font-semibold">Record</button>}
                {rec && <button onClick={voice.stop} className="rounded-full bg-red-500 text-white px-6 py-2.5 text-sm font-semibold">Stop</button>}
                {voice.phase === "ready" && <><button onClick={analyse} disabled={busy} className="rounded-full bg-navy text-white dark:bg-steel px-6 py-2.5 text-sm font-semibold disabled:opacity-50">Analyse voice message</button><button onClick={voice.discard} className="rounded-full border border-navy/20 dark:border-white/20 px-4 py-2.5 text-sm">Discard</button></>}
                {voice.phase !== "rec" && <button onClick={() => file.current && file.current.click()} className="rounded-full border border-navy/20 dark:border-white/20 px-4 py-2.5 text-sm">Upload audio</button>}
                <input ref={file} type="file" accept="audio/*,.wav" className="hidden" aria-label="Upload an audio file" onChange={(e) => { voice.pick(e.target.files && e.target.files[0]); e.target.value = ""; }} />
              </div>
              <div className="w-full mt-6 border-t border-navy/10 dark:border-white/10 pt-4"><Snapshot last={last} /></div>
            </div>
          </div>
        </div>
        <p className="mt-5 text-xs opacity-60 max-w-2xl">Support tool, not a diagnosis. Only the emotion and risk level are saved, never your text or recording.</p>
      </div>
    </section>
  );
}
