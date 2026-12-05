"""Backup of the local database (Sprint 5).

Writes every table to one JSON file, with no extra programs needed (no ``mysqldump``), so it
works the same on every laptop and for both backends:

    python -m src.utils.db_backup            # writes into BACKUP_DIR (default data/backups/)

What is in a backup: only what the database holds (hashed user ids, emotion, confidence, risk
score and level, source, times); never nicknames, message text or audio. It is still personal
data, so:

* the folder must be git-ignored or outside the repository: anything else is refused, so a
  backup can never be committed by accident;
* the file is made readable by its owner only, where the system allows it;
* the privacy salt (``data/user_id_salt.txt`` or ``USER_ID_SALT``) is NOT inside the backup. Keep
  it safely, separately: without it nicknames can no longer be matched to their history.

No Streamlit code, no heavy imports.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

from config import settings
from src.database import connection
from src.schemas import ServiceError

TABLES = ("users", "sessions", "emotions", "risk_scores")
FORMAT_VERSION = 1
ERR_BACKUP_FOLDER = "Backups can only be saved outside the project or inside its data folder."


def _safe_folder(directory: Path) -> Path:
    base = Path(settings.BASE_DIR).resolve()
    target = Path(directory).resolve()
    inside_repo = base == target or base in target.parents
    inside_data = (base / "data") in target.parents or target == base / "data"
    if inside_repo and not inside_data:
        raise ServiceError(ERR_BACKUP_FOLDER)
    return target


def _plain(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S.%f")
    return value


def backup_database(directory: Path | str | None = None, now: datetime | None = None) -> Path:
    """Save all tables to ``backup_YYYYMMDD_HHMMSS.json`` and return the file's path."""
    folder = _safe_folder(Path(directory) if directory is not None else Path(settings.BACKUP_DIR))
    moment = now or datetime.now()
    tables: dict[str, dict] = {}
    with connection.connect() as db:
        for table in TABLES:  # fixed names, never user input
            cursor = db._raw.cursor()
            try:
                cursor.execute(f"SELECT * FROM {table}")
                columns = [column[0] for column in cursor.description]
                rows = [[_plain(value) for value in row] for row in cursor.fetchall()]
            finally:
                cursor.close()
            tables[table] = {"columns": columns, "rows": rows}
    payload = {
        "format": FORMAT_VERSION,
        "created_at": _plain(moment),
        "backend": settings.DB_BACKEND,
        "tables": tables,
    }
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"backup_{moment:%Y%m%d_%H%M%S}.json"
        counter = 1
        while path.exists():  # never overwrite an earlier backup
            path = folder / f"backup_{moment:%Y%m%d_%H%M%S}_{counter}.json"
            counter += 1
        path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
        try:
            os.chmod(path, 0o600)
        except OSError:  # Windows and some disks ignore this
            pass
    except OSError as exc:
        raise ServiceError("The backup file could not be written.") from exc
    return path


def main() -> int:
    try:
        path = backup_database()
    except ServiceError as exc:
        print(f"Backup failed: {exc}")
        return 1
    print(f"Backup saved to {path}")
    print("It holds personal data. Keep it private, and keep the privacy salt file safe, separately.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
