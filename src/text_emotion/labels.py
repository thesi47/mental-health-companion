"""Mapping of dataset labels onto the project labels (decisions.md rows 1 and 14).

Pure Python: no Streamlit code and no heavy libraries. The tables below are the
agreed mapping; changing them changes every reported result, so record any change
in ``docs/shared/decisions.md``.
"""

from __future__ import annotations

from collections.abc import Iterable

from src.schemas import EMOTION_LABELS

# The 28 GoEmotions labels in the order of the official ``emotions.txt`` (the numeric
# ids used in the official TSV files are positions in this tuple; ``neutral`` is last).
GOEMOTIONS_LABELS: tuple[str, ...] = (
    "admiration",
    "amusement",
    "anger",
    "annoyance",
    "approval",
    "caring",
    "confusion",
    "curiosity",
    "desire",
    "disappointment",
    "disapproval",
    "disgust",
    "embarrassment",
    "excitement",
    "fear",
    "gratitude",
    "grief",
    "joy",
    "love",
    "nervousness",
    "optimism",
    "pride",
    "realization",
    "relief",
    "remorse",
    "sadness",
    "surprise",
    "neutral",
)

# GoEmotions label -> project label. Labels that are not listed are dropped.
GOEMOTIONS_TO_PROJECT: dict[str, str] = {
    **dict.fromkeys(
        ("joy", "amusement", "excitement", "gratitude", "pride", "relief", "optimism"), "happy"
    ),
    **dict.fromkeys(("sadness", "grief", "disappointment", "remorse"), "sad"),
    **dict.fromkeys(("anger", "annoyance", "disgust"), "angry"),
    **dict.fromkeys(("nervousness", "fear"), "stressed"),
    "neutral": "neutral",
}

# dair-ai/emotion label ids (0..5) in the order of the dataset card.
DAIR_LABELS: tuple[str, ...] = ("sadness", "joy", "love", "anger", "fear", "surprise")

# dair-ai/emotion label -> project label (``surprise`` is dropped; there is no neutral).
DAIR_TO_PROJECT: dict[str, str] = {
    "sadness": "sad",
    "joy": "happy",
    "love": "happy",
    "anger": "angry",
    "fear": "stressed",
}


def goemotions_names(ids: Iterable[int]) -> list[str]:
    """Turn GoEmotions numeric ids into label names (``ValueError`` for an unknown id)."""
    names = []
    for label_id in ids:
        if not 0 <= label_id < len(GOEMOTIONS_LABELS):
            raise ValueError(f"Unknown GoEmotions label id: {label_id}")
        names.append(GOEMOTIONS_LABELS[label_id])
    return names


def map_goemotions(names: Iterable[str]) -> str | None:
    """Project label for one GoEmotions example, or ``None`` if the example is dropped.

    Single-label examples only: an example with more than one label is dropped, and so
    is an example whose only label is not in ``GOEMOTIONS_TO_PROJECT``.
    """
    names = list(names)
    if len(names) != 1:
        return None
    return GOEMOTIONS_TO_PROJECT.get(names[0])


def map_dair(label: str | int) -> str | None:
    """Project label for a dair-ai/emotion label (name or numeric id), or ``None``."""
    if isinstance(label, int):
        if not 0 <= label < len(DAIR_LABELS):
            raise ValueError(f"Unknown dair-ai/emotion label id: {label}")
        label = DAIR_LABELS[label]
    return DAIR_TO_PROJECT.get(label)


# Guard against a label-list change in schemas.py that is not mirrored here.
assert set(GOEMOTIONS_TO_PROJECT.values()) <= set(EMOTION_LABELS)
assert set(DAIR_TO_PROJECT.values()) <= set(EMOTION_LABELS)
