"""Tests for config/settings.py (BE-002)."""

import importlib

import pytest

import config.settings as settings_module

MOCK_NAMES = ["MOCK_TEXT", "MOCK_SPEECH", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB"]
ALL_ENV_NAMES = MOCK_NAMES + [
    "ALLOWED_AUDIO_FORMATS",
    "MAX_AUDIO_SECONDS",
    "USER_AUDIO_DIR",
    "MODELS_DIR",
    "HELPLINES_PATH",
    "RISK_MODERATE_THRESHOLD",
    "RISK_HIGH_THRESHOLD",
    "DB_PORT",
]


@pytest.fixture
def fresh_settings(monkeypatch):
    """Reload settings with a clean environment and no .env file; restore afterwards."""
    for name in ALL_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: False)

    def reload():
        return importlib.reload(settings_module)

    yield reload
    monkeypatch.undo()
    importlib.reload(settings_module)


@pytest.mark.parametrize("raw", ["true", "TRUE", " True ", "1", "yes", "on"])
def test_get_bool_true_values(monkeypatch, raw):
    monkeypatch.setenv("X_FLAG", raw)
    assert settings_module._get_bool("X_FLAG", False) is True


@pytest.mark.parametrize("raw", ["false", "FALSE", " False ", "0", "no", "off"])
def test_get_bool_false_values(monkeypatch, raw):
    monkeypatch.setenv("X_FLAG", raw)
    assert settings_module._get_bool("X_FLAG", True) is False


def test_get_bool_unset_or_blank_uses_default(monkeypatch):
    monkeypatch.delenv("X_FLAG", raising=False)
    assert settings_module._get_bool("X_FLAG", True) is True
    assert settings_module._get_bool("X_FLAG", False) is False
    monkeypatch.setenv("X_FLAG", "   ")
    assert settings_module._get_bool("X_FLAG", True) is True


def test_get_bool_invalid_warns_and_uses_default(monkeypatch):
    monkeypatch.setenv("X_FLAG", "maybe")
    with pytest.warns(UserWarning, match="X_FLAG"):
        assert settings_module._get_bool("X_FLAG", True) is True


def test_all_mock_switches_default_to_true(fresh_settings):
    s = fresh_settings()
    assert all(getattr(s, name) is True for name in MOCK_NAMES)


def test_mock_switch_can_be_turned_off(fresh_settings, monkeypatch):
    monkeypatch.setenv("MOCK_TEXT", "false")
    s = fresh_settings()
    assert s.MOCK_TEXT is False
    assert s.MOCK_SPEECH is True


def test_audio_defaults_match_decision_4(fresh_settings):
    s = fresh_settings()
    assert s.ALLOWED_AUDIO_FORMATS == ("wav", "mp3")
    assert s.MAX_AUDIO_SECONDS == 30


def test_audio_formats_are_normalised(fresh_settings, monkeypatch):
    monkeypatch.setenv("ALLOWED_AUDIO_FORMATS", " .WAV, mp3 ,")
    s = fresh_settings()
    assert s.ALLOWED_AUDIO_FORMATS == ("wav", "mp3")


def test_invalid_int_falls_back_with_warning(fresh_settings, monkeypatch):
    monkeypatch.setenv("MAX_AUDIO_SECONDS", "abc")
    with pytest.warns(UserWarning, match="MAX_AUDIO_SECONDS"):
        s = fresh_settings()
    assert s.MAX_AUDIO_SECONDS == 30


def test_paths_resolve_under_project_root(fresh_settings):
    s = fresh_settings()
    assert s.USER_AUDIO_DIR == s.BASE_DIR / "data" / "user_audio"
    assert s.MODELS_DIR == s.BASE_DIR / "models"
    assert s.HELPLINES_PATH == s.BASE_DIR / "config" / "helplines.json"


def test_risk_thresholds_default_and_validation(fresh_settings, monkeypatch):
    s = fresh_settings()
    assert (s.RISK_MODERATE_THRESHOLD, s.RISK_HIGH_THRESHOLD) == (0.40, 0.70)

    monkeypatch.setenv("RISK_MODERATE_THRESHOLD", "0.9")
    monkeypatch.setenv("RISK_HIGH_THRESHOLD", "0.2")
    with pytest.warns(UserWarning, match="thresholds"):
        s = fresh_settings()
    assert (s.RISK_MODERATE_THRESHOLD, s.RISK_HIGH_THRESHOLD) == (0.40, 0.70)


def test_env_example_matches_defaults(fresh_settings):
    """Every key in .env.example is documented and keeps the safe mock defaults."""
    from pathlib import Path

    s = fresh_settings()
    text = (s.BASE_DIR / ".env.example").read_text(encoding="utf-8")
    keys = {
        line.split("=", 1)[0]
        for line in text.splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    }
    for name in MOCK_NAMES:
        assert name in keys
        assert f"{name}=true" in text
    assert Path(s.BASE_DIR / ".env.example").exists()
