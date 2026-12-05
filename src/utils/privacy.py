"""Anonymous user ids (BE-028, decision 3).

The user types a nickname. It is never stored: only ``anonymize_user_id(nickname)`` is, a
salted SHA-256 hash. The same nickname always gives the same hash on the same installation, so
the history comes back after the app restarts, and two spellings that differ only in case or
spacing ("Anna", " anna ") are the same person.

The salt is a secret that makes it hard to guess nicknames from the stored hashes. It comes
from ``USER_ID_SALT`` in .env or, when that is empty, from ``data/user_id_salt.txt``, which is
created on first use (``data/`` is git-ignored). If the salt is lost or changed, old history can
no longer be found; keep the salt file with the backup. No Streamlit code, no heavy imports.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
import unicodedata
from pathlib import Path

from config import settings
from src.schemas import ERR_EMPTY_USER_ID, ServiceError

_lock = threading.Lock()
_cached_salt: tuple[str, str] | None = None  # (source key, salt)


def normalize_nickname(nickname: str) -> str:
    """Trim, fold case and unify Unicode so equal-looking nicknames match."""
    if not isinstance(nickname, str) or not nickname.strip():
        raise ServiceError(ERR_EMPTY_USER_ID)
    return unicodedata.normalize("NFKC", nickname).strip().casefold()


def _read_or_create_salt_file(path: Path) -> str:
    try:
        if path.is_file():
            salt = path.read_text(encoding="utf-8").strip()
            if salt:
                return salt
        path.parent.mkdir(parents=True, exist_ok=True)
        salt = secrets.token_hex(32)
        path.write_text(salt + "\n", encoding="utf-8")
        return salt
    except OSError as exc:  # a read-only disk must not crash the app
        raise ServiceError("The privacy settings could not be prepared on this computer.") from exc


def get_salt() -> str:
    """The salt in use (from .env, or from the salt file). Cached per source."""
    global _cached_salt
    configured = (settings.USER_ID_SALT or "").strip()
    key = f"env:{configured}" if configured else f"file:{settings.USER_ID_SALT_FILE}"
    with _lock:
        if _cached_salt is not None and _cached_salt[0] == key:
            return _cached_salt[1]
        salt = configured or _read_or_create_salt_file(Path(settings.USER_ID_SALT_FILE))
        _cached_salt = (key, salt)
        return salt


def anonymize_user_id(nickname: str) -> str:
    """64-character hex hash that stands for the user in the database."""
    digest = hashlib.sha256()
    digest.update(get_salt().encode("utf-8"))
    digest.update(b"\x00")
    digest.update(normalize_nickname(nickname).encode("utf-8"))
    return digest.hexdigest()
