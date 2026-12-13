"""Tests for the Python side of the web UI (no Streamlit server, no models, no database)."""
import base64
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from ui import serein_bridge as sb


class ServiceError(Exception):
    pass


@dataclass
class Emotion:
    emotion: str
    confidence: float
    source: str = "text"


@dataclass
class Risk:
    score: float
    level: str
    trend: str
    reasons: list = field(default_factory=list)


@dataclass
class Crisis:
    is_crisis: bool
    phrases: list = field(default_factory=list)
    message: str = ""


@dataclass
class Reply:
    text: str
    tips: list = field(default_factory=list)


@dataclass
class Turn:
    emotion: Emotion
    risk: Risk
    crisis: Crisis
    reply: Reply
    timestamp: datetime


@dataclass
class Rec:
    timestamp: datetime
    emotion: str
    confidence: float
    risk_score: float
    risk_level: str
    source: str


def make_svc(tmp_path):
    calls = []

    def process_message(user, text=None, audio_path=None):
        calls.append((user, text, audio_path))
        if text == "boom":
            raise ServiceError("That message could not be read.")
        if text == "crash":
            raise RuntimeError("secret internal detail")
        crisis = "die" in (text or "")
        return Turn(Emotion("sadness", 0.8, "speech" if audio_path else "text"), Risk(72 if crisis else 0.4, "high" if crisis else "moderate", "rising", ["r1"]),
                    Crisis(crisis, message="Please reach out." if crisis else ""), Reply("I hear you.", [{"title": "Breathe slowly"}, "Drink water"]), datetime(2026, 12, 13, 9, 0))

    return SimpleNamespace(
        ServiceError=ServiceError, calls=calls, process_message=process_message,
        get_history=lambda u, d: [Rec(datetime(2026, 12, 12), "calm", 0.9, 35, "low", "text")],
        delete_user_data=lambda u: True,
    )


@pytest.fixture
def bridge(tmp_path):
    svc = make_svc(tmp_path)
    settings = SimpleNamespace(USER_AUDIO_DIR=str(tmp_path / "audio"), MOCK_TEXT=True)
    return sb.Bridge(svc, settings, {}), svc, tmp_path


def login(b):
    assert b.handle("login", {"nickname": " sam "}) == {"ok": True, "user_id": "sam"}


def test_login_rules(bridge):
    b, _, _ = bridge
    assert b.handle("login", {"nickname": "  "})["error"] == sb.BAD_NICKNAME
    assert b.handle("login", {"nickname": "x" * 41})["ok"] is False
    assert b.handle("send", {"text": "hi"})["error"] == sb.NO_NICKNAME


def test_send_normalises_the_turn(bridge):
    b, svc, _ = bridge
    login(b)
    r = b.handle("send", {"text": "I feel sad"})
    t = r["turn"]
    assert r["ok"] and svc.calls[-1] == ("sam", "I feel sad", None)
    assert t["emotion"] == {"label": "sadness", "confidence": 0.8, "source": "text"}
    assert t["risk"]["score"] == 0.4 and t["risk"]["level"] == "moderate" and t["risk"]["reasons"] == ["r1"]
    assert t["reply"] == {"text": "I hear you.", "tips": ["Breathe slowly", "Drink water"]}
    assert t["timestamp"] == "2026-12-13T09:00:00" and t["crisis"]["is_crisis"] is False


def test_percent_scores_become_0_to_1_and_crisis_is_passed_on(bridge):
    b, _, _ = bridge
    login(b)
    t = b.handle("send", {"text": "I want to die"})["turn"]
    assert t["risk"]["score"] == 0.72 and t["crisis"] == {"is_crisis": True, "message": "Please reach out."}


def test_service_errors_are_friendly_and_crashes_are_hidden(bridge):
    b, _, _ = bridge
    login(b)
    assert b.handle("send", {"text": "boom"}) == {"ok": False, "error": "That message could not be read."}
    r = b.handle("send", {"text": "crash"})
    assert r == {"ok": False, "error": sb.GENERIC_ERROR} and "secret" not in str(r)
    assert b.handle("nope", {})["ok"] is False and b.handle("__class__", {})["ok"] is False


def test_voice_message_is_written_as_wav_and_removed(bridge):
    b, svc, tmp = bridge
    login(b)
    wav = base64.b64encode(b"RIFF....WAVEfmt ").decode()
    r = b.handle("send", {"audio_b64": wav})
    user, text, path = svc.calls[-1]
    assert r["ok"] and text is None and path.endswith(".wav") and Path(path).parent == tmp / "audio"
    assert not Path(path).exists()
    assert r["turn"]["emotion"]["source"] == "speech"


def test_bad_audio_is_rejected(bridge):
    b, svc, _ = bridge
    login(b)
    assert b.handle("send", {"audio_b64": "not base64!!"})["ok"] is False
    assert svc.calls == []


def test_history_delete_demo_and_switch(bridge):
    b, _, _ = bridge
    login(b)
    rec = b.handle("history", {"days": 7})["records"][0]
    assert rec["risk_score"] == 0.35 and rec["emotion"] == "calm" and rec["risk_level"] == "low"
    assert b.handle("delete", {}) == {"ok": True, "deleted": True}
    d = b.handle("demo", {"id": "sad"})
    assert len(d["turns"]) == len(sb.DEMO_SEQUENCES["sad"]) and d["turns"][0]["text"]
    assert b.handle("demo", {"id": "unknown"})["ok"] is False
    assert b.handle("switch", {"page": "model_results"})["switch"] == "pages/4_Model_Results.py"
    assert b.handle("switch", {"page": "../../etc/passwd"})["ok"] is False


def test_boot_lists_demos_and_mock_flags(bridge):
    b, _, _ = bridge
    boot = b.boot()
    assert [d["id"] for d in boot["demos"]] == ["calm", "sad", "crisis"]
    assert boot["mock"]["text"] is True and boot["mock"]["db"] is False
    assert isinstance(boot["helplines"], list) and isinstance(boot["exercises"], list)


def test_built_ui_file_ships():
    assert (sb.DIST / "index.html").stat().st_size > 100_000
