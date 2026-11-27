"""Safe deletion of temporary audio (BE-016).

Privacy rule (decisions 8 and 12): the frontend saves an upload or recording to
``USER_AUDIO_DIR`` (``data/user_audio/``) and the backend deletes it right after analysis,
even when the analysis fails. ``delete_temp_audio`` is the only place that removes audio, and
it refuses to touch anything except a regular file that sits directly inside that folder, so a
wrong or malicious path can never delete other files. It never raises.

``validate_audio_file`` is the one input check for audio (same errors in mock and real mode).

Only the standard library, ``config.settings`` and ``src.schemas`` are used. No Streamlit code here.
"""

from __future__ import annotations

import wave
from pathlib import Path

from config import settings
from src.schemas import (
    ERR_AUDIO_NOT_FOUND,
    ERR_AUDIO_TOO_LONG,
    ERR_AUDIO_TYPE,
    ERR_AUDIO_UNREADABLE,
    ERR_EMPTY_AUDIO,
    ServiceError,
)


def format_list() -> str:
    """Allowed formats as text for error messages, e.g. ``WAV or MP3``."""
    formats = [f.upper() for f in settings.ALLOWED_AUDIO_FORMATS]
    return formats[0] if len(formats) == 1 else ", ".join(formats[:-1]) + " or " + formats[-1]


def validate_audio_file(audio_path) -> Path:
    """Check an audio file and return its path, or raise ``ServiceError`` with a friendly message.

    Must exist, be an allowed type, not be empty and (for WAV, whose length is known without
    decoding) be readable and not longer than ``MAX_AUDIO_SECONDS``. The length of other
    formats is checked by the real analysis after decoding.
    """
    if audio_path is None or not str(audio_path).strip():
        raise ServiceError(ERR_AUDIO_NOT_FOUND)
    path = Path(str(audio_path))
    if not path.is_file():
        raise ServiceError(ERR_AUDIO_NOT_FOUND)
    extension = path.suffix.lower().lstrip(".")
    if extension not in settings.ALLOWED_AUDIO_FORMATS:
        raise ServiceError(ERR_AUDIO_TYPE.format(formats=format_list()))
    if path.stat().st_size == 0:
        raise ServiceError(ERR_EMPTY_AUDIO)
    if extension == "wav":
        try:
            with wave.open(str(path), "rb") as clip:
                frames, rate = clip.getnframes(), clip.getframerate()
        except (wave.Error, EOFError, OSError, ValueError) as exc:
            raise ServiceError(ERR_AUDIO_UNREADABLE) from exc
        if frames == 0:
            raise ServiceError(ERR_EMPTY_AUDIO)
        if rate and frames / rate > settings.MAX_AUDIO_SECONDS:
            raise ServiceError(ERR_AUDIO_TOO_LONG.format(max_seconds=settings.MAX_AUDIO_SECONDS))
    return path


def temp_audio_dir() -> Path:
    """The folder that holds temporary user audio (resolved, may not exist yet)."""
    return Path(settings.USER_AUDIO_DIR).resolve()


def is_temp_audio(path, folder: str | Path | None = None) -> bool:
    """True if ``path`` is a regular, visible file directly inside the temp folder.

    Paths with ``..``, files in sub-folders, files outside the folder, the folder itself,
    hidden files (such as ``.gitkeep``) and symbolic links that point elsewhere all give False
    (the path is resolved first, so a link is judged by where it really leads).
    """
    if path is None or not str(path).strip():
        return False
    try:
        root = Path(folder).resolve() if folder is not None else temp_audio_dir()
        candidate = Path(str(path))
        resolved = candidate.resolve()
        return (
            resolved.is_file()
            and not resolved.name.startswith(".")
            and resolved.parent == root
        )
    except (OSError, ValueError, RuntimeError):
        return False


def delete_temp_audio(path, folder: str | Path | None = None) -> bool:
    """Delete one temporary audio file. Returns True only if a file was removed.

    Safe to call many times and with bad input: a missing file, a path outside the temp folder
    or an OS error just returns False.
    """
    if not is_temp_audio(path, folder):
        return False
    try:
        Path(str(path)).resolve().unlink()
        return True
    except OSError:
        return False
