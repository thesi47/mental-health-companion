"""Data shapes shared by the frontend and the backend (contract v1).

SHARED FILE: changing it needs both developers' agreement (open a
``contract-change`` Issue). The backend returns ready-made dataclasses; the
frontend only displays them. No Streamlit code here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

# --- Allowed values (decisions 1 and 2) ---------------------------------------------
EMOTION_LABELS: tuple[str, ...] = ("happy", "sad", "stressed", "angry", "depressed", "neutral")
RISK_LEVELS: tuple[str, ...] = ("low", "moderate", "high")
RISK_TRENDS: tuple[str, ...] = ("rising", "steady", "falling")
SOURCES: tuple[str, ...] = ("text", "speech")


# --- Errors (decision 7) --------------------------------------------------------------
class ServiceError(Exception):
    """Raised by the backend with a short, human-readable message.

    The frontend catches it and shows ``str(error)`` in a friendly box.
    Defined here and re-exported by ``src.services``.
    """


# Draft wording of common errors; the exact text is agreed with the frontend in Sprint 0.
ERR_EMPTY_TEXT = "Please write a message first."
ERR_EMPTY_AUDIO = "The audio file is empty. Please record or upload it again."
ERR_AUDIO_NOT_FOUND = "The audio file could not be found. Please upload it again."
ERR_AUDIO_TYPE = "This audio format is not supported. Please use {formats}."
ERR_AUDIO_TOO_LONG = "The audio is too long. Please keep it under {max_seconds} seconds."
ERR_DB_UNAVAILABLE = "Your history is not available right now. Please try again later."
ERR_EMPTY_USER_ID = "Please choose a nickname first."
ERR_AUDIO_UNREADABLE = "This audio file could not be read. Please try another file."
ERR_INVALID_DAYS = "Please choose a number of days above zero."
ERR_FEATURE_UNAVAILABLE = "This feature is not ready on this computer yet."


# --- The 7 shapes ----------------------------------------------------------------------
@dataclass
class EmotionResult:
    emotion: str  # one of EMOTION_LABELS
    confidence: float  # 0.0 to 1.0
    all_scores: dict  # {"sad": 0.61, "stressed": 0.30, ...}
    source: str  # "text" or "speech"


@dataclass
class RiskResult:
    score: float  # 0.0 to 1.0
    level: str  # "low" / "moderate" / "high"
    trend: str  # "rising" / "steady" / "falling"
    reasons: list  # short strings explaining the score


@dataclass
class CrisisResult:
    is_crisis: bool
    matched: list  # matched phrases
    message: str  # text shown to the user (empty when not a crisis)


@dataclass
class BotReply:
    message: str
    suggestions: list  # coping tips
    follow_up: str = ""  # may be empty


@dataclass
class ChatTurn:
    emotion: EmotionResult
    risk: RiskResult
    crisis: CrisisResult
    reply: BotReply
    timestamp: datetime


@dataclass
class HistoryRecord:
    timestamp: datetime
    emotion: str
    confidence: float
    risk_score: float
    risk_level: str
    source: str


@dataclass
class MoodSummary:
    dates: list  # ISO date strings "YYYY-MM-DD", oldest first
    avg_risk: list  # one average risk score (0-1) per date
    emotion_counts: dict = field(default_factory=dict)  # {"sad": 4, "happy": 2, ...}


__all__ = [
    "EMOTION_LABELS",
    "RISK_LEVELS",
    "RISK_TRENDS",
    "SOURCES",
    "ServiceError",
    "ERR_EMPTY_TEXT",
    "ERR_EMPTY_AUDIO",
    "ERR_AUDIO_NOT_FOUND",
    "ERR_AUDIO_TYPE",
    "ERR_AUDIO_TOO_LONG",
    "ERR_DB_UNAVAILABLE",
    "ERR_EMPTY_USER_ID",
    "ERR_AUDIO_UNREADABLE",
    "ERR_INVALID_DAYS",
    "ERR_FEATURE_UNAVAILABLE",
    "EmotionResult",
    "RiskResult",
    "CrisisResult",
    "BotReply",
    "ChatTurn",
    "HistoryRecord",
    "MoodSummary",
]
