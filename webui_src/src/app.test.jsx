import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, cleanup, within } from "@testing-library/react";

const BOOT = { app_name: "Serein", disclaimer: "Not a medical diagnosis.", user: null,
  mock: { text: true }, helplines: [{ title: "Helpline A", number: "1234", detail: "24 hours" }], exercises: [{ title: "Grounding", steps: ["See 5 things"] }],
  demos: [{ id: "sad", label: "Sad sequence (risk rises)" }, { id: "crisis", label: "Crisis phrase (alert banner)" }] };
const TURN = (o = {}) => ({ emotion: { label: "sadness", confidence: 0.78, source: "text" }, risk: { score: 0.5, level: "moderate", trend: "rising", reasons: ["Several heavy messages in a row"] },
  crisis: { is_crisis: false, message: "" }, reply: { text: "That sounds heavy.", tips: ["Take three slow breaths"] }, timestamp: new Date().toISOString(), ...o });
const REC = (d, e, s, l) => ({ timestamp: new Date(Date.now() - d * 864e5).toISOString(), emotion: e, confidence: 0.7, risk_score: s, risk_level: l, source: "text" });
let handlers;
vi.mock("./bridge", () => ({ embedded: false, connect: (cb) => { cb(BOOT); return () => {}; }, call: (a, p) => handlers[a] ? handlers[a](p) : Promise.resolve({ ok: true }) }));
import App from "./App.jsx";

async function login() {
  render(<App />);
  fireEvent.change(await screen.findByLabelText("Nickname"), { target: { value: "sam" } });
  fireEvent.click(screen.getByText("Start"));
  await waitFor(() => expect(screen.queryByLabelText("Nickname")).toBeNull());
}
beforeEach(() => {
  cleanup(); localStorage.clear(); sessionStorage.clear();
  handlers = {
    login: vi.fn(async (p) => { if (!p.nickname.trim()) throw new Error("Please type a nickname."); return { ok: true, user_id: p.nickname }; }),
    send: vi.fn(async () => ({ ok: true, turn: TURN() })),
    history: vi.fn(async () => ({ ok: true, records: [REC(3, "sadness", 0.5, "moderate"), REC(2, "calm", 0.2, "low"), REC(1, "sadness", 0.7, "high")] })),
    delete: vi.fn(async () => ({ ok: true, deleted: true })),
    demo: vi.fn(async () => ({ ok: true, turns: [{ text: "I want to die", turn: TURN({ crisis: { is_crisis: true, message: "" } }) }] })),
  };
});

