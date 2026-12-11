"""The functions the frontend calls (contract v1).

SHARED FILE: changing a signature needs both developers' agreement (open a
``contract-change`` Issue). Each function checks its mock switch at call time:
while the switch is true it returns believable fake data from ``src.mock_data``;
otherwise it lazily imports the real implementation, so the frontend laptop can
run without TensorFlow, Transformers, Librosa or a database driver installed.

Errors: the backend never crashes the app. Anything the user can cause, and any
feature that is not ready, raises ``ServiceError`` with a short human message.
No Streamlit code here.
"""

from __future__ import annotations

import importlib
from datetime import datetime
from pathlib import Path

from config import settings
from src import mock_data
from src.schemas import (
    ERR_EMPTY_TEXT,
    ERR_EMPTY_USER_ID,
    ERR_FEATURE_UNAVAILABLE,
    ERR_INVALID_DAYS,
    BotReply,
    ChatTurn,
    CrisisResult,
    EmotionResult,
    HistoryRecord,
    MoodSummary,
    RiskResult,
    ServiceError,
)
from src.utils import audio_utils
from src.database import history_store, interim_history

__all__ = [
    "ServiceError",
    "process_message",
    "analyze_text",
    "analyze_audio",
    "get_audio_preview_data",
    "calculate_risk",
    "check_crisis",
    "get_reply",
    "get_history",
    "get_mood_summary",
    "delete_user_data",
]

_MAX_DAYS = 365
_ERR_BAD_INPUT = "Something went wrong with that message. Please try again."


# --- helpers ---------------------------------------------------------------------------
def _real(module_path: str, name: str):
    """Lazily import a real implementation; a missing one becomes a friendly ServiceError."""
    try:
        return getattr(importlib.import_module(module_path), name)
    except (ImportError, AttributeError) as exc:
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc


def _utf8_safe(value: str) -> str:
    """Replace characters that cannot be written as UTF-8 (lone surrogates from a broken paste)."""
    return value.encode("utf-8", "replace").decode("utf-8")


def _clean_user_id(user_id) -> str:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ServiceError(ERR_EMPTY_USER_ID)
    return _utf8_safe(user_id).strip()


def _clean_text(text) -> str:
    if not isinstance(text, str) or not text.strip():
        raise ServiceError(ERR_EMPTY_TEXT)
    return _utf8_safe(text).strip()


def _check_emotion(emotion) -> None:
    if not isinstance(emotion, EmotionResult):
        raise ServiceError(_ERR_BAD_INPUT)


def _check_risk(risk) -> None:
    if not isinstance(risk, RiskResult):
        raise ServiceError(_ERR_BAD_INPUT)


def _clean_days(days) -> int:
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= _MAX_DAYS:
        raise ServiceError(ERR_INVALID_DAYS)
    return days


def _check_audio(audio_path) -> Path:
    """Validate an audio file (mock and real mode alike) and return its path."""
    return audio_utils.validate_audio_file(audio_path)


def _escalate(risk: RiskResult) -> RiskResult:
    """A crisis flag always shows at least the high risk level."""
    reasons = list(risk.reasons) + ["The message contains words that suggest you may need support right now."]
    return RiskResult(max(risk.score, settings.RISK_HIGH_THRESHOLD), "high", risk.trend, reasons)


def _transcribe(path: Path) -> str:
    """Words spoken in the recording, or "" when none were heard or transcription is not
    available. A failure here never blocks the voice message: it falls back to the speech
    model alone, as before."""
    try:
        if settings.MOCK_TRANSCRIBE:
            return mock_data.transcript_for_audio(str(path)).strip()
        return _real("src.speech_emotion.transcribe", "transcribe_audio")(str(path)).strip()
    except ServiceError:
        return ""


def _fuse_with_transcript(speech: EmotionResult, transcript: str) -> EmotionResult:
    """Combine the speech result with the text model's reading of the transcript, when it is
    long enough to read; otherwise (or if the text model is not available) keep the speech result."""
    from src.speech_emotion import fusion  # light module: no heavy libraries

    if not fusion.usable_for_emotion(transcript):
        return speech
    try:
        text_emotion = analyze_text(transcript)
    except ServiceError:
        return speech
    return fusion.fuse(speech, text_emotion)


def _save_turn(user_id: str, turn: ChatTurn) -> None:
    """Keep only emotion, confidence, risk and source (never the raw text or audio)."""
    if settings.MOCK_DB:
        interim_history.add(
            user_id,
            HistoryRecord(
                timestamp=turn.timestamp,
                emotion=turn.emotion.emotion,
                confidence=turn.emotion.confidence,
                risk_score=turn.risk.score,
                risk_level=turn.risk.level,
                source=turn.emotion.source,
            ),
        )
    else:
        _real("src.database.crud", "save_turn")(user_id, turn)


