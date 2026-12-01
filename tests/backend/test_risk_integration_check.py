"""The Sprint 3 integration-day script (notebooks/07_risk_integration_check.py) must pass in both modes,
and the demo sequences must behave as the sprint's "Done when" says (BE-020)."""

import importlib.util
from pathlib import Path

import pytest

from config import settings
from src import services
from src.database import interim_history

SCRIPT = Path(__file__).resolve().parents[2] / "notebooks" / "07_risk_integration_check.py"


@pytest.fixture
def check(monkeypatch):
    interim_history.reset_all()
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_CHATBOT", "MOCK_DB"):
        monkeypatch.setattr(settings, name, True)
    spec = importlib.util.spec_from_file_location("risk_integration_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    interim_history.reset_all()


@pytest.mark.parametrize("mock_risk", [True, False])
def test_every_case_passes(check, monkeypatch, mock_risk):
    monkeypatch.setattr(settings, "MOCK_RISK", mock_risk)
    rows = check.run_checks(services, settings)
    assert [(n, d) for n, status, d in rows if status == "FAIL"] == []
    assert len(rows) >= 10


def test_nothing_is_skipped_with_the_real_scorer(check, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    rows = check.run_checks(services, settings)
    assert all(status == "PASS" for _, status, _ in rows)


def test_sad_sequence_rises_recovery_falls_and_crisis_is_high_end_to_end(check, monkeypatch):
    """The sprint's Done when, through process_message with the real scorer and detector."""
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    sad = [services.process_message("test-rise", text=check.SAD) for _ in range(5)]
    assert sad[-1].risk.score > sad[0].risk.score
    assert sad[-1].risk.level == "high"
    better = [services.process_message("test-rise", text=check.HAPPY) for _ in range(5)]
    assert better[-1].risk.score < sad[-1].risk.score
    turn = services.process_message("test-crisis", text=check.CRISIS)
    assert turn.crisis.is_crisis and turn.risk.level == "high"


@pytest.mark.parametrize("mock_risk", [True, False])
def test_main_runs_even_when_the_local_env_turns_the_real_models_on(check, monkeypatch, mock_risk):
    """A developer's .env may have MOCK_TEXT=false and no model files; the script must still run."""
    monkeypatch.setattr(settings, "MOCK_RISK", mock_risk)
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_CHATBOT", "MOCK_DB"):
        monkeypatch.setattr(settings, name, False)
    monkeypatch.setattr(settings, "MODELS_DIR", settings.BASE_DIR / "no_such_models_folder")
    assert check.main() == 0
    # the switches are put back after the run
    assert [settings.MOCK_TEXT, settings.MOCK_SPEECH, settings.MOCK_CHATBOT, settings.MOCK_DB] == [False] * 4
    assert settings.MOCK_RISK is mock_risk
