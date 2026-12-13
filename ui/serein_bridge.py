"""Python side of the web UI.

The page itself is a Streamlit custom component (ui/serein/dist/index.html). It never talks to
the models directly: every action (login, send, demo, history, delete, switch) comes here, runs the
real functions in src/services.py (contract v1) and goes back as plain JSON.

No business logic lives here. Errors the user can cause arrive as ServiceError and are shown as the
friendly message; anything else is logged to the terminal and shown as a generic message.
"""
from __future__ import annotations

import base64
import binascii
import dataclasses
import importlib
import logging
import uuid
from datetime import date, datetime
from enum import Enum
from pathlib import Path

log = logging.getLogger("serein_bridge")
DIST = Path(__file__).resolve().parent / "serein" / "dist"
MAX_AUDIO_BYTES = 25 * 1024 * 1024
GENERIC_ERROR = "Something went wrong. Please try again."
NO_NICKNAME = "Please choose a nickname first."
BAD_NICKNAME = "Please type a nickname (no real names)."
MODEL_PAGES = {"model_results": "pages/4_Model_Results.py"}
DEMO_LABELS = {"calm": "Calm start", "sad": "Sad sequence (risk rises)", "crisis": "Crisis phrase (alert banner)"}
DEMO_SEQUENCES = {
    "calm": ["I had a quiet day and I feel okay."],
    "sad": ["I feel a bit tired today.", "I have been feeling really sad and alone lately.", "Nothing feels worth doing and I feel empty."],
    "crisis": ["I don't want to live anymore."],
}
_TITLE = ("title", "name", "organisation", "organization", "org", "service", "label")
_NUMBER = ("number", "phone", "tel", "telephone", "hotline", "contact", "call")
_URL = ("url", "link", "website", "web")
_STEPS = ("steps", "instructions", "items")
_TEXT = ("text", "description", "body", "summary")


class BridgeError(Exception):
    """A message that is safe to show to the user as it is."""


# ---------------------------------------------------------------- plain-data helpers
def plain(x):
    """Turn dataclasses, enums, datetimes ... into JSON-safe values."""
    if x is None or isinstance(x, (str, int, float, bool)):
        return x
    if isinstance(x, (datetime, date)):
        return x.isoformat()
    if isinstance(x, Enum):
        return plain(x.value)
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return {f.name: plain(getattr(x, f.name)) for f in dataclasses.fields(x)}
    if hasattr(x, "_asdict"):
        return plain(x._asdict())
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [plain(v) for v in x]
    if hasattr(x, "__dict__"):
        return {k: plain(v) for k, v in vars(x).items() if not k.startswith("_")}
    return str(x)


def first(d, keys, default=""):
    if isinstance(d, dict):
        for k in keys:
            if d.get(k) not in (None, "", [], {}):
                return d[k]
    return default


