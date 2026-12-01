"""Tests for src/services.py and src/mock_data.py (BE-004), all in mock mode unless noted."""

import inspect
import re
import subprocess
import sys
import types
import wave
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from config import settings
from src import mock_data, schemas, services
from src.schemas import (
    EMOTION_LABELS,
    BotReply,
    ChatTurn,
    CrisisResult,
    EmotionResult,
    HistoryRecord,
    MoodSummary,
    RiskResult,
    ServiceError,
)
from src.database import interim_history

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PARAMS = {
    "process_message": ["user_id", "text", "audio_path"],
    "analyze_text": ["text"],
    "analyze_audio": ["audio_path"],
    "get_audio_preview_data": ["audio_path"],
    "calculate_risk": ["user_id", "emotion"],
    "check_crisis": ["text"],
    "get_reply": ["user_id", "emotion", "risk"],
    "get_history": ["user_id", "days"],
    "get_mood_summary": ["user_id", "days"],
    "delete_user_data": ["user_id"],
}


@pytest.fixture(autouse=True)
def mock_mode(monkeypatch):
    """Every test starts in full mock mode with default limits and an empty history."""
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB"):
        monkeypatch.setattr(settings, name, True)
    monkeypatch.setattr(settings, "ALLOWED_AUDIO_FORMATS", ("wav", "mp3"))
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 30)
    monkeypatch.setattr(settings, "RISK_MODERATE_THRESHOLD", 0.40)
    monkeypatch.setattr(settings, "RISK_HIGH_THRESHOLD", 0.70)
    interim_history.reset_all()
    yield
    interim_history.reset_all()


def make_wav(path: Path, seconds: float = 1.0, rate: int = 8000) -> Path:
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes(b"\x00\x00" * int(seconds * rate))
    return path


def emotion(label: str, confidence: float = 0.8) -> EmotionResult:
    return EmotionResult(label, confidence, {label: confidence}, "text")


# --- the contract -----------------------------------------------------------------------
@pytest.mark.parametrize("name, params", CONTRACT_PARAMS.items())
def test_every_contract_function_exists_with_contract_parameters(name, params):
    assert list(inspect.signature(getattr(services, name)).parameters) == params


def test_service_error_is_reexported():
    assert services.ServiceError is schemas.ServiceError


def test_optional_arguments_are_optional():
    sig = inspect.signature(services.process_message).parameters
    assert sig["text"].default is None and sig["audio_path"].default is None
    assert inspect.signature(services.get_history).parameters["days"].default == 30


# --- text emotion -----------------------------------------------------------------------
@pytest.mark.parametrize("label", EMOTION_LABELS)
def test_demo_messages_trigger_each_emotion(label):
    result = services.analyze_text(mock_data.DEMO_MESSAGES[label])
    assert isinstance(result, EmotionResult)
    assert result.emotion == label and result.source == "text"
    assert 0.0 <= result.confidence <= 1.0


def test_text_scores_cover_every_label_and_sum_to_about_one():
    result = services.analyze_text("I'm so stressed about my exam.")
    assert set(result.all_scores) == set(EMOTION_LABELS)
    assert sum(result.all_scores.values()) == pytest.approx(1.0, abs=0.01)
    assert max(result.all_scores, key=result.all_scores.get) == result.emotion


def test_text_mock_is_deterministic():
    assert services.analyze_text("I feel sad today") == services.analyze_text("I feel sad today")


def test_keywords_match_whole_words_only():
    assert services.analyze_text("She made a download").emotion == "neutral"


@pytest.mark.parametrize("bad", ["", "   ", "\n\t", None, 42])
def test_empty_text_raises_service_error(bad):
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_EMPTY_TEXT)):
        services.analyze_text(bad)


# --- speech emotion and audio validation --------------------------------------------------
def test_analyze_audio_returns_a_speech_result(tmp_path):
    result = services.analyze_audio(str(make_wav(tmp_path / "clip.wav")))
    assert isinstance(result, EmotionResult) and result.source == "speech"
    assert result.emotion in EMOTION_LABELS


def test_a_label_in_the_file_name_wins(tmp_path):
    result = services.analyze_audio(str(make_wav(tmp_path / "angry_demo.wav")))
    assert result.emotion == "angry"


