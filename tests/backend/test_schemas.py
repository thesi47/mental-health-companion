"""Tests for src/schemas.py (BE-003): the shapes must match docs/shared/contract.md."""

import dataclasses
import re
from datetime import datetime

import pytest

from src import schemas
from src.schemas import (
    BotReply,
    ChatTurn,
    CrisisResult,
    EmotionResult,
    HistoryRecord,
    MoodSummary,
    RiskResult,
    ServiceError,
)

CONTRACT_FIELDS = {
    EmotionResult: ["emotion", "confidence", "all_scores", "source"],
    RiskResult: ["score", "level", "trend", "reasons"],
    CrisisResult: ["is_crisis", "matched", "message"],
    BotReply: ["message", "suggestions", "follow_up"],
    ChatTurn: ["emotion", "risk", "crisis", "reply", "timestamp"],
    HistoryRecord: ["timestamp", "emotion", "confidence", "risk_score", "risk_level", "source"],
    MoodSummary: ["dates", "avg_risk", "emotion_counts"],
}


@pytest.mark.parametrize("cls", list(CONTRACT_FIELDS))
def test_fields_match_the_contract(cls):
    assert [f.name for f in dataclasses.fields(cls)] == CONTRACT_FIELDS[cls]


def test_seven_shapes_are_exposed():
    for cls in CONTRACT_FIELDS:
        assert cls.__name__ in schemas.__all__


def test_guide_example_constructs_positionally():
    result = EmotionResult("sad", 0.82, {"sad": 0.82, "stressed": 0.10}, "text")
    assert result.emotion == "sad" and result.source == "text"


def test_follow_up_may_be_empty_by_default():
    assert BotReply("I'm here.", ["Take a slow breath."]).follow_up == ""


def test_mood_summary_emotion_counts_default_is_not_shared():
    a, b = MoodSummary([], []), MoodSummary([], [])
    a.emotion_counts["sad"] = 1
    assert b.emotion_counts == {}


def test_chat_turn_nests_the_other_shapes():
    turn = ChatTurn(
        EmotionResult("neutral", 0.5, {"neutral": 0.5}, "text"),
        RiskResult(0.1, "low", "steady", []),
        CrisisResult(False, [], ""),
        BotReply("Hello", []),
        datetime(2026, 1, 1, 12, 0),
    )
    assert turn.reply.message == "Hello" and turn.risk.level == "low"


def test_service_error_is_a_plain_exception_with_a_message():
    assert issubclass(ServiceError, Exception)
    with pytest.raises(ServiceError, match="write a message"):
        raise ServiceError(schemas.ERR_EMPTY_TEXT)


def test_allowed_values_follow_the_decisions():
    assert schemas.EMOTION_LABELS == ("happy", "sad", "stressed", "angry", "depressed", "neutral")
    assert schemas.RISK_LEVELS == ("low", "moderate", "high")
    assert schemas.RISK_TRENDS == ("rising", "steady", "falling")
    assert schemas.SOURCES == ("text", "speech")


def test_error_templates_format_cleanly():
    assert "30" in schemas.ERR_AUDIO_TOO_LONG.format(max_seconds=30)
    assert "WAV" in schemas.ERR_AUDIO_TYPE.format(formats="WAV or MP3")


def test_schemas_has_no_streamlit_or_heavy_imports():
    source = open(schemas.__file__, encoding="utf-8").read()
    assert not re.search(r"^\s*(import|from)\s+(streamlit|tensorflow|transformers|librosa|torch)", source, re.M)
    assert not re.search(r"\bst\.\w+\(", source)