def score01(v) -> float:
    """Risk scores may be 0-1 or 0-100; the UI always gets 0-1."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, v / 100 if v > 1 else v))


def _tip(x):
    if isinstance(x, dict):
        return str(first(x, ("text", "title", "tip", "description"), ""))
    return str(x)


def turn_json(turn) -> dict:
    e, r, c, b = turn.emotion, turn.risk, turn.crisis, turn.reply
    rd = {"text": b} if isinstance(b, str) else plain(b)
    tips = first(rd, ("tips", "suggestions", "coping_tips", "coping", "actions"), [])
    tips = tips if isinstance(tips, list) else [tips]
    cd = plain(c) if c is not None else {}
    return {
        "emotion": {"label": str(e.emotion), "confidence": float(e.confidence), "source": str(getattr(e, "source", "text"))},
        "risk": {"score": score01(r.score), "level": str(r.level), "trend": str(getattr(r, "trend", "")), "reasons": [str(x) for x in (getattr(r, "reasons", None) or [])]},
        "crisis": {"is_crisis": bool(first(cd, ("is_crisis",), False)), "message": str(first(cd, ("message", "text", "reply"), ""))},
        "reply": {"text": str(first(rd, ("text", "message", "reply", "content", "body"), "")), "tips": [t for t in map(_tip, tips) if t]},
        "timestamp": plain(turn.timestamp),
    }


def record_json(rec) -> dict:
    d = plain(rec)
    return {"timestamp": d.get("timestamp"), "emotion": str(d.get("emotion", "")), "confidence": float(d.get("confidence") or 0),
            "risk_score": score01(d.get("risk_score")), "risk_level": str(d.get("risk_level", "")), "source": str(d.get("source", ""))}


# ---------------------------------------------------------------- content from the project's own modules
def _collections(module_name):
    """Yield (attribute, rows) for every list-of-dicts (or dict-of-lists) constant in a module."""
    try:
        mod = importlib.import_module(module_name)
    except Exception:
        log.info("optional module %s not available", module_name)
        return
    for attr in dir(mod):
        if attr.startswith("_"):
            continue
        val = getattr(mod, attr)
        if isinstance(val, dict) and val:
            val = [dict(v, title=k) if isinstance(v, dict) else {"title": k, "steps": v} if isinstance(v, (list, tuple)) else {"title": k, "text": str(v)} for k, v in val.items()]
        if isinstance(val, (list, tuple)) and val:
            rows = [plain(v) for v in val]
            if all(isinstance(r, dict) for r in rows):
                yield attr, rows


def load_helplines() -> list[dict]:
    best = []
    for attr, rows in _collections("ui.helplines"):
        if any(first(r, _NUMBER) for r in rows) and (not best or "help" in attr.lower()):
            best = rows
    out = []
    for r in best:
        used = set(_TITLE) | set(_NUMBER) | set(_URL)
        detail = " · ".join(str(v) for k, v in r.items() if k not in used and isinstance(v, str) and 0 < len(v) < 160)
        out.append({"title": str(first(r, _TITLE)), "number": str(first(r, _NUMBER)), "url": str(first(r, _URL)), "detail": detail})
    return out


def load_exercises() -> list[dict]:
    out = []
    for _, rows in _collections("ui.coping_guides"):
        for r in rows:
            title = first(r, _TITLE)
            steps = first(r, _STEPS, [])
            if title and (steps or first(r, _TEXT)):
                out.append({"title": str(title), "steps": [str(s) for s in steps] if isinstance(steps, list) else [], "text": str(first(r, _TEXT))})
        if out:
            break
    return out


def load_demos() -> dict:
    """The sequences from ui/demo.py when it exposes them (constants named ...SAD... / ...CRISIS...), else defaults."""
    seqs = {k: list(v) for k, v in DEMO_SEQUENCES.items()}
    try:
        mod = importlib.import_module("ui.demo")
    except Exception:
        return seqs
    for key in seqs:
        for attr in dir(mod):
            if attr.startswith("_") or not attr.isupper() or key.upper() not in attr:
                continue
            val = getattr(mod, attr)
            if isinstance(val, str) and val.strip():
                seqs[key] = [val]
                break
            if isinstance(val, (list, tuple)) and val and all(isinstance(v, str) for v in val):
                seqs[key] = list(val)
                break
    return seqs


# ---------------------------------------------------------------- the bridge
class Bridge:
    def __init__(self, svc, settings, session, demos=None):
        self.svc, self.settings, self.session = svc, settings, session
        self.demos = demos or load_demos()
        self._svc_error = getattr(svc, "ServiceError", ())

    # -- public
    def boot(self) -> dict:
        name, disclaimer = "Serein", ""
        try:
            from ui import components as comp  # their existing constants

            name = getattr(comp, "APP_NAME", name)
            disclaimer = getattr(comp, "DISCLAIMER_TEXT", "")
        except Exception:
            log.info("ui.components constants not available")
        flag = lambda n: bool(getattr(self.settings, n, False))  # noqa: E731
        return {
            "app_name": name, "disclaimer": disclaimer, "user": self.session.get("serein_user"),
            "mock": {k: flag("MOCK_" + k.upper()) for k in ("text", "speech", "risk", "chatbot", "db")},
            "helplines": load_helplines(), "exercises": load_exercises(),
            "demos": [{"id": k, "label": DEMO_LABELS[k]} for k in self.demos],
        }

    def handle(self, action, payload) -> dict:
        fn = getattr(self, f"_do_{action}", None) if isinstance(action, str) and action.isidentifier() else None
        if fn is None:
            return {"ok": False, "error": GENERIC_ERROR}
        try:
            return {"ok": True, **fn(payload or {})}
        except BridgeError as exc:
            return {"ok": False, "error": str(exc)}
        except self._svc_error as exc:  # type: ignore[misc]
            return {"ok": False, "error": str(exc)}
        except Exception:  # never crash the app, never show a traceback to the user
            log.exception("action %s failed", action)
            return {"ok": False, "error": GENERIC_ERROR}

    # -- actions
    def _user(self) -> str:
        u = self.session.get("serein_user")
        if not u:
            raise BridgeError(NO_NICKNAME)
        return u

    def _do_login(self, p) -> dict:
        nick = str(p.get("nickname", "")).strip()
        if not nick or len(nick) > 40:
            raise BridgeError(BAD_NICKNAME)
        self.session["serein_user"] = nick
        return {"user_id": nick}

    def _write_audio(self, b64: str) -> str:
        try:
            raw = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise BridgeError("I could not read that audio file. Please try a short .wav recording.") from exc
        if not raw or len(raw) > MAX_AUDIO_BYTES:
            raise BridgeError("That audio file is empty or too large. Please try a shorter recording.")
        folder = Path(self.settings.USER_AUDIO_DIR)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"web_{uuid.uuid4().hex}.wav"
        path.write_bytes(raw)
        return str(path)

    def _do_send(self, p) -> dict:
        user = self._user()
        text = p.get("text")
        text = text if isinstance(text, str) and text.strip() else None
        path = self._write_audio(p["audio_b64"]) if p.get("audio_b64") else None
        try:
            turn = self.svc.process_message(user, text=text, audio_path=path)
        finally:
            if path:  # services deletes it too; this covers failures before that point
                Path(path).unlink(missing_ok=True)
        return {"turn": turn_json(turn)}

    def _do_demo(self, p) -> dict:
        user = self._user()
        seq = self.demos.get(p.get("id"))
        if not seq:
            raise BridgeError(GENERIC_ERROR)
        return {"turns": [{"text": t, "turn": turn_json(self.svc.process_message(user, text=t))} for t in seq]}

    def _do_history(self, p) -> dict:
        user = self._user()
        days = p.get("days", 30)
        return {"records": [record_json(r) for r in self.svc.get_history(user, int(days))]}

    def _do_delete(self, p) -> dict:
        return {"deleted": bool(self.svc.delete_user_data(self._user()))}

    def _do_switch(self, p) -> dict:
        page = MODEL_PAGES.get(p.get("page"))
        if not page:
            raise BridgeError(GENERIC_ERROR)
        return {"switch": page}


# ---------------------------------------------------------------- Streamlit glue
_PAGE_CSS = """<style>
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#F5EFEB}
.block-container,[data-testid="stMainBlockContainer"]{padding:0!important;max-width:100%!important}
iframe[data-testid="stCustomComponentV1"],iframe[src*="serein_"]{position:fixed!important;top:0!important;left:0!important;width:100%!important;height:100vh!important;border:0!important;z-index:99999}
</style>"""
_component = None


def _get_component():
    global _component
    if _component is None:
        import hashlib

        import streamlit.components.v1 as components

        # the name carries a hash of the built file, so a new build is never served from a stale browser cache
        digest = hashlib.sha1((DIST / "index.html").read_bytes()).hexdigest()[:8]
        _component = components.declare_component(f"serein_{digest}", path=str(DIST))
        print(f"[web-ui] serving UI build {digest} from {DIST}", flush=True)
    return _component


def render_app() -> None:
    import streamlit as st

    from config import settings
    from src import services

    if not (DIST / "index.html").exists():
        st.error("The web UI is missing: ui/serein/dist/index.html was not found.")
        st.stop()
    st.markdown(_PAGE_CSS, unsafe_allow_html=True)
    ss = st.session_state
    ss.setdefault("_serein_done", 0)
    ss.setdefault("_serein_resp", None)
    bridge = Bridge(services, settings, ss)
    value = _get_component()(boot=bridge.boot(), response=ss["_serein_resp"], key="serein", default=None)
    if isinstance(value, dict) and int(value.get("id", 0)) > ss["_serein_done"]:
        ss["_serein_done"] = int(value["id"])
        resp = bridge.handle(value.get("action"), value.get("payload"))
        page = resp.pop("switch", None)
        ss["_serein_resp"] = {"id": value["id"], **resp}
        if page:
            st.switch_page(page)
        st.rerun()