def test_audio_preview_data_has_matching_arrays(tmp_path):
    data = services.get_audio_preview_data(str(make_wav(tmp_path / "clip.wav")))
    assert len(data["times"]) == len(data["amplitudes"]) > 0
    assert data["duration_seconds"] > 0 and data["sample_rate"] > 0


@pytest.mark.parametrize("func", [services.analyze_audio, services.get_audio_preview_data])
def test_audio_missing_file(func, tmp_path):
    for bad in (None, "", str(tmp_path / "nope.wav")):
        with pytest.raises(ServiceError, match=re.escape(schemas.ERR_AUDIO_NOT_FOUND)):
            func(bad)


def test_audio_wrong_type(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("hello")
    with pytest.raises(ServiceError, match="WAV or MP3"):
        services.analyze_audio(str(path))


def test_audio_empty_file(tmp_path):
    path = tmp_path / "empty.wav"
    path.write_bytes(b"")
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_EMPTY_AUDIO)):
        services.analyze_audio(str(path))


def test_audio_with_no_frames_counts_as_empty(tmp_path):
    path = make_wav(tmp_path / "silent.wav", seconds=0)
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_EMPTY_AUDIO)):
        services.analyze_audio(str(path))


def test_audio_unreadable_wav(tmp_path):
    path = tmp_path / "broken.wav"
    path.write_bytes(b"this is not a wav file at all")
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_AUDIO_UNREADABLE)):
        services.analyze_audio(str(path))


def test_audio_too_long_uses_the_configured_limit(tmp_path, monkeypatch):
    path = make_wav(tmp_path / "long.wav", seconds=3)
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 2)
    with pytest.raises(ServiceError, match="under 2 seconds"):
        services.analyze_audio(str(path))
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 5)
    assert services.analyze_audio(str(path)).source == "speech"


def test_mp3_is_accepted_by_the_validator(tmp_path):
    path = tmp_path / "voice.mp3"
    path.write_bytes(b"\xff\xfb\x90\x00" * 100)  # fake bytes: mock mode never decodes them
    assert services.analyze_audio(str(path)).source == "speech"


# --- crisis check -------------------------------------------------------------------------
def test_crisis_demo_message_is_flagged():
    result = services.check_crisis(mock_data.DEMO_MESSAGES["crisis"])
    assert isinstance(result, CrisisResult) and result.is_crisis
    assert "end it all" in result.matched and result.message


def test_crisis_detection_ignores_case_and_curly_apostrophes():
    assert services.check_crisis("I DON’T WANT TO LIVE anymore").is_crisis


def test_non_crisis_text_is_not_flagged():
    for label in EMOTION_LABELS:
        result = services.check_crisis(mock_data.DEMO_MESSAGES[label])
        assert result == CrisisResult(False, [], "")


def test_crisis_message_has_no_invented_helpline_numbers():
    message = services.check_crisis(mock_data.DEMO_MESSAGES["crisis"]).message
    assert not re.search(r"\d", message)


def test_empty_text_in_crisis_check_raises():
    with pytest.raises(ServiceError):
        services.check_crisis("  ")


# --- risk ---------------------------------------------------------------------------------
@pytest.mark.parametrize("label, level", [("happy", "low"), ("neutral", "low"), ("stressed", "moderate"),
                                           ("sad", "moderate")])
def test_every_risk_level_is_reachable(label, level):
    risk = services.calculate_risk("anna", emotion(label))
    assert isinstance(risk, RiskResult)
    assert risk.level == level and 0.0 <= risk.score <= 1.0
    assert risk.trend == "steady" and risk.reasons


def test_risk_levels_follow_the_settings_thresholds(monkeypatch):
    monkeypatch.setattr(settings, "RISK_MODERATE_THRESHOLD", 0.05)
    monkeypatch.setattr(settings, "RISK_HIGH_THRESHOLD", 0.10)
    assert services.calculate_risk("anna", emotion("happy")).level == "high"


def _record(score: float) -> HistoryRecord:
    return HistoryRecord(datetime.now(), "sad", 0.7, score, "moderate", "text")


@pytest.mark.parametrize("previous, trend", [(0.10, "rising"), (0.90, "falling"), (0.50, "steady")])
def test_risk_trend_compares_with_the_last_record(previous, trend):
    interim_history.add("anna", _record(previous))
    risk = services.calculate_risk("anna", emotion("sad", 0.75))  # score about 0.5
    assert risk.trend == trend


