"""Sprint 3 frontend tests (FE-012 to FE-016).

Run from the project root:  python -m pytest tests/frontend/test_sprint3_risk_safety.py -v

The pages are run without a browser, with Streamlit's AppTest. The backend is replaced by
small fakes, so these tests give the same result whatever the MOCK_* switches are.
"""
import json
import re
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("streamlit.testing.v1", reason="needs a Streamlit version with AppTest")
from streamlit.testing.v1 import AppTest  # noqa: E402

import ui.helplines as helplines_module  # noqa: E402
from ui.helplines import EMERGENCY_LINE, load_helplines  # noqa: E402

PAGES = ROOT / "pages"


def run_page(name):
    return AppTest.from_file(str(PAGES / name), default_timeout=30).run()


def markdown_texts(at):
    """Markdown/HTML blocks of the page, without the injected <style> block."""
    return [m.value for m in at.markdown if not m.value.lstrip().startswith("<style>")]


def all_text(at):
    parts = markdown_texts(at)
    parts += [e.value for e in at.error] + [i.value for i in at.info] + [c.value for c in at.caption]
    return "\n".join(parts)


def write_helplines(tmp_path, payload):
    path = tmp_path / "helplines.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


# ----------------------------------------------------------------- FE-014: helplines file

def test_shipped_helplines_file_is_loaded_without_error():
    data = load_helplines()
    assert data.ok
    # While the file is still the placeholder there must be no entry at all.
    assert isinstance(data.entries, list)


def test_missing_or_broken_file_gives_ok_false(tmp_path):
    assert load_helplines(tmp_path / "nope.json").ok is False
    bad = tmp_path / "bad.json"
    bad.write_text("{ not json", encoding="utf-8")
    assert load_helplines(bad).ok is False
    listy = write_helplines(tmp_path, [1, 2, 3])
    assert load_helplines(listy).ok is False


def test_only_complete_and_verified_entries_are_kept(tmp_path):
    path = write_helplines(tmp_path, {
        "crisis_message": " Please reach out. ",
        "helplines": [
            {"name": "Line A", "number": "000 111", "hours": "24/7", "url": "https://example.org"},
            {"name": "No number"},
            {"number": "999"},
            {"name": "Not verified", "number": "123", "verified": False},
            {"name": "Phone key", "phone": "555"},
            "garbage",
            {"name": "Bad link", "number": "1", "url": "javascript:alert(1)"},
        ],
    })
    data = load_helplines(path)
    names = [e["name"] for e in data.entries]
    assert names == ["Line A", "Phone key", "Bad link"]
    assert data.crisis_message == "Please reach out."
    assert data.entries[0]["url"] == "https://example.org"
    assert data.entries[2]["url"] == ""  # only https links are kept


# ----------------------------------------------------------------- FE-014: Resources page

def test_resources_page_with_placeholder_file(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"_note": "PLACEHOLDER", "crisis_message": "", "helplines": []})
    monkeypatch.setattr(helplines_module, "HELPLINES_PATH", path)
    at = run_page("3_Resources.py")
    assert not at.exception
    text = all_text(at)
    assert "Support tool, not a diagnosis" in text            # disclaimer on the page
    assert "has not been added" in text                       # honest empty state
    assert EMERGENCY_LINE in text                             # still points to emergency services
    assert "helpline-card" not in text                        # nothing invented
    assert "Slow breathing" in text and "5-4-3-2-1" in text and "journaling" in text.lower()


def test_resources_page_shows_verified_entries(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"helplines": [
        {"name": "Test <b>Line</b>", "number": "000-TEST", "hours": "Every day"},
    ]})
    monkeypatch.setattr(helplines_module, "HELPLINES_PATH", path)
    at = run_page("3_Resources.py")
    assert not at.exception
    cards = [t for t in markdown_texts(at) if "helpline-card" in t]
    assert len(cards) == 1
    assert "000-TEST" in cards[0] and "Every day" in cards[0]
    assert "<b>Line</b>" not in cards[0]                      # HTML in the data is escaped
    assert "&lt;b&gt;Line" in cards[0]


def test_resources_page_survives_a_broken_file(monkeypatch, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{ broken", encoding="utf-8")
    monkeypatch.setattr(helplines_module, "HELPLINES_PATH", bad)
    at = run_page("3_Resources.py")
    assert not at.exception
    assert any("could not be loaded" in e.value for e in at.error)
    assert EMERGENCY_LINE in all_text(at)


# ----------------------------------------------------------------- no hard-coded numbers

NEW_FRONTEND_FILES = [
    ROOT / "ui" / "helplines.py",
    ROOT / "ui" / "coping_guides.py",
    ROOT / "pages" / "3_Resources.py",
]


def phone_like_strings(source):
    """Strings that look like a phone number (7 or more digits in one run of digits and separators)."""
    found = []
    for match in re.finditer(r"\+?\d[\d\s().-]{5,}\d", source):
        if sum(ch.isdigit() for ch in match.group()) >= 7:
            found.append(match.group())
    return found


@pytest.mark.parametrize("path", NEW_FRONTEND_FILES, ids=lambda p: p.name)
def test_no_phone_number_is_hard_coded(path):
    if not path.exists():
        pytest.skip(f"{path.name} does not exist yet")
    assert phone_like_strings(path.read_text(encoding="utf-8")) == []


def test_phone_pattern_catches_numbers_but_not_grounding_steps():
    assert phone_like_strings('x = "+1 (800) 555-0100"')
    assert phone_like_strings("call 0123456789 now")
    assert not phone_like_strings("Grounding: 5-4-3-2-1 and 4 counts, 6 counts")
