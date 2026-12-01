"""Tests for src/risk_scoring/scorer.py (BE-018) and its wiring in services.py.

Dummy data only: nicknames like "test-user", fixed timestamps, no real messages.
"""

import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from config import settings
from src import services
from src.database import interim_history
from src.risk_scoring import scorer
from src.schemas import EmotionResult, HistoryRecord, RiskResult, ServiceError

NOW = datetime(2026, 12, 1, 12, 0, 0)
REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def clean_history():
    interim_history.reset_all()
    yield
    interim_history.reset_all()


def emo(label="sad", conf=0.8, source="text"):
    return EmotionResult(label, conf, {label: conf}, source)


def add(user, label, conf=0.8, hours_ago=0.0, source="text"):
    interim_history.add(
        user,
        HistoryRecord(
            timestamp=NOW - timedelta(hours=hours_ago),
            emotion=label,
            confidence=conf,
            risk_score=0.0,
            risk_level="low",
            source=source,
        ),
    )


def run_sequence(user, labels, conf=0.8, source="text"):
    """Feed a sequence one message at a time, as process_message does, and return all results."""
    results = []
    for i, label in enumerate(labels):
        when = NOW - timedelta(minutes=(len(labels) - i) * 5)
        result = scorer.calculate_risk(user, emo(label, conf, source), now=when)
        add(user, label, conf, hours_ago=(NOW - when).total_seconds() / 3600, source=source)
        results.append(result)
    return results


def test_empty_history_gives_defined_default():
    risk = scorer.calculate_risk("test-user", emo("neutral", 0.9), now=NOW)
    assert isinstance(risk, RiskResult)
    assert 0.0 <= risk.score <= 1.0
    assert risk.level == "low"
    assert risk.trend == "steady"
    assert risk.reasons


def test_single_sad_message_is_moderate_not_high():
    risk = scorer.calculate_risk("test-user", emo("sad", 0.8), now=NOW)
    assert risk.level == "moderate"


def test_sad_sequence_raises_the_score_and_reaches_high():
    results = run_sequence("test-user", ["sad"] * 5)
    scores = [r.score for r in results]
    assert scores == sorted(scores)
    assert scores[-1] > scores[0]
    assert results[-1].level == "high"
    assert results[-1].trend == "rising" or results[-2].trend == "rising"
    assert any("heavy" in reason for reason in results[-1].reasons)


def test_recovery_sequence_lowers_the_score():
    results = run_sequence("test-user", ["sad"] * 4 + ["happy"] * 5)
    peak = max(r.score for r in results[:4])
    assert results[-1].score < peak
    assert results[-1].level == "low"
    # the trend reads "falling" while the score drops; it settles to "steady" when the drop is small
    assert any(r.trend == "falling" for r in results[4:])
    scores = [r.score for r in results[3:]]
    assert scores == sorted(scores, reverse=True)


def test_trend_is_steady_for_similar_messages():
    add("test-user", "neutral", 0.8, hours_ago=1)
    risk = scorer.calculate_risk("test-user", emo("neutral", 0.8), now=NOW)
    assert risk.trend == "steady"


def test_old_records_are_ignored_and_recent_ones_count_more():
    add("test-user", "sad", 0.9, hours_ago=settings.RISK_WINDOW_HOURS + 5)
    alone = scorer.calculate_risk("test-user", emo("neutral", 0.9), now=NOW)
    fresh = scorer.calculate_risk("fresh-user", emo("neutral", 0.9), now=NOW)
    assert alone.score == fresh.score

    add("recent", "sad", 0.9, hours_ago=1)
    add("older", "sad", 0.9, hours_ago=60)
    recent = scorer.calculate_risk("recent", emo("neutral", 0.9), now=NOW)
    older = scorer.calculate_risk("older", emo("neutral", 0.9), now=NOW)
    assert recent.score > older.score


def test_one_speech_result_alone_cannot_raise_the_level():
    for label in ("sad", "stressed", "angry"):
        risk = scorer.calculate_risk("test-user", emo(label, 1.0, "speech"), now=NOW)
        assert risk.level == "low", label
        assert any("voice" in reason for reason in risk.reasons)


def test_speech_counts_less_than_text():
    add("a", "neutral", 0.9, hours_ago=1)
    add("b", "neutral", 0.9, hours_ago=1)
    text = scorer.calculate_risk("a", emo("sad", 0.9, "text"), now=NOW)
    speech = scorer.calculate_risk("b", emo("sad", 0.9, "speech"), now=NOW)
    assert speech.score < text.score


def test_positive_messages_stay_low():
    results = run_sequence("test-user", ["happy"] * 5)
    assert all(r.level == "low" for r in results)


def test_unknown_label_and_bad_confidence_do_not_crash():
    risk = scorer.calculate_risk("test-user", EmotionResult("confused", float("nan"), {}, "text"), now=NOW)
    assert 0.0 <= risk.score <= 1.0
    risk = scorer.calculate_risk("test-user", EmotionResult("sad", 7.0, {}, "text"), now=NOW)
    assert 0.0 <= risk.score <= 1.0


def test_future_timestamps_are_ignored():
    add("test-user", "sad", 0.9, hours_ago=-5)
    risk = scorer.calculate_risk("test-user", emo("neutral", 0.9), now=NOW)
    assert risk.trend == "steady"


def test_blank_user_id_raises_service_error():
    with pytest.raises(ServiceError):
        scorer.calculate_risk("  ", emo(), now=NOW)


def test_thresholds_come_from_settings(monkeypatch):
    monkeypatch.setattr(settings, "RISK_MODERATE_THRESHOLD", 0.10)
    monkeypatch.setattr(settings, "RISK_HIGH_THRESHOLD", 0.20)
    assert scorer.calculate_risk("test-user", emo("sad", 0.9), now=NOW).level == "high"


def test_reasons_use_no_diagnostic_words():
    banned = ("depress", "disorder", "diagnos", "illness", "suicid")
    for result in run_sequence("test-user", ["sad"] * 5):
        for reason in result.reasons:
            assert not any(word in reason.lower() for word in banned), reason


def test_services_uses_the_real_scorer_when_mock_risk_is_off(monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    risk = services.calculate_risk("test-user", emo("sad", 0.8))
    assert risk.level == "moderate"


def test_crisis_flag_still_escalates_with_the_real_scorer(monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    monkeypatch.setattr(services, "check_crisis", lambda text: services.CrisisResult(True, ["x"], "m"))
    monkeypatch.setattr(settings, "MOCK_TEXT", True)
    turn = services.process_message("test-user", text="anything")
    assert turn.risk.level == "high"
    assert turn.risk.score >= settings.RISK_HIGH_THRESHOLD


def test_scorer_has_no_streamlit_or_heavy_imports():
    code = (
        "import sys; import src.risk_scoring.scorer; "
        "bad = [m for m in ('streamlit', 'tensorflow', 'torch', 'transformers', 'librosa') if m in sys.modules]; "
        "print(','.join(bad))"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""
