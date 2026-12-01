"""Risk scoring v1 (BE-018): a weighted, time-decayed score over recent check-ins.

How it works (all numbers live in ``config/settings.py``):

1. Every check-in (the new message plus the user's recent records) gets a "heaviness"
   from 0 to 1: ``confidence * weight(emotion) + (1 - confidence) * weight(neutral)``.
   Speech results are pulled toward neutral and count less, because the speech model is
   only about 54 % accurate (acted speech), so one voice message cannot raise the level alone.
2. Recent check-ins count more: a record loses half of its weight every
   ``RISK_HALF_LIFE_HOURS``; records older than ``RISK_WINDOW_HOURS`` are ignored.
3. The base score is the weighted mean of the heaviness values.
4. A sustained-heaviness bonus (up to +0.25) is added when most recent check-ins were heavy
   and there are several of them, so a run of sad messages reaches "high" while a single one
   stays "moderate".
5. The score is clamped to 0-1 and mapped to a level with the thresholds in settings.
6. The trend compares the score before this message (history only) with the new score.

Only emotion, confidence, source and time are read; never the message text or audio
(decision 12). No Streamlit code here. No diagnostic wording in the reasons.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

from config import settings
from src.database import interim_history
from src.schemas import ERR_EMPTY_USER_ID, EmotionResult, RiskResult, ServiceError

HEAVY_THRESHOLD = 0.40  # a check-in at or above this counts as "heavy"
SUSTAIN_BONUS = 0.25  # largest bonus for sustained heaviness
SUSTAIN_EVENTS = 3  # earlier check-ins needed for the full bonus
TREND_DELTA = 0.05  # score change that counts as rising or falling
SPEECH_SHRINK = 0.5  # how much of a speech result's distance from neutral is kept

# (heaviness, weight, source, age in hours) for one check-in
_Event = tuple


def _weights() -> dict:
    return settings.RISK_EMOTION_WEIGHTS


def _heaviness(emotion: str, confidence: float, source: str) -> float:
    """How heavy one check-in is, from 0 to 1."""
    weights = _weights()
    neutral = weights["neutral"]
    try:
        conf = float(confidence)
    except (TypeError, ValueError):
        conf = 0.0
    if math.isnan(conf):
        conf = 0.0
    conf = min(1.0, max(0.0, conf))
    value = conf * weights.get(emotion, neutral) + (1.0 - conf) * neutral
    if source == "speech":
        value = neutral + SPEECH_SHRINK * (value - neutral)
    return min(1.0, max(0.0, value))


def _event_weight(source: str, age_hours: float) -> float:
    decay = 0.5 ** (max(0.0, age_hours) / settings.RISK_HALF_LIFE_HOURS)
    return decay * (settings.RISK_SPEECH_WEIGHT if source == "speech" else 1.0)


def _score(events: list) -> tuple[float, float, int]:
    """Score, heavy share and number of events for a list of (heaviness, weight) pairs."""
    total = sum(weight for _, weight in events)
    if not events or total <= 0:
        return 0.0, 0.0, 0
    base = sum(h * weight for h, weight in events) / total
    heavy_share = sum(weight for h, weight in events if h >= HEAVY_THRESHOLD) / total
    sustained = min(1.0, (len(events) - 1) / SUSTAIN_EVENTS)
    score = base + SUSTAIN_BONUS * heavy_share * sustained
    return min(1.0, max(0.0, score)), heavy_share, len(events)


def level_for(score: float) -> str:
    if score >= settings.RISK_HIGH_THRESHOLD:
        return "high"
    if score >= settings.RISK_MODERATE_THRESHOLD:
        return "moderate"
    return "low"


def _history_events(user_id: str, now: datetime) -> list:
    cutoff = now - timedelta(hours=settings.RISK_WINDOW_HOURS)
    records = [r for r in interim_history.records(user_id) if cutoff <= r.timestamp <= now]
    records = records[-settings.RISK_MAX_EVENTS :]
    return [
        (
            _heaviness(r.emotion, r.confidence, r.source),
            _event_weight(r.source, (now - r.timestamp).total_seconds() / 3600),
        )
        for r in records
    ]


def calculate_risk(user_id: str, latest: EmotionResult, now: datetime | None = None) -> RiskResult:
    """Risk of the user's current state from the new result plus recent history.

    ``now`` is only for tests. The new result is not in the history yet; the caller saves
    it after this call.
    """
    if not isinstance(user_id, str) or not user_id.strip():
        raise ServiceError(ERR_EMPTY_USER_ID)
    now = now or datetime.now()

    history = _history_events(user_id.strip(), now)
    new_event = (_heaviness(latest.emotion, latest.confidence, latest.source), _event_weight(latest.source, 0.0))
    score, heavy_share, count = _score(history + [new_event])
    score = round(score, 4)
    level = level_for(score)

    trend = "steady"
    if history:
        before, _, _ = _score(history)
        if score - before > TREND_DELTA:
            trend = "rising"
        elif score - before < -TREND_DELTA:
            trend = "falling"

    reasons = [f"The message reads as {latest.emotion} ({round(min(1.0, max(0.0, latest.confidence)) * 100)}% sure)."]
    if latest.source == "speech":
        reasons.append("This comes from your voice, which is a rough hint, so it counts for less.")
    if trend == "rising":
        reasons.append("Things look heavier than at your last check-ins.")
    elif trend == "falling":
        reasons.append("Things look lighter than at your last check-ins.")
    if count >= SUSTAIN_EVENTS + 1 and heavy_share >= 0.6:
        reasons.append("Several recent check-ins have felt heavy.")
    if level == "high":
        reasons.append("Several signs point to a heavy moment right now.")
    return RiskResult(score, level, trend, reasons)
