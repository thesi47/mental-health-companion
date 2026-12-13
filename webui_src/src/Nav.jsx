import React, { useState, useEffect } from "react";
import { motion } from "framer-motion";

const ITEMS = [["chat", "Chat"], ["how", "How it works"], ["breathe", "Breathe"], ["insights", "Insights"], ["resources", "Resources"]];

export default function Nav({ brand, mode, setMode, night, recording, onVoice, onNav, full, demos, onDemo, onModel, onDelete, onSwitchUser }) {
  const [act, setAct] = useState("chat"), [hp, setHp] = useState(null), [pop, setPop] = useState(null);
  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && setAct(e.target.id)), { rootMargin: "-45% 0px -50% 0px" });
    ITEMS.forEach(([id]) => { const el = document.getElementById(id); el && io.observe(el); });
    return () => io.disconnect();
  }, []);
  const over = (e) => setHp({ l: e.currentTarget.offsetLeft, w: e.currentTarget.offsetWidth });
  const it = "ni relative z-10 shrink-0 rounded-full px-3.5 py-2 text-sm font-medium ";
  const cur = full ? "chat" : act;
  const menu = (items) => (
    <>
      <div className="fixed inset-0 z-[55]" onClick={() => setPop(null)} />
      <div role="menu" className="lg fixed left-1/2 -translate-x-1/2 z-[60] rounded-3xl p-2 min-w-[14rem] max-w-[92vw]" style={{ top: "calc(env(safe-area-inset-top,0px) + 4.75rem)" }}>
        {items.map(([label, fn]) => (
          <button key={label} role="menuitem" onClick={() => { setPop(null); fn(); }} className="block w-full text-left rounded-2xl px-4 py-2.5 text-sm hover:bg-navy/10 dark:hover:bg-white/10">{label}</button>
        ))}
      </div>
    </>
  );
  return (
    <div className="fixed inset-x-0 z-50 flex justify-center px-3 pointer-events-none" style={{ top: "calc(env(safe-area-inset-top,0px) + .75rem)" }}>
      <motion.nav aria-label="Main" initial={{ y: -30, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ duration: 0.6 }}
        onMouseLeave={() => setHp(null)} className="liquid pointer-events-auto flex items-center gap-1 rounded-full p-1.5 max-w-full overflow-x-auto no-scrollbar text-navy dark:text-slate-100">
        <span className="hp-pill absolute top-1.5 bottom-1.5 rounded-full pointer-events-none" style={{ left: hp ? hp.l : 0, width: hp ? hp.w : 0, opacity: hp ? 1 : 0 }} />
        <a href="#chat" onClick={(e) => { e.preventDefault(); onNav("chat"); }} className="shrink-0 font-display font-extrabold text-lg px-3 text-navy dark:text-white">{brand}</a>
        {ITEMS.map(([id, label]) => (
          <a key={id} href={"#" + id} onClick={(e) => { e.preventDefault(); onNav(id); }} onMouseEnter={over}
            className={it + (cur === id ? "bg-navy text-white dark:bg-steel shadow-md" : "")}>{label}</a>
        ))}
        <button onClick={onVoice} onMouseEnter={over} className={it + (recording ? "bg-red-500 text-white" : "")}>{recording ? "● Stop voice" : "Voice"}</button>
        <button onClick={() => setPop(pop === "demo" ? null : "demo")} onMouseEnter={over} aria-haspopup="menu" className={it}>Demo ▾</button>
        <button onClick={() => setPop(pop === "more" ? null : "more")} onMouseEnter={over} aria-haspopup="menu" className={it}>More ▾</button>
        <button onClick={() => setMode((m) => (m === "auto" ? "day" : m === "day" ? "night" : "auto"))} onMouseEnter={over} className={it} aria-label="Change day or night mode">
          {mode === "auto" ? "Auto · " : ""}{night ? "☾ Night" : "☀ Day"}
        </button>
      </motion.nav>
      {pop === "demo" && <div className="pointer-events-auto">{menu(demos.map((d) => [d.label, () => onDemo(d.id)]))}</div>}
      {pop === "more" && <div className="pointer-events-auto">{menu([["Model results ↗", onModel], ["Change nickname", onSwitchUser], ["Delete my data", onDelete]])}</div>}
    </div>
  );
}