# --- the contract ----------------------------------------------------------------------
def process_message(user_id: str, text: str | None = None, audio_path: str | None = None) -> ChatTurn:
    """Run the whole pipeline once: emotion, risk, crisis check, reply, save.

    If both ``text`` and ``audio_path`` are given, the text is used (fusion of the
    two is a later, optional feature).
    """
    try:
        return _process_message(user_id, text, audio_path)
    finally:
        # Privacy (decision 8): the temporary recording never outlives the call, also when
        # the text was used instead of it or when something failed.
        audio_utils.delete_temp_audio(audio_path)


def _process_message(user_id: str, text: str | None, audio_path: str | None) -> ChatTurn:
    user_id = _clean_user_id(user_id)
    has_text = isinstance(text, str) and text.strip() != ""
    has_audio = audio_path is not None and str(audio_path).strip() != ""
    if not has_text and not has_audio:
        raise ServiceError(ERR_EMPTY_TEXT)

    if has_text:
        text = _clean_text(text)
        emotion = analyze_text(text)
        risk = calculate_risk(user_id, emotion)
        crisis = check_crisis(text)
    else:
        path = _check_audio(audio_path)
        transcript = _transcribe(path)  # before analyze_audio deletes the recording
        emotion = analyze_audio(audio_path)
        if transcript:
            emotion = _fuse_with_transcript(emotion, transcript)
        risk = calculate_risk(user_id, emotion)
        # What was said is scanned for crisis phrases like a typed message. The transcript is
        # used here and dropped: it is never stored, returned or logged.
        crisis = check_crisis(transcript) if transcript else CrisisResult(False, [], "")
    if crisis.is_crisis:
        risk = _escalate(risk)
    if crisis.is_crisis and not settings.MOCK_CHATBOT:
        # A crisis flag always gets the calm crisis reply instead of normal chatter (Sprint 4).
        reply = _real("src.chatbot.response_generator", "get_crisis_reply")()
    else:
        reply = get_reply(user_id, emotion, risk)

    turn = ChatTurn(emotion, risk, crisis, reply, datetime.now())
    _save_turn(user_id, turn)
    return turn


def analyze_text(text: str) -> EmotionResult:
    text = _clean_text(text)
    if settings.MOCK_TEXT:
        return mock_data.emotion_for(text)
    return _real("src.text_emotion.predict", "predict_text_emotion")(text)


def analyze_audio(audio_path: str) -> EmotionResult:
    try:
        path = _check_audio(audio_path)
        if settings.MOCK_SPEECH:
            return mock_data.emotion_for_audio(str(path))
        return _real("src.speech_emotion.predict", "predict_speech_emotion")(str(path))
    finally:
        # Privacy (decision 8): delete the temporary recording right after analysis, even
        # when validation or the analysis failed. Files outside USER_AUDIO_DIR are never touched.
        audio_utils.delete_temp_audio(audio_path)


def get_audio_preview_data(audio_path: str) -> dict:
    path = _check_audio(audio_path)
    if settings.MOCK_SPEECH:
        return mock_data.preview_for(str(path))
    return _real("src.speech_emotion.preview", "get_audio_preview_data")(str(path))


def calculate_risk(user_id: str, emotion: EmotionResult) -> RiskResult:
    user_id = _clean_user_id(user_id)
    _check_emotion(emotion)
    if settings.MOCK_RISK:
        return mock_data.risk_for(emotion, history_store.last_score(user_id))
    return _real("src.risk_scoring.scorer", "calculate_risk")(user_id, emotion)


def check_crisis(text: str) -> CrisisResult:
    text = _clean_text(text)
    if settings.MOCK_RISK:
        return mock_data.crisis_for(text)
    return _real("src.risk_scoring.crisis_detector", "check_crisis")(text)


def get_reply(user_id: str, emotion: EmotionResult, risk: RiskResult) -> BotReply:
    user_id = _clean_user_id(user_id)
    _check_emotion(emotion)
    _check_risk(risk)
    if settings.MOCK_CHATBOT:
        return mock_data.reply_for(emotion, risk)
    return _real("src.chatbot.response_generator", "get_reply")(user_id, emotion, risk)


def get_history(user_id: str, days: int = 30) -> list[HistoryRecord]:
    user_id = _clean_user_id(user_id)
    days = _clean_days(days)
    if settings.MOCK_DB:
        interim_history.ensure_seeded(user_id, lambda: mock_data.history_for(user_id, mock_data.SEED_DAYS))
        return interim_history.records(user_id, days)
    return _real("src.database.crud", "get_history")(user_id, days)


def get_mood_summary(user_id: str, days: int = 30) -> MoodSummary:
    user_id = _clean_user_id(user_id)
    days = _clean_days(days)
    if settings.MOCK_DB:
        return mock_data.mood_summary_from(get_history(user_id, days))
    return _real("src.database.crud", "get_mood_summary")(user_id, days)


def delete_user_data(user_id: str) -> bool:
    user_id = _clean_user_id(user_id)
    if settings.MOCK_DB:
        interim_history.clear(user_id)
        return True
    return bool(_real("src.database.crud", "delete_user_data")(user_id))
