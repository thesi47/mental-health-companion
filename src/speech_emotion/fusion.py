"""Combine the speech model and the text model for one voice message (Sprint 7).

The text model reads the words (transcript) and is the stronger one (about 75-78% on its test
set against about 54% for the speech model), so it gets the larger weight. A transcript that
is too short to read an emotion from is used for the crisis check only. The result keeps
``source="speech"``: the message was spoken, so the reply and the risk scorer still treat it
with the extra care they give to voice. Pure functions, no heavy imports, no Streamlit code.
"""

from __future__ import annotations

from src.schemas import EMOTION_LABELS, EmotionResult

TEXT_WEIGHT = 0.6  # the speech model gets 1 - TEXT_WEIGHT
MIN_WORDS = 3  # shorter transcripts are not scored by the text model


def usable_for_emotion(transcript: str) -> bool:
    return len((transcript or "").split()) >= MIN_WORDS


def fuse(speech: EmotionResult, text: EmotionResult, text_weight: float = TEXT_WEIGHT) -> EmotionResult:
    """Weighted average of the two score tables, renormalised; the best label wins."""
    weight = min(1.0, max(0.0, float(text_weight)))
    scores = {
        label: (1.0 - weight) * float(speech.all_scores.get(label, 0.0))
        + weight * float(text.all_scores.get(label, 0.0))
        for label in EMOTION_LABELS
    }
    total = sum(scores.values())
    if total <= 0:
        return speech  # nothing usable in either table: keep the speech result
    scores = {label: round(value / total, 4) for label, value in scores.items()}
    best = max(EMOTION_LABELS, key=lambda label: scores[label])
    return EmotionResult(best, scores[best], scores, "speech")
