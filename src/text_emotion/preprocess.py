"""Cleaning and tokenization for the text emotion models (BE-006).

Deliberately light: transformers work best on near-raw text, and the baseline's
vectorizer lowercases for itself. Pure Python (standard library only), no Streamlit code.
"""

from __future__ import annotations

import re
import unicodedata

from src.schemas import ERR_EMPTY_TEXT, ServiceError

# Longer input is cut instead of failing (the DistilBERT tokenizer truncates again to its own limit).
MAX_INPUT_CHARS = 2000

_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_MENTION = re.compile(r"(?<!\w)@\w+")
# GoEmotions masks names and religions with these placeholders.
_PLACEHOLDER = re.compile(r"\[(?:NAME|RELIGION)\]")
_SPACES = re.compile(r"\s+")
_TOKEN = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def clean_text(text) -> str:
    """Return ``text`` normalised for the models; ``""`` for ``None`` or non-text blanks.

    Steps: Unicode NFKC, straight apostrophes, drop control characters, URLs,
    ``@mentions`` and the GoEmotions placeholders, collapse whitespace, cut at
    ``MAX_INPUT_CHARS``. Case, punctuation and emojis are kept on purpose.
    """
    if text is None:
        return ""
    text = unicodedata.normalize("NFKC", str(text))
    text = text.replace("’", "'").replace("‘", "'")
    text = "".join(ch for ch in text if ch.isprintable() or ch.isspace())
    text = _URL.sub(" ", text)
    text = _MENTION.sub(" ", text)
    text = _PLACEHOLDER.sub(" ", text)
    text = _SPACES.sub(" ", text).strip()
    return text[:MAX_INPUT_CHARS].rstrip()


def tokenize(text) -> list[str]:
    """Lowercase word tokens; keeps contractions such as ``don't`` (negations matter for emotion)."""
    return _TOKEN.findall(clean_text(text).lower())


def prepare_input(text) -> str:
    """Clean user text for prediction; raise ``ServiceError`` if nothing is left to analyse."""
    cleaned = clean_text(text)
    if not cleaned:
        raise ServiceError(ERR_EMPTY_TEXT)
    return cleaned
