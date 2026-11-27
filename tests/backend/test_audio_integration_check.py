"""The Sprint 2 integration-day script (notebooks/06_audio_integration_check.py) must pass in mock mode."""

import importlib.util
import wave
from pathlib import Path

import pytest

from config import settings

SCRIPT = Path(__file__).resolve().parents[2] / "notebooks" / "06_audio_integration_check.py"


@pytest.fixture
def check(tmp_path, monkeypatch):
    folder = tmp_path / "user_audio"
    folder.mkdir()
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", folder)
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB"):
        monkeypatch.setattr(settings, name, True)
    monkeypatch.setattr(settings, "ALLOWED_AUDIO_FORMATS", ("wav", "mp3"))
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 30)
    spec = importlib.util.spec_from_file_location("audio_integration_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.folder = folder
    return module


def test_every_case_passes_in_mock_mode(check):
    rows = check.run_checks()
    failed = [(name, detail) for name, passed, detail in rows if not passed]
    assert failed == []
    assert len(rows) >= 9
    assert list(check.folder.iterdir()) == []  # nothing is left in the temp folder


def test_your_own_wav_clip_is_copied_and_the_original_is_kept(check, tmp_path):
    original = tmp_path / "mine.wav"
    with wave.open(str(original), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(16000)
        clip.writeframes(b"\x00\x01" * 16000)
    rows = check.run_checks(wav=str(original))
    assert all(passed for _, passed, _ in rows)
    assert any(name == "your wav clip" for name, _, _ in rows)
    assert original.is_file()


def test_main_returns_zero_when_all_pass(check, capsys):
    assert check.main([]) == 0
    assert "passed." in capsys.readouterr().out
