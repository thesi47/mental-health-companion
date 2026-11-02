"""Interim in-memory history, used until the MySQL storage arrives in Sprint 5.

Decision 11: a small per-user list behind a tiny interface. Decision 12: it holds
only emotion, confidence, risk score/level, source and timestamp, never the raw
message text or audio. Data lives in memory and is lost when the app stops.
"""

from __future__ import annotations

import threading
from datetime import datetime, time, timedelta
from typing import Callable

from src.schemas import HistoryRecord

_lock = threading.Lock()
_records: dict[str, list[HistoryRecord]] = {}
_seeded: set[str] = set()


def add(user_id: str, record: HistoryRecord) -> None:
    with _lock:
        _records.setdefault(user_id, []).append(record)


def records(user_id: str, days: int | None = None, now: datetime | None = None) -> list[HistoryRecord]:
    """Records of the last ``days`` days (today included), oldest first."""
    with _lock:
        items = list(_records.get(user_id, []))
    if days is not None:
        today = (now or datetime.now()).date()
        cutoff = datetime.combine(today - timedelta(days=days - 1), time.min)
        items = [r for r in items if r.timestamp >= cutoff]
    return sorted(items, key=lambda r: r.timestamp)


def last_score(user_id: str) -> float | None:
    """Risk score of the user's most recent record, or None when there is none."""
    items = records(user_id)
    return items[-1].risk_score if items else None


def ensure_seeded(user_id: str, factory: Callable[[], list[HistoryRecord]]) -> None:
    """Fill demo data once per user. Stays seeded after ``clear`` so deleted data stays gone."""
    with _lock:
        if user_id in _seeded:
            return
        _seeded.add(user_id)
        _records.setdefault(user_id, []).extend(factory())


def clear(user_id: str) -> None:
    with _lock:
        _records.pop(user_id, None)


def reset_all() -> None:
    """Forget everything (used by tests)."""
    with _lock:
        _records.clear()
        _seeded.clear()
