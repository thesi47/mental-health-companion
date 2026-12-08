"""The nickname box tells people that a nickname is not a password (privacy note, Sprint 5)."""
from __future__ import annotations

from streamlit.testing.v1 import AppTest

from ui.identity import NICKNAME_HELP


def _panel():
    from ui.identity import identity_panel

    identity_panel()


def test_nickname_help_warns_that_the_same_nickname_shows_the_same_history():
    assert "Anyone who types the same nickname" in NICKNAME_HELP
    assert "hard to guess" in NICKNAME_HELP
    assert "real name" in NICKNAME_HELP  # the older advice is still there


def test_the_warning_is_visible_before_a_nickname_is_chosen():
    at = AppTest.from_function(_panel, default_timeout=30).run()
    assert not at.exception
    assert any("hard to guess" in c.value for c in at.caption)


def test_the_warning_is_visible_when_changing_a_nickname():
    at = AppTest.from_function(_panel, default_timeout=30).run()
    at.text_input(key="nickname_input").set_value("BlueFox").run()
    assert not at.exception
    assert any("hard to guess" in c.value for c in at.caption)
