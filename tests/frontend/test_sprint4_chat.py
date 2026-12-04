"""Sprint 4 frontend tests: chat history (FE-017), tip cards (FE-018), quick replies (FE-019).

Runs the real pages/1_Chat.py with Streamlit's AppTest. Backend calls use the mock layer
(MOCK_* = true) or a patched process_message with dummy data only.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from src.schemas import (  # noqa: E402
    BotReply,
    ChatTurn,
    CrisisResult,
    EmotionResult,
    RiskResult,
    ServiceError,
)

PAGE = str(ROOT / "pages" / "1_Chat.py")

STRESSED = "I'm so stressed about my exam deadline."
HAPPY = "I got great news today and I feel really happy!"
SAD = "I feel sad and lonely tonight."
CRISIS = "I feel hopeless and I want to end it all."


# ----------------------------------------------------------------------------- helpers
def new_app() -> AppTest:
    return AppTest.from_file(PAGE, default_timeout=30).run()


def send(at: AppTest, text: str) -> AppTest:
    at.chat_input[0].set_value(text).run()
    return at


def messages(at: AppTest) -> list:
    return at.session_state["messages"]


def all_html(at: AppTest) -> str:
    return "\n".join(str(m.value) for m in at.markdown)


def fake_turn(message="Dummy reply.", suggestions=None, follow_up="", crisis=False) -> ChatTurn:
    return ChatTurn(
        emotion=EmotionResult("sad", 0.8, {"sad": 0.8, "neutral": 0.2}, "text"),
        risk=RiskResult(0.5, "moderate", "steady", ["Dummy reason."]),
        crisis=CrisisResult(crisis, ["dummy"] if crisis else [], "Dummy crisis text." if crisis else ""),
        reply=BotReply(message, [] if suggestions is None else suggestions, follow_up),
        timestamp=datetime(2026, 1, 1, 12, 0, 0),
    )


@pytest.fixture
def patch_backend(monkeypatch):
    """Make process_message return a chosen ChatTurn (or raise a chosen error)."""
    import src.services as services

    def install(result):
        def fake(user_id, text=None, audio_path=None):
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr(services, "process_message", fake)

    return install


# ------------------------------------------------------------------- FE-017 chat history
def test_page_starts_without_errors_and_shows_disclaimer():
    at = new_app()
    assert not at.exception
    assert "Support tool, not a diagnosis" in all_html(at)
    assert "messages" not in at.session_state or messages(at) == []


def test_history_alternates_user_and_bot_in_order():
    at = new_app()
    for text in (STRESSED, HAPPY, SAD):
        send(at, text)
    assert not at.exception
    roles = [m["role"] for m in messages(at)]
    assert roles == ["user", "bot"] * 3
    assert [m["text"] for m in messages(at) if m["role"] == "user"] == [STRESSED, HAPPY, SAD]
    assert len(at.chat_message) == 6


def test_bot_text_is_the_backend_reply_exactly(patch_backend):
    text = "  I hear you. <b>Not html</b> & \"quotes\" stay as sent.  "
    patch_backend(fake_turn(message=text))
    at = send(new_app(), "hello")
    assert messages(at)[1]["text"] == text


def test_blank_reply_gets_a_gentle_fallback_not_a_crash(patch_backend):
    patch_backend(fake_turn(message="   "))
    at = send(new_app(), "hello")
    assert not at.exception
    assert messages(at)[1]["text"].strip()


def test_each_turn_keeps_its_own_emotion_and_risk():
    at = new_app()
    send(at, HAPPY)
    send(at, SAD)
    bots = [m for m in messages(at) if m["role"] == "bot"]
    assert bots[0]["emotion"].emotion == "happy"
    assert bots[1]["emotion"].emotion == "sad"
    assert bots[0]["risk"].level != "" and bots[1]["risk"].level != ""


def test_crisis_banner_stays_and_flagged_turn_keeps_marker():
    at = new_app()
    send(at, CRISIS)
    send(at, HAPPY)
    send(at, HAPPY + " Really.")
    assert not at.exception
    assert 'class="crisis-banner"' in all_html(at)
    bots = [m for m in messages(at) if m["role"] == "bot"]
    assert bots[0].get("crisis") is not None
    assert "crisis" not in bots[1] and "crisis" not in bots[2]
    assert any("Support options are shown at the top" in w.value for w in at.warning)


def test_service_error_is_shown_as_friendly_message(patch_backend):
    patch_backend(ServiceError("Please write a message first."))
    at = send(new_app(), "hello")
    assert not at.exception
    assert any("Please write a message first." in e.value for e in at.error)


def test_unexpected_error_does_not_crash_the_page(patch_backend):
    patch_backend(RuntimeError("boom"))
    at = send(new_app(), "hello")
    assert not at.exception
    assert any("Something unexpected went wrong" in e.value for e in at.error)


def test_blank_message_is_refused_without_calling_the_backend(patch_backend):
    patch_backend(RuntimeError("must not be called"))
    at = send(new_app(), "   ")
    assert not at.exception
    assert not at.error
    assert any("Please type a message" in w.value for w in at.warning)


def test_long_conversation_renders_everything_in_order():
    at = new_app()
    for i in range(25):
        send(at, f"{STRESSED} ({i})")
    assert not at.exception
    assert len(messages(at)) == 50
    assert len(at.chat_message) == 50
    assert messages(at)[48]["text"].endswith("(24)")


def test_add_message_old_calls_keep_the_old_shape():
    def script():
        import streamlit as st

        from ui.session import add_message, get_messages

        add_message("user", "hi")
        add_message("bot", "hello", emotion="E", risk="R")
        st.session_state["out"] = [dict(m) for m in get_messages()]

    at = AppTest.from_function(script, default_timeout=30).run()
    assert not at.exception
    assert at.session_state["out"] == [
        {"role": "user", "text": "hi", "emotion": None},
        {"role": "bot", "text": "hello", "emotion": "E", "risk": "R"},
    ]


def test_reset_chat_clears_history_and_crisis_banner():
    at = new_app()
    send(at, CRISIS)
    assert 'class="crisis-banner"' in all_html(at)
    next(b for b in at.button if b.key == "demo_reset").click().run()
    assert not at.exception
    assert "messages" not in at.session_state or messages(at) == []
    assert 'class="crisis-banner"' not in all_html(at)