def test_risk_needs_a_user_id():
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_EMPTY_USER_ID)):
        services.calculate_risk("  ", emotion("sad"))


# --- replies ------------------------------------------------------------------------------
@pytest.mark.parametrize("label", EMOTION_LABELS)
def test_reply_is_supportive_and_complete(label):
    risk = services.calculate_risk("anna", emotion(label))
    reply = services.get_reply("anna", emotion(label), risk)
    assert isinstance(reply, BotReply)
    assert reply.message and len(reply.suggestions) >= 3 and reply.follow_up


def test_high_risk_reply_points_to_trusted_people_or_professionals():
    risk = RiskResult(0.9, "high", "rising", [])
    reply = services.get_reply("anna", emotion("sad"), risk)
    assert any("professional" in tip for tip in reply.suggestions)


def test_replies_never_use_diagnostic_wording():
    risk = RiskResult(0.9, "high", "rising", [])
    for label in EMOTION_LABELS:
        reply = services.get_reply("anna", emotion(label), risk)
        text = " ".join([reply.message, reply.follow_up, *reply.suggestions]).lower()
        assert not re.search(r"\b(diagnos|disorder|you have depression|you are depressed|patient)", text)


# --- process_message ----------------------------------------------------------------------
def test_process_message_with_text_builds_a_full_turn():
    turn = services.process_message("anna", text=mock_data.DEMO_MESSAGES["stressed"])
    assert isinstance(turn, ChatTurn)
    assert turn.emotion.emotion == "stressed" and turn.risk.level == "moderate"
    assert not turn.crisis.is_crisis and turn.reply.message
    assert isinstance(turn.timestamp, datetime)


def test_process_message_with_audio(tmp_path):
    turn = services.process_message("anna", audio_path=str(make_wav(tmp_path / "sad_voice.wav")))
    assert turn.emotion.source == "speech" and turn.emotion.emotion == "sad"
    assert turn.crisis == CrisisResult(False, [], "")


def test_text_wins_when_both_text_and_audio_are_given(tmp_path):
    wav = make_wav(tmp_path / "angry.wav")
    turn = services.process_message("anna", text="I am so happy", audio_path=str(wav))
    assert turn.emotion.source == "text" and turn.emotion.emotion == "happy"


def test_crisis_forces_the_high_risk_level():
    turn = services.process_message("anna", text="I want to die but I also feel a bit good")
    assert turn.crisis.is_crisis
    assert turn.risk.level == "high" and turn.risk.score >= settings.RISK_HIGH_THRESHOLD
    assert any("support" in reason for reason in turn.risk.reasons)


def test_process_message_needs_text_or_audio():
    for kwargs in ({}, {"text": "  "}, {"text": None, "audio_path": ""}):
        with pytest.raises(ServiceError, match=re.escape(schemas.ERR_EMPTY_TEXT)):
            services.process_message("anna", **kwargs)


def test_process_message_needs_a_user_id():
    with pytest.raises(ServiceError):
        services.process_message("", text="hello")


def test_process_message_propagates_audio_errors(tmp_path):
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_AUDIO_NOT_FOUND)):
        services.process_message("anna", audio_path=str(tmp_path / "missing.wav"))


def test_trend_is_based_on_previous_messages():
    first = services.process_message("anna", text=mock_data.DEMO_MESSAGES["happy"])
    second = services.process_message("anna", text=mock_data.DEMO_MESSAGES["high_risk"])
    third = services.process_message("anna", text=mock_data.DEMO_MESSAGES["happy"])
    assert (first.risk.trend, second.risk.trend, third.risk.trend) == ("steady", "rising", "falling")


def test_a_saved_turn_keeps_no_raw_text():
    secret = "my private sentence about being happy"
    services.process_message("anna", text=secret)
    newest = services.get_history("anna", 1)[-1]
    assert secret not in repr(newest)
    assert [f for f in newest.__dataclass_fields__] == [
        "timestamp", "emotion", "confidence", "risk_score", "risk_level", "source"]
    assert newest.emotion == "happy" and newest.source == "text"


