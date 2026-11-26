"""Safe deletion of temporary audio (BE-016).

Privacy rule (decisions 8 and 12): the frontend saves an upload or recording to
``USER_AUDIO_DIR`` (``data/user_audio/``) and the backend deletes it right after analysis,
even when the analysis fails. ``delete_temp_audio`` is the only place that removes audio, and
it refuses to touch anything except a regular file that sits directly inside that folder, so a
wrong or malicious path can never delete other files. It never raises.

Only the standard library and ``config.settings`` are used. No Streamlit code here.
"""

from __future__ import annotations

from pathlib import Path

from config import settings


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
