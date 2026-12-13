export const BUILD = "UI build 4 · 13 Dec 2026";
export const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
const PAL = ["#7FA6BA", "#E3B567", "#6C7FA3", "#D98E5F", "#C4605B", "#8FB996", "#B08BBB"];
const KNOWN = { calm: PAL[0], neutral: PAL[0], joy: PAL[1], happy: PAL[1], happiness: PAL[1], sadness: PAL[2], sad: PAL[2], anxiety: PAL[3], fear: PAL[3], anger: PAL[4], angry: PAL[4], disgust: PAL[5], surprise: PAL[6] };
export const emoColor = (l) => KNOWN[(l || "").toLowerCase()] || PAL[[...(l || "x")].reduce((a, c) => a + c.charCodeAt(0), 0) % PAL.length];
export const riskKind = (lv) => { const s = (lv || "").toLowerCase(); return s.startsWith("h") ? "high" : s.startsWith("m") ? "moderate" : "low"; };
export const RISK = {
  low: { word: "Low", chip: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300", text: "text-emerald-600 dark:text-emerald-400" },
  moderate: { word: "Moderate", chip: "bg-amber-500/20 text-amber-800 dark:text-amber-300", text: "text-amber-600 dark:text-amber-400" },
  high: { word: "High", chip: "bg-red-500/15 text-red-700 dark:text-red-300", text: "text-red-600 dark:text-red-400" },
};
export const trendArrow = (t) => { const s = (t || "").toLowerCase(); return /ris|up|increas|worsen/.test(s) ? "▲" : /fall|down|decreas|improv|lower/.test(s) ? "▼" : "▶"; };
export const trendWord = (t) => { const a = trendArrow(t); return a === "▲" ? "rising" : a === "▼" ? "falling" : "steady"; };
export const pct = (c) => Math.round((c > 1 ? c : c * 100) || 0);
export const fmtDate = (iso) => { const d = new Date(iso); return isNaN(d) ? "" : d.toLocaleDateString(undefined, { day: "numeric", month: "short" }); };
export const fmtTime = (iso) => { const d = new Date(iso); return isNaN(d) ? "" : d.toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }); };
export const smooth = (p) => p.reduce((d, pt, i, a) => {
  if (!i) return "M" + pt[0].toFixed(1) + "," + pt[1].toFixed(1);
  const q = a[i - 1], c = a[i - 2] || q, n = a[i + 1] || pt;
  return d + "C" + [q[0] + (pt[0] - c[0]) / 6, q[1] + (pt[1] - c[1]) / 6, pt[0] - (n[0] - q[0]) / 6, pt[1] - (n[1] - q[1]) / 6, pt[0], pt[1]].map((x) => x.toFixed(1)).join(" ");
}, "");
