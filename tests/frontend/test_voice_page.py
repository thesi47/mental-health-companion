"""The Chat page boots with the voice section, and a voice message shows up in the history."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.schemas import ChatTurn, EmotionResult
from ui import audio_input as ai

PAGE = str(Path(__file__).resolve().parents[2] / "pages" / "1_Chat.py")


def test_page_boots_with_voice_section():
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    assert not at.exception


def test_voice_message_appears_in_history(monkeypatch):
    emotion = EmotionResult("sad", 0.6, {"sad": 0.6, "neutral": 0.4}, "speech")
    turn = ChatTurn(emotion, None, None, None, None)

    monkeypatch.setattr(ai, "render_voice_input", lambda key="voice": ai.VoiceSelection("clip.wav", b"x"))
    monkeypatch.setattr(ai, "send_voice_message", lambda user_id, sel: ai.VoiceResult(turn=turn))

    at = AppTest.from_file(PAGE, default_timeout=30).run()
    at.button(key="send_voice").click().run()
    assert not at.exception
    text = " ".join([m.value for m in at.markdown] + [c.value for c in at.caption])
    assert "Voice message" in text and "rough hint" in text and "sad" in text.lower()


def test_voice_error_is_shown_not_raised(monkeypatch):
    monkeypatch.setattr(ai, "render_voice_input", lambda key="voice": ai.VoiceSelection("clip.wav", b"x"))
    monkeypatch.setattr(ai, "send_voice_message", lambda user_id, sel: ai.VoiceResult(error="The audio is too long."))

    at = AppTest.from_file(PAGE, default_timeout=30).run()
    at.button(key="send_voice").click().run()
    assert not at.exception
    assert any("too long" in e.value for e in at.error)
