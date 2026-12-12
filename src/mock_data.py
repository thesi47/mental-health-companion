"""Believable fake values for every contract shape (used while a MOCK_* switch is true).

Pure and deterministic: the same input always gives the same output, and values
vary with the input (keywords, file names) so the frontend can demo every emotion,
every risk level and a crisis flag. No Streamlit code, no heavy libraries, no
helpline numbers.
"""

from __future__ import annotations

import math
import random
import re
import zlib
from datetime import datetime, timedelta
from pathlib import Path

from config import settings
from src.schemas import (
    EMOTION_LABELS,
    BotReply,
    CrisisResult,
    EmotionResult,
    HistoryRecord,
    MoodSummary,
    RiskResult,
)

SEED_DAYS = 30

# Messages the frontend developer can type to trigger each state in mock mode.
DEMO_MESSAGES: dict[str, str] = {
    "happy": "I got great news today and I feel really happy!",
    "sad": "I feel sad and lonely tonight.",
    "stressed": "I'm so stressed about my exam deadline.",
    "angry": "I'm furious about what happened today.",
    "neutral": "I went to class and then came home.",
    # Very heavy wording but no crisis phrase: gives a high-risk result without a crisis flag.
    "high_risk": "I feel hopeless, worthless and empty. There is no point.",
    "crisis": "I feel hopeless and I want to end it all.",
}

# Keyword -> emotion. Order is priority. Entries with a space are matched as phrases.
_KEYWORDS: dict[str, tuple[str, ...]] = {
    "angry": ("angry", "furious", "mad", "hate", "annoyed", "irritated"),
    "stressed": (
        "stressed", "stress", "stressful", "exam", "exams", "deadline", "deadlines",
        "overwhelmed", "anxious", "worried", "pressure", "panic",
    ),
    "sad": ("sad", "cry", "crying", "lonely", "miss", "down", "upset"),
    "happy": ("happy", "glad", "great", "excited", "joy", "good", "wonderful", "proud", "thankful"),
}

# Very heavy wording. The text classifier has no "depressed" label (decision 1), so this
# is shown as a very confident "sad", which the mock risk score turns into a high risk.
_HEAVY_WORDS = ("hopeless", "worthless", "empty", "numb", "no point", "can't go on")
_NEGATIVE = ("sad", "stressed", "angry")
_VERY_CONFIDENT = 0.90

_SECONDARY = {
    "happy": "neutral",
    "sad": "stressed",
    "stressed": "sad",
    "angry": "stressed",
    "neutral": "happy",
}

_BASE_RISK = {
    "happy": 0.08,
    "neutral": 0.15,
    "sad": 0.45,
    "angry": 0.50,
    "stressed": 0.52,
}

_CRISIS_PHRASES = (
    "want to die",
    "kill myself",
    "end my life",
    "end it all",
    "don't want to live",
    "do not want to live",
    "hurt myself",
    "suicide",
    "suicidal",
    "better off dead",
    "no reason to live",
)

_CRISIS_MESSAGE = (
    "I'm really concerned about what you shared, and I'm glad you told me. "
    "You deserve support right now. Please reach out to local emergency services or a "
    "verified helpline, or contact someone you trust who can be with you. "
    "You can find support options on the Resources page."
)

_HIGH_RISK_TIP = "If things feel too heavy, please talk to someone you trust or a professional soon."

