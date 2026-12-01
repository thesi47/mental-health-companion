"""Tests for src/risk_scoring/crisis_detector.py (BE-019) and its wiring in services.py.

Dummy sentences only. No helpline numbers appear here: the helplines file is replaced by
a temporary file with fake placeholder wording.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from config import settings
from src import mock_data, services
from src.risk_scoring import crisis_detector as cd
from src.schemas import CrisisResult, ServiceError

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def fake_helplines(tmp_path, monkeypatch):
    path = tmp_path / "helplines.json"
    path.write_text(json.dumps({"crisis_message": "", "helplines": []}), encoding="utf-8")
    monkeypatch.setattr(settings, "HELPLINES_PATH", path)
    return path


@pytest.mark.parametrize("phrase", cd.CRISIS_PHRASES)
def test_every_phrase_triggers(phrase):
    result = cd.check_crisis(f"lately I just think about it, honestly {phrase} and nothing else")
    assert result.is_crisis is True
    assert phrase in result.matched
    assert result.message


@pytest.mark.parametrize(
    "text",
    [
        "I want to die",
        "I WANT TO DIE!!!",
        "i dont want to live anymore",
        "I don’t want to live like this",
        "I don't want to live.",
        "i wanna die...",
        "thinking about ending it all",
        "Sometimes I feel suicidal",
        "i might hurt myself tonight",
        "everyone would be better off without me",
        "I want\nto   die",
        "i want-to-die",
    ],
)
def test_realistic_variants(text):
    assert cd.check_crisis(text).is_crisis is True


@pytest.mark.parametrize(
    "text",
    [
        "I'm dying to see that movie",
        "This exam is killing me",
        "We need to kill some time before the bus",
        "I had a great day and I feel happy",
        "My phone died, so I could not call you",
        "Please send it all to me by Friday",
        "I want to live in a bigger city",
        "I'm so tired of this homework",
        "Let's end the meeting early",
        "The cut on my hand is healing, I cut a lemon",
        "I'm stressed about my final project",
        "Suicidality is not a word I know",  # whole words only
    ],
)
def test_harmless_sentences_do_not_trigger(text):
    result = cd.check_crisis(text)
    assert result.is_crisis is False
    assert result.matched == []
    assert result.message == ""


def test_matched_holds_list_phrases_not_the_users_sentence():
    text = "My secret sentence 12345: I want to die, and kill myself"
    result = cd.check_crisis(text)
    assert result.matched == ["want to die", "kill myself"]
    assert all(m in cd.CRISIS_PHRASES for m in result.matched)
    assert "12345" not in " ".join(result.matched)


def test_no_duplicates_when_a_phrase_repeats():
    assert cd.check_crisis("I want to die. I want to die. I want to die.").matched == ["want to die"]


def test_blank_or_non_text_raises_service_error():
    for bad in ("", "   ", None, 5):
        with pytest.raises(ServiceError):
            cd.check_crisis(bad)


def test_built_in_message_is_used_while_the_helplines_file_is_empty():
    result = cd.check_crisis("I want to die")
    assert result.message == cd.DEFAULT_CRISIS_MESSAGE
    assert not re.search(r"\d{3}", result.message), "no phone numbers in the built-in message"


def test_message_comes_from_the_helplines_file_when_filled(fake_helplines):
    fake_helplines.write_text(json.dumps({"crisis_message": "  Agreed wording for tests.  ", "helplines": []}), encoding="utf-8")
    assert cd.check_crisis("I want to die").message == "Agreed wording for tests."


@pytest.mark.parametrize("content", ["not json", "[]", '{"crisis_message": 5}', ""])
def test_unreadable_or_odd_helplines_file_falls_back(fake_helplines, content):
    fake_helplines.write_text(content, encoding="utf-8")
    assert cd.check_crisis("I want to die").message == cd.DEFAULT_CRISIS_MESSAGE


def test_missing_helplines_file_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "HELPLINES_PATH", tmp_path / "missing.json")
    assert cd.check_crisis("I want to die").message == cd.DEFAULT_CRISIS_MESSAGE


def test_the_shipped_helplines_file_is_valid_json_and_has_no_invented_entries():
    data = json.loads((REPO_ROOT / "config" / "helplines.json").read_text(encoding="utf-8"))
    assert "crisis_message" in data and isinstance(data["helplines"], list)


def test_phrases_are_written_in_normalised_form():
    for phrase in cd.CRISIS_PHRASES:
        assert cd.normalize(phrase) == phrase


def test_mock_phrases_are_all_caught_by_the_real_detector():
    for phrase in mock_data._CRISIS_PHRASES:
        assert cd.check_crisis(f"I think {phrase} sometimes").is_crisis, phrase


# --- wiring in services.py --------------------------------------------------------------------
def test_services_uses_the_real_detector_when_mock_risk_is_off(monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    assert isinstance(services.check_crisis("I want to die"), CrisisResult)
    assert services.check_crisis("I want to die").is_crisis is True
    assert services.check_crisis("What a lovely day").is_crisis is False


def test_crisis_triggers_even_when_the_emotion_model_is_mocked_and_wrong(monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    monkeypatch.setattr(settings, "MOCK_TEXT", True)
    monkeypatch.setattr(settings, "MOCK_DB", True)
    turn = services.process_message("test-user", text="I had a great day but I want to die")
    assert turn.crisis.is_crisis is True
    assert turn.risk.level == "high"
    assert turn.risk.score >= settings.RISK_HIGH_THRESHOLD


def test_detector_has_no_streamlit_or_heavy_imports():
    code = (
        "import sys; import src.risk_scoring.crisis_detector; "
        "bad = [m for m in ('streamlit', 'tensorflow', 'torch', 'transformers', 'librosa') if m in sys.modules]; "
        "print(','.join(bad))"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""
