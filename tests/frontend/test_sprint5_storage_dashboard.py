"""Sprint 5 frontend tests, plus the Sprint 4 catch-up (FE-018 tip cards, FE-019 quick replies).

Runs the real pages with Streamlit's AppTest. The backend is the mock layer (MOCK_* = true) or a
patched function with dummy data only. No real user data, ever.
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

import src.services as services  # noqa: E402
from src.schemas import (  # noqa: E402
    BotReply,
    ChatTurn,
    CrisisResult,
    EmotionResult,
    RiskResult,
    ServiceError,
)

CHAT = str(ROOT / "pages" / "1_Chat.py")


# ----------------------------------------------------------------------------- helpers
def chat_page() -> AppTest:
    return AppTest.from_file(CHAT, default_timeout=30).run()


def send(at: AppTest, text: str) -> AppTest:
    at.chat_input[0].set_value(text).run()
    return at


def messages(at: AppTest) -> list:
    return at.session_state["messages"]


def md(at: AppTest) -> str:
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

    def install(result):
        def fake(user_id, text=None, audio_path=None):
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr(services, "process_message", fake)

    return install


# ------------------------------------------------------------------ FE-018 tip cards
def test_tips_of_the_latest_reply_are_shown_as_cards(patch_backend):
    patch_backend(fake_turn(suggestions=["Take a short walk.", "Drink some water."]))
    at = send(chat_page(), "hello")
    assert not at.exception
    text = md(at)
    assert "💡 Take a short walk." in text and "💡 Drink some water." in text
    assert any("Small things you could try" in c.value for c in at.caption)


def test_reply_without_tips_shows_no_tip_area(patch_backend):
    patch_backend(fake_turn(suggestions=[]))
    at = send(chat_page(), "hello")
    assert not at.exception
    assert "💡" not in md(at)
    assert not any("Small things you could try" in c.value for c in at.caption)


def test_older_replies_keep_their_tips_in_an_expander(patch_backend):
    patch_backend(fake_turn(suggestions=["Tip one."]))
    at = send(chat_page(), "first")
    send(at, "second")
    assert not at.exception
    assert [e.label for e in at.expander].count("Tips from this reply") == 1
    assert sum("Small things you could try" in c.value for c in at.caption) == 1


def test_unusable_tips_are_skipped_and_the_list_is_capped(patch_backend):
    many = ["", "   ", None, "Tip A", "Tip B", "Tip C", "Tip D", "Tip E", "Tip F"]
    patch_backend(fake_turn(suggestions=many))
    at = send(chat_page(), "hello")
    assert not at.exception
    text = md(at)
    assert "💡 Tip A" in text and "💡 Tip E" in text and "Tip F" not in text


def test_dollar_signs_in_tips_are_not_read_as_formulas(patch_backend):
    patch_backend(fake_turn(suggestions=["Save $5 and $10 for something kind."]))
    at = send(chat_page(), "hello")
    assert not at.exception
    assert "\\$5" in md(at)


def test_tips_work_with_the_mock_backend():
    at = send(chat_page(), "I'm so stressed about my exam deadline.")
    assert not at.exception
    assert "💡" in md(at)  # the mock reply always carries tips