# --- history, summary, delete ------------------------------------------------------------
def test_history_is_seeded_sorted_and_deterministic_per_user():
    records = services.get_history("anna", 30)
    assert len(records) >= 30 and all(isinstance(r, HistoryRecord) for r in records)
    assert records == sorted(records, key=lambda r: r.timestamp)
    assert all(r.emotion in EMOTION_LABELS and r.risk_level in schemas.RISK_LEVELS for r in records)
    fixed_now = datetime(2026, 6, 15, 12, 0)
    assert mock_data.history_for("anna", 5, now=fixed_now) == mock_data.history_for("anna", 5, now=fixed_now)
    assert mock_data.history_for("anna", 5, now=fixed_now) != mock_data.history_for("ben", 5, now=fixed_now)


def test_history_days_filter_limits_the_range():
    seven = services.get_history("anna", 7)
    cutoff = datetime.combine(datetime.now().date() - timedelta(days=6), datetime.min.time())
    assert seven and all(r.timestamp >= cutoff for r in seven)
    assert len(seven) < len(services.get_history("anna", 30))


@pytest.mark.parametrize("bad", [0, -1, 366, "7", 7.5, None, True])
def test_invalid_days_raise_service_error(bad):
    for func in (services.get_history, services.get_mood_summary):
        with pytest.raises(ServiceError, match=re.escape(schemas.ERR_INVALID_DAYS)):
            func("anna", bad)


def test_mood_summary_matches_the_history():
    records = services.get_history("anna", 14)
    summary = services.get_mood_summary("anna", 14)
    assert isinstance(summary, MoodSummary)
    assert len(summary.dates) == len(summary.avg_risk) > 0
    assert summary.dates == sorted(summary.dates)
    assert sum(summary.emotion_counts.values()) == len(records)
    assert all(0.0 <= value <= 1.0 for value in summary.avg_risk)
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) for d in summary.dates)


def test_new_messages_show_up_in_history_and_summary():
    before = len(services.get_history("anna", 30))
    services.process_message("anna", text=mock_data.DEMO_MESSAGES["sad"])
    assert len(services.get_history("anna", 30)) == before + 1
    assert sum(services.get_mood_summary("anna", 30).emotion_counts.values()) == before + 1


def test_delete_user_data_removes_only_that_users_records():
    services.get_history("anna", 30)
    services.get_history("ben", 30)
    assert services.delete_user_data("anna") is True
    assert services.get_history("anna", 30) == []
    assert services.get_mood_summary("anna", 30) == MoodSummary([], [], {})
    assert len(services.get_history("ben", 30)) > 0


def test_history_stays_empty_after_delete_until_new_messages():
    services.get_history("anna", 30)
    services.delete_user_data("anna")
    services.process_message("anna", text="I feel good today")
    assert len(services.get_history("anna", 30)) == 1


def test_delete_for_unknown_or_blank_user():
    assert services.delete_user_data("nobody") is True
    with pytest.raises(ServiceError):
        services.delete_user_data("   ")


# --- real branch (switch off) --------------------------------------------------------------
@pytest.mark.parametrize(
    "switch, call",
    [
        # MOCK_TEXT is covered in test_text_predict.py (the real predictor exists since BE-010)
        # check_crisis is covered in test_crisis_detector.py (the real detector exists since BE-019)
        ("MOCK_RISK", lambda: services.check_crisis("hello")),
        # calculate_risk is covered in test_risk_scorer.py (the real scorer exists since BE-018)
        ("MOCK_CHATBOT", lambda: services.get_reply("anna", emotion("sad"), RiskResult(0.1, "low", "steady", []))),
        ("MOCK_DB", lambda: services.get_history("anna", 7)),
        ("MOCK_DB", lambda: services.get_mood_summary("anna", 7)),
        ("MOCK_DB", lambda: services.delete_user_data("anna")),
    ],
)
def test_real_branch_without_an_implementation_raises_a_friendly_error(monkeypatch, switch, call):
    monkeypatch.setattr(settings, switch, False)
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_FEATURE_UNAVAILABLE)):
        call()


def test_real_analyze_audio_without_a_downloaded_model(monkeypatch, tmp_path):
    """The real code exists since Sprint 2 (BE-015); without the model files it says "not ready"."""
    monkeypatch.setattr(settings, "MOCK_SPEECH", False)
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path / "no_models")
    wav = str(make_wav(tmp_path / "clip.wav"))
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_FEATURE_UNAVAILABLE)):
        services.analyze_audio(wav)


