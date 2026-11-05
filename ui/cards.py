"""Sprint 1 UI pieces: emotion card (FE-006) and error box (FE-007)."""
import math

import streamlit as st

# Covers every proposed label (decision 1) plus a fallback for unknown labels.
EMOTION_VIEW = {
    "happy": "😊",
    "sad": "😢",
    "stressed": "😣",
    "angry": "😠",
    "depressed": "😔",
    "neutral": "😐",
}
DEFAULT_EMOJI = "💬"


def _clamp01(value) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if math.isnan(v):
        return 0.0
    return max(0.0, min(1.0, v))


def emotion_card(result) -> None:
    """Show label, emoji, confidence bar and the top 3 scores of an EmotionResult."""
    label = str(getattr(result, "emotion", "") or "unknown")
    emoji = EMOTION_VIEW.get(label.lower(), DEFAULT_EMOJI)
    confidence = _clamp01(getattr(result, "confidence", 0))
    scores = getattr(result, "all_scores", None) or {}

    with st.container(border=True):
        st.markdown(f"#### {emoji} This looks like: **{label.capitalize()}**")
        st.progress(confidence, text=f"Confidence: {confidence:.0%}")
        top = sorted(scores.items(), key=lambda kv: _clamp01(kv[1]), reverse=True)[:3]
        if top:
            st.caption("Other possibilities")
            for name, score in top:
                s = _clamp01(score)
                st.progress(s, text=f"{str(name).capitalize()}: {s:.0%}")
        st.caption("This is an automatic estimate from your words, not a diagnosis.")


def error_box(message: str) -> None:
    """Friendly error: say what went wrong and how to fix it, no blame."""
    st.error(str(message) or "Something went wrong. Please try again.", icon="⚠️")