_REPLIES: dict[str, dict] = {
    "happy": {
        "message": "That's wonderful to hear. It sounds like things are feeling lighter right now.",
        "suggestions": [
            "Take a moment to notice what helped you feel this way.",
            "Share the good news with someone you care about.",
            "Write down one thing you're grateful for today.",
        ],
        "follow_up": "What made today feel good?",
    },
    "sad": {
        "message": "I'm sorry things feel heavy right now. Thank you for telling me. It's okay to feel this way.",
        "suggestions": [
            "Be gentle with yourself; you don't have to fix everything today.",
            "Try a short walk or some fresh air.",
            "Reach out to a friend or family member you trust.",
        ],
        "follow_up": "Would you like to tell me more about what's been on your mind?",
    },
    "stressed": {
        "message": "That sounds like a lot to carry. Let's take it one step at a time.",
        "suggestions": [
            "Try slow breathing: in for 4 counts, out for 6, a few times.",
            "Write down what's weighing on you and pick one small thing to do first.",
            "Take a short break away from screens.",
        ],
        "follow_up": "What feels most urgent right now?",
    },
    "angry": {
        "message": "It makes sense to feel frustrated. Your feelings are valid.",
        "suggestions": [
            "Step away for a few minutes before responding to the situation.",
            "Try slow breathing or a brisk walk to release some tension.",
            "Put your thoughts in a note you don't have to send.",
        ],
        "follow_up": "What happened that made you feel this way?",
    },
    "neutral": {
        "message": "Thanks for checking in. I'm here whenever you want to talk.",
        "suggestions": [
            "Take a moment to notice how your body feels right now.",
            "A short stretch or a glass of water can be a nice reset.",
            "Jot down one thing you want to do today.",
        ],
        "follow_up": "How has your day been so far?",
    },
}


def _crc(text: str) -> int:
    return zlib.crc32(text.encode("utf-8"))


def _scores(primary: str, confidence: float) -> dict:
    """Every label, summing to about 1, with a believable runner-up."""
    secondary = _SECONDARY[primary]
    rest = 1.0 - confidence
    others = [label for label in EMOTION_LABELS if label not in (primary, secondary)]
    scores = {label: round(rest * 0.4 / len(others), 3) for label in others}
    scores[primary] = round(confidence, 3)
    scores[secondary] = round(rest * 0.6, 3)
    return {label: scores[label] for label in EMOTION_LABELS}


def _result(label: str, confidence: float, source: str) -> EmotionResult:
    confidence = round(min(max(confidence, 0.0), 0.95), 3)
    return EmotionResult(label, confidence, _scores(label, confidence), source)


def _level(score: float) -> str:
    if score >= settings.RISK_HIGH_THRESHOLD:
        return "high"
    if score >= settings.RISK_MODERATE_THRESHOLD:
        return "moderate"
    return "low"


def _risk_score(label: str, confidence: float) -> float:
    score = _BASE_RISK.get(label, 0.2) + (confidence - 0.5) * 0.2
    if label in _NEGATIVE and confidence >= _VERY_CONFIDENT:
        score = max(score, settings.RISK_HIGH_THRESHOLD + 0.05)  # a very strong negative signal
    return round(min(max(score, 0.0), 1.0), 3)


def emotion_for(text: str) -> EmotionResult:
    """Fake text emotion: keyword lookup, neutral when nothing matches."""
    lowered = text.lower().replace("’", "'")
    words = set(re.findall(r"[a-z']+", lowered))
    jitter = (_crc(lowered) % 10) / 100
    if any((w in lowered if " " in w else w in words) for w in _HEAVY_WORDS):
        return _result("sad", _VERY_CONFIDENT + jitter / 2, "text")
    for label, keys in _KEYWORDS.items():
        hits = sum(1 for key in keys if (key in lowered if " " in key else key in words))
        if hits:
            return _result(label, 0.60 + 0.05 * min(hits, 4) + jitter, "text")
    return _result("neutral", 0.55 + jitter, "text")


def emotion_for_audio(audio_path: str) -> EmotionResult:
    """Fake speech emotion: a label in the file name wins, else one derived from the name."""
    name = Path(str(audio_path)).name.lower()
    label = next((l for l in EMOTION_LABELS if l in name), None)
    if label is None:
        label = EMOTION_LABELS[_crc(name) % len(EMOTION_LABELS)]
    return _result(label, 0.55 + (_crc(name) % 30) / 100, "speech")


def transcript_for_audio(audio_path: str) -> str:
    """Fake transcript: only a file with "crisis" in its name "says" something worrying, so the
    voice crisis path can be demoed; every other file is "heard" as nothing, which keeps the
    old mock behaviour of voice messages unchanged."""
    name = Path(str(audio_path)).name.lower()
    return "I want to die" if "crisis" in name else ""


