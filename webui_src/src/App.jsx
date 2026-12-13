import React, { useState, useEffect, useRef, useCallback } from "react";
import { connect, call } from "./bridge";
import { openMic, toWav, toB64 } from "./audio";
import { BUILD } from "./util";
import Nav from "./Nav";
import Home from "./Home";
import { Bento, Breathe, Insights, Resources, Footer } from "./Sections";

const store = { get: (k) => { try { return sessionStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { v == null ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, v); } catch (e) {} } };

function useTheme() {
  const [mode, setMode] = useState(() => { try { return localStorage.getItem("ui-mode") || "auto"; } catch (e) { return "auto"; } });
  const [tick, setTick] = useState(0);
  useEffect(() => { const id = setInterval(() => setTick((t) => t + 1), 60000); return () => clearInterval(id); }, []);
  const h = new Date().getHours(), night = mode === "night" || (mode === "auto" && (h < 6 || h >= 18));
  useEffect(() => { document.documentElement.classList.toggle("dark", night); try { localStorage.setItem("ui-mode", mode); } catch (e) {} }, [mode, night, tick]);
  return [mode, setMode, night];
}

function useVoice() {
  const [phase, setPhase] = useState("idle"), [data, setData] = useState(null), [error, setError] = useState("");
  const mic = useRef(null), analyserRef = useRef(null), auraRef = useRef(null), orbRef = useRef(null);
  const start = async () => {
    setError("");
    try { const m = await openMic(); mic.current = m; analyserRef.current = m.analyser; setPhase("rec"); }
    catch (e) { setError("The microphone is not available. You can upload an audio file instead."); }
  };
  const stop = async () => {
    if (!mic.current) return;
    const r = await mic.current.stop(); mic.current = null; analyserRef.current = null;
    setData({ ...r, url: URL.createObjectURL(r.blob) }); setPhase("ready");
  };
  const pick = (file) => { if (!file) return; setError(""); setData({ blob: file, seconds: null, url: URL.createObjectURL(file) }); setPhase("ready"); };
  const discard = () => { if (data && data.url) URL.revokeObjectURL(data.url); setData(null); setPhase("idle"); };
  useEffect(() => () => { mic.current && mic.current.cancel(); }, []);
  return { phase, data, error, analyserRef, auraRef, orbRef, start, stop, pick, discard };
}

