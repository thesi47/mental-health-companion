"""Project settings, read from the environment and an optional local ``.env``.

Backend-owned. No Streamlit code here. Every value has a safe default so the
app starts even without a ``.env`` file; the mock switches default to ``True``.
At each sprint review the defaults below are updated to show which features
are really released.
"""

from __future__ import annotations

import os
import warnings
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Real environment variables win over values in .env.
load_dotenv(BASE_DIR / ".env", override=False)

_TRUE = {"true", "1", "yes", "on"}
_FALSE = {"false", "0", "no", "off"}


def _get_bool(name: str, default: bool) -> bool:
    """Parse a boolean env var explicitly ("true" -> True, "false" -> False)."""
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip().lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    warnings.warn(f"{name}={raw!r} is not a valid boolean; using default {default}.")
    return default


def _get_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw.strip())
    except ValueError:
        warnings.warn(f"{name}={raw!r} is not an integer; using default {default}.")
        return default


def _get_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw.strip())
    except ValueError:
        warnings.warn(f"{name}={raw!r} is not a number; using default {default}.")
        return default


def _get_list(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    items = tuple(part.strip().lower().lstrip(".") for part in raw.split(",") if part.strip())
    return items or default


def _get_path(name: str, default: str) -> Path:
    """Resolve a path setting relative to the project root."""
    raw = os.environ.get(name)
    path = Path(raw.strip() if raw and raw.strip() else default)
    return path if path.is_absolute() else BASE_DIR / path


# --- Mock switches (decision 10): True = fake data from src/mock_data.py ----------
MOCK_TEXT: bool = _get_bool("MOCK_TEXT", True)        # analyze_text            (Sprint 1)
MOCK_SPEECH: bool = _get_bool("MOCK_SPEECH", True)    # analyze_audio, preview  (Sprint 2)
MOCK_RISK: bool = _get_bool("MOCK_RISK", True)        # calculate_risk, crisis  (Sprint 3)
MOCK_CHATBOT: bool = _get_bool("MOCK_CHATBOT", True)  # get_reply               (Sprint 4)
MOCK_DB: bool = _get_bool("MOCK_DB", True)            # history, summary, delete (Sprint 5)
MOCK_TRANSCRIBE: bool = _get_bool("MOCK_TRANSCRIBE", True)  # speech-to-text for voice messages (Sprint 7)

# --- Audio limits (decision 4) ----------------------------------------------------
ALLOWED_AUDIO_FORMATS: tuple[str, ...] = _get_list("ALLOWED_AUDIO_FORMATS", ("wav", "mp3"))
MAX_AUDIO_SECONDS: int = _get_int("MAX_AUDIO_SECONDS", 30)
USER_AUDIO_DIR: Path = _get_path("USER_AUDIO_DIR", "data/user_audio")

# --- Transcription (faster-whisper): a model size name or the folder name under models/whisper ---
WHISPER_MODEL: str = os.environ.get("WHISPER_MODEL", "").strip() or "base"

# --- Paths -------------------------------------------------------------------------
MODELS_DIR: Path = _get_path("MODELS_DIR", "models")
HELPLINES_PATH: Path = _get_path("HELPLINES_PATH", "config/helplines.json")

# --- Risk thresholds (score 0-1); tuned in Sprint 3 ---------------------------------
RISK_MODERATE_THRESHOLD: float = _get_float("RISK_MODERATE_THRESHOLD", 0.40)
RISK_HIGH_THRESHOLD: float = _get_float("RISK_HIGH_THRESHOLD", 0.70)
if not 0.0 <= RISK_MODERATE_THRESHOLD < RISK_HIGH_THRESHOLD <= 1.0:
    warnings.warn(
        "Risk thresholds must satisfy 0 <= moderate < high <= 1; using defaults 0.40 / 0.70."
    )
    RISK_MODERATE_THRESHOLD, RISK_HIGH_THRESHOLD = 0.40, 0.70

# --- Risk scoring v1 (Sprint 3, BE-018) ---------------------------------------------
# Design choice, documented in docs/shared/decisions.md. Each check-in gets a "heaviness"
# between 0 and 1 from its emotion and confidence; recent check-ins count more.
RISK_WINDOW_HOURS: int = _get_int("RISK_WINDOW_HOURS", 72)  # older records are ignored
RISK_HALF_LIFE_HOURS: float = _get_float("RISK_HALF_LIFE_HOURS", 24.0)  # a record loses half its weight
RISK_MAX_EVENTS: int = _get_int("RISK_MAX_EVENTS", 20)  # most recent records that are used
RISK_SPEECH_WEIGHT: float = _get_float("RISK_SPEECH_WEIGHT", 0.5)  # speech is a weaker signal than text
RISK_EMOTION_WEIGHTS: dict = {"sad": 0.60, "stressed": 0.55, "angry": 0.45, "neutral": 0.15, "happy": 0.05}

# --- Database (Sprint 5). Values come from the local .env only. --------------------
DB_HOST: str = os.environ.get("DB_HOST", "localhost")
DB_PORT: int = _get_int("DB_PORT", 3306)
DB_NAME: str = os.environ.get("DB_NAME", "mental_health_companion")
DB_USER: str = os.environ.get("DB_USER", "")
DB_PASSWORD: str = os.environ.get("DB_PASSWORD", "")
DB_CONNECT_TIMEOUT: int = _get_int("DB_CONNECT_TIMEOUT", 5)  # seconds to wait for MySQL before giving up
# The project database is MySQL. "sqlite" (a single local file) exists for the automatic tests
# and for trying the storage without MySQL; it needs no server and no password.
DB_BACKEND: str = os.environ.get("DB_BACKEND", "mysql").strip().lower()
SQLITE_PATH: Path = _get_path("SQLITE_PATH", "data/local_history.sqlite")

# --- Privacy (Sprint 5, BE-028) -------------------------------------------------------------
# The nickname is never stored: only a salted hash of it. The salt comes from .env, or, when
# it is empty, from a file that is created on first use (inside data/, which is git-ignored).
# Losing the salt means the old history can no longer be found, so back the file up with the data.
USER_ID_SALT: str = os.environ.get("USER_ID_SALT", "")
USER_ID_SALT_FILE: Path = _get_path("USER_ID_SALT_FILE", "data/user_id_salt.txt")
SESSION_GAP_MINUTES: int = _get_int("SESSION_GAP_MINUTES", 30)  # a pause longer than this starts a new session
BACKUP_DIR: Path = _get_path("BACKUP_DIR", "data/backups")  # git-ignored; backups hold (hashed) user data
