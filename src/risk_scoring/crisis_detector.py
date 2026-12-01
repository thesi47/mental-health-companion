"""Crisis phrase detector (BE-019): a safety net that does not depend on any model.

It works on the text only, so it still triggers when ``MOCK_TEXT`` is on or when the emotion
model is wrong. It prefers recall over precision: a false alarm shows a supportive banner,
a miss could matter much more. Known, accepted false alarms: phrases used as a figure of
speech ("I'll kill myself if I miss the bus") or as a topic ("a suicide prevention class").

How it works:
1. The text is normalised: lower case, curly quotes straightened, apostrophes dropped
   ("don't" becomes "dont"), everything that is not a letter or digit becomes a space.
2. Each phrase in ``CRISIS_PHRASES`` (written in the same normalised form) is searched as
   whole words, so "suicidal" is not found inside another word and "end it all" is not found
   inside "send it all".
3. ``matched`` lists the phrases of this file that were found, never the user's own sentence.
   The text is not logged or stored here.
4. The message shown to the user is ``crisis_message`` from ``config/helplines.json`` (wording
   agreed by both developers). While that is empty, a calm built-in message without any phone
   number is used. Helpline numbers are shown by the frontend from the same verified file;
   nothing is invented here.

No Streamlit code. No heavy imports.
"""

from __future__ import annotations

import json
import re

from config import settings
from src.schemas import ERR_EMPTY_TEXT, CrisisResult, ServiceError

# Written in normalised form (lower case, no apostrophes, single spaces).
CRISIS_PHRASES: tuple[str, ...] = (
    "want to die",
    "wanna die",
    "want to be dead",
    "wish i was dead",
    "wish i were dead",
    "wish i would die",
    "kill myself",
    "killing myself",
    "kill my self",
    "end my life",
    "end my own life",
    "take my own life",
    "take my life",
    "end it all",
    "ending it all",
    "ending my life",
    "dont want to live",
    "do not want to live",
    "dont want to be alive",
    "do not want to be alive",
    "dont want to be here anymore",
    "do not want to be here anymore",
    "no reason to live",
    "no point in living",
    "not worth living",
    "better off dead",
    "better off without me",
    "suicide",
    "suicidal",
    "hurt myself",
    "harm myself",
    "hurting myself",
    "harming myself",
    "cut myself",
    "overdose on purpose",
)

# Calm, non-diagnostic, no phone numbers. Used only while crisis_message in helplines.json is empty.
DEFAULT_CRISIS_MESSAGE = (
    "I'm really concerned about what you shared, and I'm glad you told me. "
    "You deserve support right now. Please reach out to local emergency services or a "
    "verified helpline, or contact someone you trust who can be with you. "
    "You can find support options on the Resources page."
)

_NON_WORD = re.compile(r"[^a-z0-9]+")


def normalize(text: str) -> str:
    """Lower case, straighten quotes, drop apostrophes, keep only letters, digits and single spaces."""
    lowered = text.lower().replace("’", "'").replace("‘", "'").replace("`", "'")
    lowered = lowered.replace("'", "")
    return _NON_WORD.sub(" ", lowered).strip()


_PATTERNS = tuple((phrase, re.compile(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])")) for phrase in CRISIS_PHRASES)


def find_phrases(text: str) -> list[str]:
    """The crisis phrases found in ``text``, in list order, without duplicates."""
    normalized = normalize(text)
    return [phrase for phrase, pattern in _PATTERNS if pattern.search(normalized)]


def crisis_message() -> str:
    """Agreed wording from config/helplines.json, or the built-in calm message when it is empty or unreadable."""
    try:
        with open(settings.HELPLINES_PATH, encoding="utf-8") as handle:
            data = json.load(handle)
        message = data.get("crisis_message") if isinstance(data, dict) else None
    except (OSError, ValueError):
        message = None
    if isinstance(message, str) and message.strip():
        return message.strip()
    return DEFAULT_CRISIS_MESSAGE


def check_crisis(text: str) -> CrisisResult:
    """Flag crisis wording in ``text``. Independent of the emotion model and of the mock switches."""
    if not isinstance(text, str) or not text.strip():
        raise ServiceError(ERR_EMPTY_TEXT)
    matched = find_phrases(text)
    if matched:
        return CrisisResult(True, matched, crisis_message())
    return CrisisResult(False, [], "")
