from pathlib import Path
import src.services
from src.schemas import ServiceError
from streamlit.testing.v1 import AppTest

PAGE = "pages/1_Chat.py"


def _run():
    return AppTest.from_file(Path(PAGE).resolve(), default_timeout=30).run()


def test_page_loads_with_empty_state():
    at = _run()
    assert not at.exception
    assert any("get started" in i.value for i in at.info)


def test_whitespace_only_warns():
    at = _run()
    at.chat_input[0].set_value("   ").run()
    assert not at.exception
    assert len(at.warning) == 1


def test_valid_message_shows_emotion_card():
    at = _run()
    at.chat_input[0].set_value("I feel down today").run()
    assert not at.exception
    assert any("This looks like" in m.value for m in at.markdown)


def test_service_error_shows_friendly_box(monkeypatch):
    def boom(*a, **k):
        raise ServiceError("Please type a longer message and try again.")
    monkeypatch.setattr(src.services, "process_message", boom)
    at = _run()
    at.chat_input[0].set_value("hello there").run()
    assert not at.exception
    assert any("longer message" in e.value for e in at.error)
