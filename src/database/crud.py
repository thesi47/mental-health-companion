"""Storage functions (BE-026, BE-027, BE-028): save a turn, read history, summarise, delete.

These are the real versions behind ``services.get_history``, ``get_mood_summary``,
``delete_user_data`` and ``process_message``'s save step (``MOCK_DB=false``).

Privacy (decisions 3 and 12):
* the nickname is turned into a salted hash (``src.utils.privacy``) before it touches the
  database; the database never sees the nickname;
* only emotion, confidence, risk score and level, source and time are stored. The message text,
  the matched crisis phrases and the audio are never stored;
* ``delete_user_data`` removes every row of the user from every table, in one transaction.

Every query is parameterized (``%s`` placeholders, values passed separately). A user is created
the first time a turn is saved. No Streamlit code.
"""

from __future__ import annotations

import uuid
from datetime import datetime, time, timedelta

from config import settings
from src.database import connection
from src.schemas import ChatTurn, HistoryRecord, MoodSummary
from src.utils.privacy import anonymize_user_id

_TIME_FORMAT = "%Y-%m-%d %H:%M:%S.%f"


def _to_db(moment: datetime) -> str:
    """Local time as text with microseconds; sorts correctly as text and is accepted by DATETIME(6)."""
    return moment.strftime(_TIME_FORMAT)


def _from_db(value) -> datetime:
    if isinstance(value, datetime):
        return value
    text = str(value)
    for fmt in (_TIME_FORMAT, "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError("unreadable time in the database")


def _new_id() -> str:
    return uuid.uuid4().hex


def _since(days: int | None, now: datetime | None) -> datetime | None:
    """Start of the day ``days - 1`` days ago (today counts as day 1), like the mock history."""
    if days is None:
        return None
    today = (now or datetime.now()).date()
    return datetime.combine(today - timedelta(days=days - 1), time.min)


def _ensure_user(db, user_hash: str, moment: datetime) -> None:
    if not db.fetchall("SELECT 1 FROM users WHERE user_hash = %s", (user_hash,)):
        db.execute("INSERT INTO users (user_hash, created_at) VALUES (%s, %s)", (user_hash, _to_db(moment)))


def _session_for(db, user_hash: str, moment: datetime) -> str:
    """Reuse the user's latest session while messages keep coming; a long pause starts a new one."""
    rows = db.fetchall(
        "SELECT id, last_seen_at FROM sessions WHERE user_hash = %s ORDER BY last_seen_at DESC LIMIT 1",
        (user_hash,),
    )
    if rows:
        session_id, last_seen = rows[0][0], _from_db(rows[0][1])
        if abs(moment - last_seen) <= timedelta(minutes=settings.SESSION_GAP_MINUTES):
            db.execute(
                "UPDATE sessions SET last_seen_at = %s WHERE id = %s",
                (_to_db(max(moment, last_seen)), session_id),
            )
            return session_id
    session_id = _new_id()
    db.execute(
        "INSERT INTO sessions (id, user_hash, started_at, last_seen_at) VALUES (%s, %s, %s, %s)",
        (session_id, user_hash, _to_db(moment), _to_db(moment)),
    )
    return session_id


def save_turn(user_id: str, turn: ChatTurn) -> None:
    """Save one turn: the emotion and its risk, in one transaction. Nothing else is stored."""
    user_hash = anonymize_user_id(user_id)
    moment = turn.timestamp or datetime.now()
    with connection.connect() as db:
        _ensure_user(db, user_hash, moment)
        session_id = _session_for(db, user_hash, moment)
        emotion_id = _new_id()
        db.execute(
            "INSERT INTO emotions (id, session_id, user_hash, created_at, emotion, confidence, source) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                emotion_id,
                session_id,
                user_hash,
                _to_db(moment),
                str(turn.emotion.emotion),
                float(turn.emotion.confidence),
                str(turn.emotion.source),
            ),
        )
        db.execute(
            "INSERT INTO risk_scores (id, emotion_id, user_hash, score, level) VALUES (%s, %s, %s, %s, %s)",
            (_new_id(), emotion_id, user_hash, float(turn.risk.score), str(turn.risk.level)),
        )


def get_history(user_id: str, days: int | None = 30, now: datetime | None = None) -> list[HistoryRecord]:
    """The user's records of the last ``days`` days (today included), oldest first.

    ``days=None`` returns everything (used by the risk scorer and the reply logic).
    A user who has no data gets an empty list.
    """
    user_hash = anonymize_user_id(user_id)
    sql = (
        "SELECT e.created_at, e.emotion, e.confidence, r.score, r.level, e.source "
        "FROM emotions e JOIN risk_scores r ON r.emotion_id = e.id "
        "WHERE e.user_hash = %s"
    )
    params: list = [user_hash]
    since = _since(days, now)
    if since is not None:
        sql += " AND e.created_at >= %s"
        params.append(_to_db(since))
    sql += " ORDER BY e.created_at ASC, e.id ASC"
    with connection.connect() as db:
        rows = db.fetchall(sql, params)
    return [
        HistoryRecord(_from_db(created), emotion, float(confidence), float(score), level, source)
        for created, emotion, confidence, score, level, source in rows
    ]


def get_mood_summary(user_id: str, days: int = 30, now: datetime | None = None) -> MoodSummary:
    """Daily average risk and emotion counts for the dashboard.

    Same shape as the mock summary: only days with data appear, oldest first, and a user with no
    data gets empty lists and an empty dict (never ``None``). Computed from the history rows,
    which keeps the SQL plain so it behaves the same on MySQL and SQLite.
    """
    by_day: dict[str, list[float]] = {}
    counts: dict[str, int] = {}
    for record in get_history(user_id, days, now):
        by_day.setdefault(record.timestamp.date().isoformat(), []).append(record.risk_score)
        counts[record.emotion] = counts.get(record.emotion, 0) + 1
    dates = sorted(by_day)
    avg_risk = [round(sum(by_day[d]) / len(by_day[d]), 3) for d in dates]
    return MoodSummary(dates, avg_risk, counts)


def last_score(user_id: str) -> float | None:
    """Risk score of the user's most recent record, or None when there is none."""
    user_hash = anonymize_user_id(user_id)
    with connection.connect() as db:
        rows = db.fetchall(
            "SELECT r.score FROM emotions e JOIN risk_scores r ON r.emotion_id = e.id "
            "WHERE e.user_hash = %s ORDER BY e.created_at DESC, e.id DESC LIMIT 1",
            (user_hash,),
        )
    return float(rows[0][0]) if rows else None


def delete_user_data(user_id: str) -> bool:
    """Remove every row of this user from every table, in one transaction.

    Children are deleted before parents. A user without data is not an error: the result is the
    same (nothing of theirs is left), so it still returns True. Any failure rolls everything back
    and raises ``ServiceError``.
    """
    user_hash = anonymize_user_id(user_id)
    with connection.connect() as db:
        for table in ("risk_scores", "emotions", "sessions", "users"):
            db.execute(f"DELETE FROM {table} WHERE user_hash = %s", (user_hash,))  # table names are fixed above
    return True


def user_exists(user_id: str) -> bool:
    user_hash = anonymize_user_id(user_id)
    with connection.connect() as db:
        return bool(db.fetchall("SELECT 1 FROM users WHERE user_hash = %s", (user_hash,)))
