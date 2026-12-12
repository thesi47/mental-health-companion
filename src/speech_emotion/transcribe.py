"""Speech-to-text for voice messages (Sprint 7), used by ``services.process_message``.

What it is for: the speech model alone is weak (about 54% accuracy on acted speech) and cannot
hear words, so a voice message could say "I want to die" and pass the crisis check. The
transcript is scanned by the crisis detector and scored by the text model, and the result is
combined with the speech model (see ``fusion.py``).

Engine: faster-whisper, running offline on the CPU. ``WHISPER_MODEL`` is a size name (``tiny``,
``base``, ``small``) or the name of a folder under ``models/whisper/``; a local folder is
preferred, otherwise the library downloads the model once on first use (needs the internet
that one time). The library is imported only when a model is first loaded, so importing this
module is cheap. English only for now (Bangla is a later feature).

Privacy (decisions 8 and 12): the transcript is plain text kept in memory only. It is never
stored, logged or returned to the frontend; ``services`` uses it and drops it. The temporary
recording is deleted by ``services`` after analysis, like before. No Streamlit code.
"""

from __future__ import annotations

import re
from pathlib import Path

from config import settings
from src.schemas import ERR_AUDIO_UNREADABLE, ERR_FEATURE_UNAVAILABLE, ServiceError
from src.utils.audio_utils import validate_audio_file

LANGUAGE = "en"
MAX_TRANSCRIPT_CHARS = 2000  # a 30 second clip is far shorter; this only stops runaway output

# Loaded models by source (folder or size name).
_CACHE: dict[str, object] = {}


def whisper_source() -> str:
    """The local model folder when it exists, else the configured size name."""
    name = settings.WHISPER_MODEL
    local = Path(settings.MODELS_DIR) / "whisper" / name
    return str(local) if local.is_dir() else name


def clear_cache() -> None:
    """Forget loaded models (used by tests)."""
    _CACHE.clear()


def _load_model(source: str):
    cached = _CACHE.get(source)
    if cached is not None:
        return cached
    try:
        from faster_whisper import WhisperModel  # lazy: heavy, and optional

        model = WhisperModel(source, device="cpu", compute_type="int8")
    except Exception as exc:  # library not installed, model missing or not downloadable
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc
    _CACHE[source] = model
    return model


def clean_transcript(text: str) -> str:
    """One line of plain text: spaces collapsed, length capped."""
    return re.sub(r"\s+", " ", text or "").strip()[:MAX_TRANSCRIPT_CHARS]


def transcribe_audio(audio_path: str) -> str:
    """What was said in one audio file, as plain text; ``""`` when no speech was found.

    Raises ``ServiceError`` for a missing, empty, unreadable, silent, wrong-type or too long
    file (same checks as the speech model) and when speech-to-text is not available here.
    """
    path = validate_audio_file(audio_path)
    model = _load_model(whisper_source())
    try:
        segments, _info = model.transcribe(
            str(path),
            language=LANGUAGE,
            beam_size=1,
            vad_filter=True,  # skip silence and noise, which otherwise makes Whisper invent words
            condition_on_previous_text=False,
        )
        return clean_transcript(" ".join(segment.text for segment in segments))
    except ServiceError:
        raise
    except Exception as exc:
        raise ServiceError(ERR_AUDIO_UNREADABLE) from exc