def test_real_audio_functions_are_missing_without_their_module(monkeypatch, tmp_path):
    """If a real module cannot be imported, the friendly error is raised (not an ImportError)."""
    monkeypatch.setattr(settings, "MOCK_SPEECH", False)
    monkeypatch.setitem(sys.modules, "src.speech_emotion.predict", None)  # makes the import fail
    monkeypatch.setitem(sys.modules, "src.speech_emotion.preview", None)
    wav = str(make_wav(tmp_path / "clip.wav"))
    for func in (services.analyze_audio, services.get_audio_preview_data):
        with pytest.raises(ServiceError, match=re.escape(schemas.ERR_FEATURE_UNAVAILABLE)):
            func(wav)


def test_real_branch_is_imported_lazily_and_called_with_cleaned_input(monkeypatch):
    seen = []
    fake = types.SimpleNamespace(
        predict_text_emotion=lambda text: seen.append(text) or EmotionResult("sad", 0.9, {"sad": 0.9}, "text")
    )
    monkeypatch.setitem(sys.modules, "src.text_emotion.predict", fake)
    monkeypatch.setattr(settings, "MOCK_TEXT", False)
    assert services.analyze_text("  hello  ").emotion == "sad"
    assert seen == ["hello"]


def test_process_message_mixes_real_and_mock_parts(monkeypatch):
    fake = types.SimpleNamespace(
        predict_text_emotion=lambda text: EmotionResult("angry", 0.9, {"angry": 0.9}, "text")
    )
    monkeypatch.setitem(sys.modules, "src.text_emotion.predict", fake)
    monkeypatch.setattr(settings, "MOCK_TEXT", False)
    turn = services.process_message("anna", text="whatever")
    assert turn.emotion.emotion == "angry" and turn.reply.message


def test_saving_with_the_database_switch_off_uses_the_real_storage(monkeypatch):
    saved = []
    fake = types.SimpleNamespace(save_turn=lambda user_id, turn: saved.append((user_id, turn)))
    monkeypatch.setitem(sys.modules, "src.database.crud", fake)
    monkeypatch.setattr(settings, "MOCK_DB", False)
    turn = services.process_message("anna", text="I feel good")
    assert saved == [("anna", turn)]
    assert interim_history.records("anna") == []


# --- architecture rules --------------------------------------------------------------------
def test_importing_services_loads_no_heavy_libraries():
    code = (
        "import sys, src.services\n"
        "heavy = ['tensorflow', 'torch', 'transformers', 'librosa', 'soundfile', 'streamlit', 'mysql']\n"
        "print([m for m in heavy if m in sys.modules])"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"


def test_no_streamlit_code_inside_src():
    for path in (REPO_ROOT / "src").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+streamlit", source, re.M), path
        assert not re.search(r"\bst\.\w+\(", source), path


# --- the "depressed" label is not a classifier label (decision 1) -----------------------------
def test_depressed_is_not_a_label():
    assert "depressed" not in EMOTION_LABELS
    assert "depressed" not in mock_data.DEMO_MESSAGES


def test_high_risk_demo_gives_a_high_risk_without_a_crisis_flag():
    text = mock_data.DEMO_MESSAGES["high_risk"]
    result = services.analyze_text(text)
    assert result.emotion == "sad" and result.confidence >= 0.90
    assert not services.check_crisis(text).is_crisis
    turn = services.process_message("anna", text=text)
    assert turn.risk.level == "high" and not turn.crisis.is_crisis
    assert any("professional" in tip or "trust" in tip for tip in turn.reply.suggestions)


def test_ordinary_sad_text_stays_moderate():
    risk = services.calculate_risk("anna", services.analyze_text(mock_data.DEMO_MESSAGES["sad"]))
    assert risk.level == "moderate"


@pytest.mark.parametrize("text", [
    "Everything feels hopeless", "I feel numb and empty", "There is no point", "I can't go on like this",
    "I am so stressed about my exam deadline, I am overwhelmed and anxious and worried",
    "I'm angry, furious, mad and I hate it", "I am sad, crying, lonely and upset",
])
def test_no_mock_output_uses_a_dropped_label(text):
    result = services.analyze_text(text)
    assert result.emotion in EMOTION_LABELS and set(result.all_scores) == set(EMOTION_LABELS)


def test_mock_history_only_uses_current_labels():
    for user in ("anna", "ben", "carol"):
        assert {r.emotion for r in services.get_history(user, 30)} <= set(EMOTION_LABELS)