describe("Serein UI", () => {
  it("asks for a nickname and shows the backend's friendly error", async () => {
    render(<App />);
    fireEvent.click(await screen.findByText("Start"));
    expect((await screen.findByRole("alert")).textContent).toContain("Please type a nickname.");
    fireEvent.change(screen.getByLabelText("Nickname"), { target: { value: "sam" } });
    fireEvent.click(screen.getByText("Start"));
    await waitFor(() => expect(screen.queryByLabelText("Nickname")).toBeNull());
    expect(handlers.login).toHaveBeenLastCalledWith({ nickname: "sam" });
  });

  it("sends a message and shows emotion, risk word with arrow, reply and tips", async () => {
    await login();
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "I feel sad" } });
    fireEvent.click(screen.getByText("Send"));
    await screen.findByText("That sounds heavy.");
    expect(handlers.send).toHaveBeenCalledWith({ text: "I feel sad" });
    expect(screen.getAllByText("Sadness · 78%").length).toBeGreaterThan(0);
    expect(document.body.textContent).toContain("Risk: Moderate ▲");
    expect(screen.getByText("Take three slow breaths")).toBeTruthy();
  });

  it("shows the crisis banner with helplines for a crisis demo", async () => {
    await login();
    fireEvent.click(screen.getByText("Demo ▾"));
    fireEvent.click(screen.getByText("Crisis phrase (alert banner)"));
    const banner = await screen.findByText("You are not alone.", {}, { timeout: 4000 });
    expect(banner).toBeTruthy();
    expect(document.body.textContent).toContain("Helpline A");
  });

  it("selecting Chat goes full screen and Esc leaves it", async () => {
    await login();
    const sec = document.getElementById("chat");
    expect(sec.className).not.toContain("fixed");
    fireEvent.click(screen.getByText("Chat", { selector: "nav a" }));
    expect(document.getElementById("chat").className).toContain("fixed inset-0");
    fireEvent.keyDown(window, { key: "Escape" });
    expect(document.getElementById("chat").className).not.toContain("fixed");
  });

  it("dashboard shows history and the date filter reloads it", async () => {
    await login();
    await waitFor(() => expect(document.body.textContent).toContain("Recent check-ins"));
    expect(handlers.history).toHaveBeenCalledWith({ days: 30 });
    fireEvent.click(screen.getByText("7 days"));
    await waitFor(() => expect(handlers.history).toHaveBeenCalledWith({ days: 7 }));
  });

  it("delete needs the tick box, then calls the backend", async () => {
    await login();
    fireEvent.click(screen.getAllByText("Delete my data")[0]);
    const dlg = screen.getByRole("dialog", { name: "Delete my data" });
    const btn = within(dlg).getByText("Delete everything");
    expect(btn.disabled).toBe(true);
    fireEvent.click(within(dlg).getByRole("checkbox"));
    expect(btn.disabled).toBe(false);
    fireEvent.click(btn);
    await waitFor(() => expect(handlers.delete).toHaveBeenCalled());
    await screen.findByText("All your saved data was deleted.");
  });

  it("a backend error becomes a friendly red message with Start over", async () => {
    await login();
    handlers.send = vi.fn(async () => { throw new Error("That feature is not ready yet."); });
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "hello" } });
    fireEvent.click(screen.getByText("Send"));
    const alert = await screen.findByText(/That feature is not ready yet\./);
    expect(alert.closest("[role=alert]")).toBeTruthy();
    fireEvent.click(within(alert.closest("[role=alert]")).getByText("Start over"));
    await waitFor(() => expect(document.body.textContent).not.toContain("That feature is not ready yet."));
  });

  it("night mode toggles the dark class", async () => {
    await login();
    for (let i = 0; i < 3; i++) fireEvent.click(document.querySelector('[aria-label="Change day or night mode"]'));
    expect(["auto", "day", "night"]).toContain(localStorage.getItem("ui-mode"));
    fireEvent.click(document.querySelector('[aria-label="Change day or night mode"]'));
    fireEvent.click(document.querySelector('[aria-label="Change day or night mode"]'));
    expect(document.documentElement.classList.contains("dark")).toBe(localStorage.getItem("ui-mode") === "night" || (localStorage.getItem("ui-mode") === "auto" && (new Date().getHours() < 6 || new Date().getHours() >= 18)));
  });
});

describe("scrolling", () => {
  it("the page scrolls inside its own container (Streamlit frames cannot scroll)", async () => {
    await login();
    const sc = document.getElementById("scroller");
    expect(sc.className).toContain("overflow-y-auto");
    fireEvent.click(screen.getByText("Chat", { selector: "nav a" }));
    expect(sc.style.overflowY).toBe("hidden");
    fireEvent.keyDown(window, { key: "Escape" });
    expect(sc.style.overflowY).toBe("auto");
    fireEvent.click(screen.getByText("Insights", { selector: "nav a" }));
    await waitFor(() => expect(Element.prototype.scrollIntoView).toHaveBeenCalled());
  });
});

describe("scroll buttons", () => {
  it("have up/down buttons that scroll the page container", async () => {
    await login();
    fireEvent.click(screen.getByLabelText("Scroll down"));
    expect(Element.prototype.scrollBy).toHaveBeenCalled();
    expect(document.body.textContent).toContain("UI build 4");
  });
});