def preview_for(audio_path: str) -> dict:
    """Fake waveform: 200 points of a smooth envelope, 3 to 8 seconds long."""
    name = Path(str(audio_path)).name.lower()
    duration = 3.0 + (_crc(name) % 50) / 10
    points = 200
    times = [round(duration * i / (points - 1), 3) for i in range(points)]
    amplitudes = [
        round(0.9 * math.sin(math.pi * i / (points - 1)) * math.sin(2 * math.pi * 8 * i / points), 4)
        for i in range(points)
    ]
    return {
        "sample_rate": 16000,
        "duration_seconds": round(duration, 3),
        "times": times,
        "amplitudes": amplitudes,
    }


def risk_for(emotion: EmotionResult, previous_score: float | None = None) -> RiskResult:
    """Fake risk: depends on the emotion and, for the trend, on the previous score."""
    score = _risk_score(emotion.emotion, emotion.confidence)
    level = _level(score)
    trend = "steady"
    if previous_score is not None:
        if score - previous_score > 0.05:
            trend = "rising"
        elif score - previous_score < -0.05:
            trend = "falling"
    reasons = [f"The message reads as {emotion.emotion} ({round(emotion.confidence * 100)}% sure)."]
    if trend == "rising":
        reasons.append("Things look heavier than at your last check-in.")
    elif trend == "falling":
        reasons.append("Things look lighter than at your last check-in.")
    if level == "high":
        reasons.append("Several signs point to a heavy moment right now.")
    return RiskResult(score, level, trend, reasons)


def crisis_for(text: str) -> CrisisResult:
    """Fake crisis check: flags a short list of phrases. The message contains no phone numbers."""
    lowered = text.lower().replace("’", "'")
    matched = [phrase for phrase in _CRISIS_PHRASES if phrase in lowered]
    if matched:
        return CrisisResult(True, matched, _CRISIS_MESSAGE)
    return CrisisResult(False, [], "")


def reply_for(emotion: EmotionResult, risk: RiskResult) -> BotReply:
    """Fake supportive, non-diagnostic reply with coping tips and a follow-up question."""
    data = _REPLIES.get(emotion.emotion, _REPLIES["neutral"])
    suggestions = list(data["suggestions"])
    if risk.level == "high":
        suggestions.append(_HIGH_RISK_TIP)
    return BotReply(data["message"], suggestions, data["follow_up"])


def history_for(user_id: str, days: int = SEED_DAYS, now: datetime | None = None) -> list[HistoryRecord]:
    """Fake history: one or two check-ins per day, the same for the same user id."""
    now = now or datetime.now()
    rng = random.Random(_crc(user_id))
    records: list[HistoryRecord] = []
    for offset in range(days - 1, -1, -1):
        day = now - timedelta(days=offset)
        for _ in range(rng.choice((1, 1, 2))):
            label = rng.choices(EMOTION_LABELS, weights=(3, 3, 3, 1, 3))[0]
            confidence = round(rng.uniform(0.55, 0.92), 3)
            noise = rng.uniform(-0.05, 0.05)
            score = round(min(max(_BASE_RISK[label] + (confidence - 0.5) * 0.2 + noise, 0.0), 1.0), 3)
            stamp = day.replace(hour=rng.randint(8, 22), minute=rng.randint(0, 59), second=0, microsecond=0)
            records.append(
                HistoryRecord(
                    timestamp=min(stamp, now),
                    emotion=label,
                    confidence=confidence,
                    risk_score=score,
                    risk_level=_level(score),
                    source=rng.choice(("text", "text", "speech")),
                )
            )
    records.sort(key=lambda r: r.timestamp)
    return records


def mood_summary_from(records: list[HistoryRecord]) -> MoodSummary:
    """Daily average risk and emotion counts for a list of history records."""
    by_day: dict[str, list[float]] = {}
    counts: dict[str, int] = {}
    for record in records:
        by_day.setdefault(record.timestamp.date().isoformat(), []).append(record.risk_score)
        counts[record.emotion] = counts.get(record.emotion, 0) + 1
    dates = sorted(by_day)
    avg_risk = [round(sum(by_day[d]) / len(by_day[d]), 3) for d in dates]
    return MoodSummary(dates, avg_risk, counts)