const GREETING = (name) => ({ r: "g", t: "Hi, I’m " + name + ". Tell me how today feels. You can write it, or send a voice message." });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export default function App() {
  const [mode, setMode, night] = useTheme();
  const [boot, setBoot] = useState(null);
  const [user, setUser] = useState(() => store.get("nick"));
  const [nick, setNick] = useState(""), [gateErr, setGateErr] = useState("");
  const [msgs, setMsgs] = useState([]), [busy, setBusy] = useState(false), [last, setLast] = useState(null), [crisis, setCrisis] = useState(null);
  const [hist, setHist] = useState([]), [days, setDays] = useState(30), [loadingHist, setLoadingHist] = useState(false);
  const [full, setFull] = useState(false), [confirm, setConfirm] = useState(false), [ticked, setTicked] = useState(false), [toast, setToast] = useState("");
  const voice = useVoice();

  useEffect(() => { console.log(BUILD); return connect(setBoot); }, []);
  const name = (boot && boot.app_name) || "Serein";
  useEffect(() => { if (boot && !user && boot.user) { setUser(boot.user); store.set("nick", boot.user); } }, [boot]);
  useEffect(() => { if (boot) setMsgs((m) => (m.length ? m : [GREETING(name)])); }, [boot]);
  useEffect(() => { if (boot) document.title = name; }, [boot]);
  useEffect(() => { const s = document.getElementById("scroller"); s && s.focus({ preventScroll: true }); }, [boot, user]);  // so PageDown / arrow keys scroll

  const flash = (t) => { setToast(t); setTimeout(() => setToast(""), 3500); };
  const loadHist = useCallback(async (d) => {
    if (!user) return;
    setLoadingHist(true);
    try { const r = await call("history", { days: d }); setHist(r.records || []); } catch (e) { setHist([]); } finally { setLoadingHist(false); }
  }, [user]);
  useEffect(() => { loadHist(days); }, [user, days]);

  // lock page scroll while the chat is full screen, Esc leaves it
  useEffect(() => {
    const sc = document.getElementById("scroller"); if (sc) sc.style.overflowY = full ? "hidden" : "auto";
    const k = (e) => e.key === "Escape" && (setFull(false), setConfirm(false));
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, [full]);

  // soft light that follows the pointer over every glass block
  useEffect(() => {
    if (!window.matchMedia || !window.matchMedia("(hover:hover)").matches) return;
    const g = document.querySelector(".cglow"); let raf = 0, ev = null;
    const run = () => {
      raf = 0; const e = ev;
      if (g) { g.style.setProperty("--gx", e.clientX + "px"); g.style.setProperty("--gy", e.clientY + "px"); }
      const el = e.target.closest && e.target.closest(".lg,.lg-navy,.glass,.liquid");
      if (el) { const r = el.getBoundingClientRect(); el.style.setProperty("--mx", e.clientX - r.left + "px"); el.style.setProperty("--my", e.clientY - r.top + "px"); }
    };
    const mv = (e) => { ev = e; if (!raf) raf = requestAnimationFrame(run); };
    window.addEventListener("pointermove", mv, { passive: true }); return () => window.removeEventListener("pointermove", mv);
  }, []);

  const addTurn = (turn) => {
    setMsgs((m) => [...m, { r: "a", turn }]); setLast(turn);
    if (turn.crisis && turn.crisis.is_crisis) setCrisis(turn.crisis);
  };
  const run = async (payload, userMsg) => {
    if (busy) return;
    setMsgs((m) => [...m, userMsg]); setBusy(true);
    try { const r = await call("send", payload); addTurn(r.turn); loadHist(days); }
    catch (e) { setMsgs((m) => [...m, { r: "e", t: e.message }]); }
    finally { setBusy(false); }
  };
  const send = (text) => run({ text }, { r: "u", t: text });
  const analyse = async () => {
    if (!voice.data || busy) return;
    const src = voice.data; setBusy(true);
    try {
      const w = await toWav(src.blob), b64 = await toB64(w.blob);
      voice.discard(); setBusy(false);
      await run({ audio_b64: b64 }, { r: "u", t: "Voice message (" + Math.max(1, Math.round(w.seconds)) + " s)" });
    } catch (e) { setBusy(false); setMsgs((m) => [...m, { r: "e", t: "I could not read that audio file. Please try a short .wav recording." }]); }
  };
  const runDemo = async (id) => {
    setFull(true); setBusy(true);
    try {
      const r = await call("demo", { id });
      for (const it of r.turns || []) { setMsgs((m) => [...m, { r: "u", t: it.text }]); await wait(500); addTurn(it.turn); await wait(700); }
      loadHist(days);
    } catch (e) { setMsgs((m) => [...m, { r: "e", t: e.message }]); } finally { setBusy(false); }
  };
  const restart = () => { setMsgs([GREETING(name)]); setLast(null); setCrisis(null); };
  const login = async () => {
    setGateErr("");
    try { const r = await call("login", { nickname: nick }); setUser(r.user_id); store.set("nick", r.user_id); setNick(""); }
    catch (e) { setGateErr(e.message); }
  };
  const doDelete = async () => {
    try { await call("delete", {}); setConfirm(false); setTicked(false); setHist([]); restart(); flash("All your saved data was deleted."); loadHist(days); }
    catch (e) { flash(e.message); }
  };
  const onNav = (id) => {
    if (id === "chat") { setFull(true); return; }
    setFull(false);
    setTimeout(() => { const el = document.getElementById(id); el && el.scrollIntoView({ behavior: "smooth" }); }, 60);
  };
  const onVoice = () => { setFull(true); voice.phase === "rec" ? voice.stop() : voice.phase === "idle" && voice.start(); };
  const switchUser = () => { setUser(null); store.set("nick", null); setHist([]); setLast(null); setCrisis(null); setMsgs([GREETING(name)]); };

  const scrollPage = (dir) => { const s = document.getElementById("scroller"); s && s.scrollBy({ top: dir * window.innerHeight * 0.8, behavior: "smooth" }); };
  if (!boot) return <div className="min-h-screen flex items-center justify-center text-sm opacity-70">Loading…</div>;
  return (
    <div id="scroller" tabIndex={-1} className="fixed inset-0 overflow-y-auto overflow-x-hidden outline-none" style={{ scrollBehavior: "smooth" }}>
      <div className="fixed inset-0 -z-10 overflow-hidden pointer-events-none"><div className="absolute -top-32 -left-32 w-[40rem] h-[40rem] blob b1" /><div className="absolute top-1/3 -right-40 w-[38rem] h-[38rem] blob b2" /><div className="absolute -bottom-40 left-1/4 w-[34rem] h-[34rem] blob b3" /><div className="cglow" /></div>
      <Nav brand={name} mode={mode} setMode={setMode} night={night} recording={voice.phase === "rec"} onVoice={onVoice} onNav={onNav} full={full}
        demos={boot.demos || []} onDemo={runDemo} onModel={() => call("switch", { page: "model_results" }).catch(() => {})} onDelete={() => setConfirm(true)} onSwitchUser={switchUser} />
      <Home full={full} setFull={setFull} msgs={msgs} busy={busy} send={send} last={last} crisis={crisis} dismissCrisis={() => setCrisis(null)}
        helplines={boot.helplines || []} voice={voice} analyse={analyse} user={user || "guest"} restart={restart} onNav={onNav} appName={name} />
      <Bento />
      <Breathe />
      <Insights hist={hist} days={days} setDays={setDays} loading={loadingHist} last={last} />
      <Resources helplines={boot.helplines || []} exercises={boot.exercises || []} onNav={onNav} onDelete={() => setConfirm(true)} />
      <Footer disclaimer={boot.disclaimer || ""} mock={boot.mock} />

      {!user && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-sand/80 dark:bg-[#101923]/85 backdrop-blur-md" role="dialog" aria-modal="true" aria-label="Choose a nickname">
          <div className="lg rounded-3xl p-8 w-full max-w-md text-navy dark:text-white">
            <h2 className="font-display font-extrabold text-4xl leading-none">Welcome to {name}.</h2>
            <p className="mt-3 text-sm opacity-75">Choose a nickname. Please do not use your real name. Use the same nickname next time to see your mood history.</p>
            <input autoFocus value={nick} onChange={(e) => setNick(e.target.value)} onKeyDown={(e) => e.key === "Enter" && login()} maxLength={40} placeholder="Nickname" aria-label="Nickname"
              className="mt-5 w-full bg-navy/10 dark:bg-white/10 rounded-full px-5 py-3 text-sm outline-none focus:ring-2 ring-steel placeholder:text-navy/40 dark:placeholder:text-white/40" />
            {gateErr && <p role="alert" className="mt-2 text-sm text-red-600 dark:text-red-300">{gateErr}</p>}
            <button onClick={login} className="mt-4 w-full rounded-full bg-navy dark:bg-steel text-white py-3 font-semibold">Start</button>
            <p className="mt-4 text-xs opacity-60">Support tool, not a diagnosis.</p>
          </div>
        </div>
      )}
      {confirm && (
        <div className="fixed inset-0 z-[80] flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm" role="dialog" aria-modal="true" aria-label="Delete my data">
          <div className="lg rounded-3xl p-8 w-full max-w-md text-navy dark:text-white">
            <h2 className="font-display font-extrabold text-3xl leading-none">Delete my data</h2>
            <p className="mt-3 text-sm opacity-80">This removes everything saved under your nickname: your mood history and check-ins. It cannot be undone.</p>
            <label className="mt-5 flex gap-3 items-start text-sm"><input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} className="mt-1" /><span>I understand that this deletes all my saved data.</span></label>
            <div className="mt-6 flex gap-3 justify-end">
              <button onClick={() => { setConfirm(false); setTicked(false); }} className="rounded-full border border-navy/20 dark:border-white/20 px-5 py-2.5 text-sm">Cancel</button>
              <button onClick={doDelete} disabled={!ticked} className="rounded-full bg-red-600 text-white px-5 py-2.5 text-sm font-semibold disabled:opacity-40">Delete everything</button>
            </div>
          </div>
        </div>
      )}
      {user && !full && (
        <div className="fixed right-4 bottom-4 z-[45] flex flex-col gap-2">
          {[["Scroll up", "↑", -1], ["Scroll down", "↓", 1]].map(([l, s, d]) => (
            <button key={l} aria-label={l} title={l} onMouseDown={(e) => e.preventDefault()} onClick={() => scrollPage(d)} className="lg rounded-full w-11 h-11 text-lg text-navy dark:text-white">{s}</button>
          ))}
        </div>
      )}
      {toast && <div role="status" className="fixed bottom-6 left-1/2 -translate-x-1/2 z-[90] lg rounded-full px-6 py-3 text-sm text-navy dark:text-white">{toast}</div>}
    </div>
  );
}
