// Talks to Streamlit (custom-component protocol) or, when opened on its own, to a tiny mock backend.
export const embedded = typeof window !== "undefined" && window.parent !== window;
const pending = new Map();
let seq = 0;
const post = (type, data = {}) => window.parent.postMessage({ isStreamlitMessage: true, type, ...data }, "*");

export function connect(onBoot) {
  if (!embedded) { onBoot(MOCK_BOOT); return () => {}; }
  let booted = false;
  const onMsg = (e) => {
    const d = e.data;
    if (!d || d.type !== "streamlit:render") return;
    const args = d.args || {};
    const r = args.response;
    if (r && pending.has(r.id)) {
      const { resolve, reject, timer } = pending.get(r.id);
      clearTimeout(timer); pending.delete(r.id);
      r.ok === false ? reject(new Error(r.error || "Something went wrong.")) : resolve(r);
    }
    if (!booted) { booted = true; onBoot(args.boot || {}); }
  };
  window.addEventListener("message", onMsg);
  post("streamlit:componentReady", { apiVersion: 1 });
  post("streamlit:setFrameHeight", { height: 800 });
  return () => window.removeEventListener("message", onMsg);
}

let chain = Promise.resolve();
export function call(action, payload = {}) {
  if (!embedded) return mockCall(action, payload);
  // one request at a time: Streamlit only keeps the latest component value
  const run = () => new Promise((resolve, reject) => {
    const id = Date.now() * 1000 + (++seq % 1000);
    const timer = setTimeout(() => { pending.delete(id); reject(new Error("The app took too long to answer. Please try again.")); }, 90000);
    pending.set(id, { resolve, reject, timer });
    post("streamlit:setComponentValue", { value: { id, action, payload }, dataType: "json" });
  });
  const p = chain.then(run, run);
  chain = p.catch(() => {});
  return p;
}

/* ---------- standalone preview backend (double-click index.html) ---------- */
const MOCK_BOOT = {
  app_name: "Serein", disclaimer: "This is a support tool, not a medical diagnosis.", user: null,
  mock: { text: true, speech: true, risk: true, chatbot: true, db: true },
  helplines: [], exercises: [{ title: "5-4-3-2-1 grounding", steps: ["Name 5 things you can see", "4 you can touch", "3 you can hear", "2 you can smell", "1 you can taste"] }],
  demos: [{ id: "calm", label: "Calm start" }, { id: "sad", label: "Sad sequence (risk rises)" }, { id: "crisis", label: "Crisis phrase (alert banner)" }],
};
let mockRisk = 0.2; const mockHist = [];
const now = () => new Date().toISOString();
function mockTurn(text) {
  const t = (text || "voice").toLowerCase();
  const crisis = /want to die|end it all|hurt myself/.test(t);
  const sad = /sad|alone|empty|hopeless|tired|cry/.test(t), anx = /anxious|worry|exam|stress|panic/.test(t);
  mockRisk = crisis ? 0.95 : Math.min(0.9, Math.max(0.08, mockRisk + (sad || anx ? 0.18 : -0.08)));
  const emotion = sad ? "sadness" : anx ? "anxiety" : /great|happy|good/.test(t) ? "joy" : "calm";
  const level = mockRisk >= 0.65 ? "high" : mockRisk >= 0.35 ? "moderate" : "low";
  const turn = { emotion: { label: emotion, confidence: 0.78, source: text ? "text" : "speech" },
    risk: { score: mockRisk, level, trend: sad || anx ? "rising" : "stable", reasons: ["Preview mode: fake data"] },
    crisis: { is_crisis: crisis, message: "" }, reply: { text: "Thanks for sharing that. (preview reply)", tips: ["Take three slow breaths", "Drink some water"] }, timestamp: now() };
  mockHist.push({ timestamp: turn.timestamp, emotion, confidence: 0.78, risk_score: mockRisk, risk_level: level, source: turn.emotion.source });
  return turn;
}
const DEMO = { calm: ["I had a nice walk today."], sad: ["I'm a bit tired.", "I feel sad and alone.", "I feel empty and hopeless."], crisis: ["I want to die."] };
function mockCall(action, p) {
  const wait = (v, ms = 500) => new Promise((r) => setTimeout(() => r({ ok: true, ...v }), ms));
  if (action === "login") return wait({ user_id: p.nickname });
  if (action === "send") return wait({ turn: mockTurn(p.text) });
  if (action === "demo") return wait({ turns: (DEMO[p.id] || DEMO.calm).map((t) => ({ text: t, turn: mockTurn(t) })) });
  if (action === "history") {
    if (!mockHist.length) for (let i = 14; i > 0; i--) mockHist.push({ timestamp: new Date(Date.now() - i * 864e5).toISOString(), emotion: ["calm", "joy", "sadness", "anxiety"][i % 4], confidence: 0.7, risk_score: 0.15 + ((i * 37) % 50) / 100, risk_level: "low", source: "text" });
    return wait({ records: mockHist.slice(-60) }, 200);
  }
  if (action === "delete") { mockHist.length = 0; return wait({ deleted: true }); }
  return wait({});
}
