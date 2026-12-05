"""Where the risk scorer and the reply logic read a user's recent history from.

Decision 11 (Sprint 0): until the database existed, recent check-ins lived in an in-memory
list (``interim_history``). Sprint 5 puts the database behind the same two functions, so
``calculate_risk`` and ``get_reply`` did not have to change their logic, only their import:

* ``MOCK_DB=true``  -> the in-memory store (no MySQL needed, the frontend laptop's default);
* ``MOCK_DB=false`` -> the database (``src.database.crud``).

The switch is read on every call, so tests and the integration scripts can flip it.
Only emotion, confidence, risk, source and time are ever read, never message text.
"""

from __future__ import annotations

from datetime import datetime

from config import settings
from src.database import interim_history
from src.schemas import HistoryRecord


def records(user_id: str, days: int | None = None, now: datetime | None = None) -> list[HistoryRecord]:
    """Records of the last ``days`` days (all when ``None``), oldest first."""
    if settings.MOCK_DB:
        return interim_history.records(user_id, days, now)
    from src.database import crud  # lazy: the database code is only needed in real mode

    return crud.get_history(user_id, days, now)


def last_score(user_id: str) -> float | None:
    """Risk score of the user's most recent record, or None when there is none."""
    if settings.MOCK_DB:
        return interim_history.last_score(user_id)
    from src.database import crud

    return crud.last_score(user_id)
