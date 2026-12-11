# %% [markdown]
# # Sprint 5 · Integration day · Storage check (backend)
#
# Runs the Sprint 5 "Done when" through `src.services`, the way the app uses it, against the
# database that your local `.env` points to (MySQL by default), and prints PASS or FAIL:
# a new user, several messages, a "restart" of the program, the same identity coming back with
# its history, the date filter, the mood summary, a backup, and delete (everything gone).
#
# Run it from the project root:
#
#     python notebooks/08_db_integration_check.py
#
# Before the first run: create an empty MySQL database and a user with limited rights
# (SELECT, INSERT, UPDATE, DELETE, CREATE and REFERENCES: MySQL needs REFERENCES for the foreign
# keys), put
# `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` in your local `.env` (see
# `.env.example`), and install the driver once with `pip install pymysql`. The tables are created
# automatically. To try without MySQL, set `DB_BACKEND=sqlite` in `.env`.
#
# Safety: the script uses throw-away nicknames ("check-xxxxxxxx") and deletes them at the end,
# even when a check fails. It does not touch other users. It forces `MOCK_DB=false` for the run
# (that is what it tests) and the text, speech and chatbot parts to mock (no model files needed);
# every switch is put back afterwards. The backup is written to a temporary folder and removed.

# %%
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# Make "import src" work when the script is started as `python notebooks/<name>.py`.
ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))

SECRET_TEXT = "Dummy secret sentence 987654 for the storage check."
SAD = "I feel sad and lonely tonight."
HAPPY = "I got great news today and I feel really happy!"


def run_checks(services, settings, connection, crud, privacy, backup) -> list:
    """Return a list of (name, status, detail) with status PASS or FAIL."""
    results = []

    def add(name, ok, detail):
        results.append((name, "PASS" if ok else "FAIL", detail))

    nickname = "Check-" + uuid.uuid4().hex[:8]
    other = "check-" + uuid.uuid4().hex[:8]
    backup_dir = Path(tempfile.mkdtemp(prefix="mhc_backup_check_"))
    try:
        # 1. A brand-new user has nothing yet (and an empty summary, never None).
        add("new user: empty history", services.get_history(nickname, 7) == [], "no records yet")
        summary = services.get_mood_summary(nickname, 7)
        add("new user: empty summary", (summary.dates, summary.avg_risk, summary.emotion_counts) == ([], [], {}), "empty lists")

        # 2. Several messages are saved.
        texts = [SAD, SAD, HAPPY, SECRET_TEXT]
        for text in texts:
            services.process_message(nickname, text=text)
        services.process_message(other, text=HAPPY)
        history = services.get_history(nickname, 7)
        add("messages are saved", len(history) == len(texts), f"{len(history)} records")
        add("history is oldest first", [r.timestamp for r in history] == sorted(r.timestamp for r in history), "order by time")

        # 3. A restart: forget everything the program cached; the same nickname finds its history.
        connection.reset_ready_cache()
        privacy._cached_salt = None
        again = services.get_history("  " + nickname.upper() + " ", 7)
        add("after a restart the same identity gets its history", [r.emotion for r in again] == [r.emotion for r in history],
            "case and spaces do not matter")
        add("another user's data stays separate", len(services.get_history(other, 7)) == 1, "1 record for the other user")

        # 4. Date filter and summary.
        add("date filter keeps today", len(services.get_history(nickname, 1)) == len(texts), "days=1")
        add("date filter cuts the past", len(crud.get_history(nickname, 1, now=datetime.now() + timedelta(days=3))) == 0,
            "looking from 3 days later with days=1")
        summary = services.get_mood_summary(nickname, 7)
        add("summary counts every record", sum(summary.emotion_counts.values()) == len(texts) and len(summary.dates) == len(summary.avg_risk) >= 1,
            f"{summary.emotion_counts}")

        # 5. Privacy: the database holds neither the nickname nor the text.
        user_hash = privacy.anonymize_user_id(nickname)
        stored = []
        with connection.connect() as db:
            for table in ("users", "sessions", "emotions", "risk_scores"):
                stored.extend(str(v) for row in db.fetchall(f"SELECT * FROM {table} WHERE user_hash = %s", (user_hash,)) for v in row)
        blob = " ".join(stored).lower()
        add("no nickname and no message text stored", nickname.lower() not in blob and "987654" not in blob and "secret sentence" not in blob,
            f"{len(stored)} stored values checked")

        # 6. Backup contains the user's rows and writes outside the repository.
        path = backup.backup_database(backup_dir)
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data["tables"]["emotions"]["rows"]
        columns = data["tables"]["emotions"]["columns"]
        mine = [r for r in rows if r[columns.index("user_hash")] == user_hash]
        add("backup holds the user's rows", len(mine) == len(texts), f"{len(mine)} rows in {path.name}")

        # 7. Delete removes everything of this user, and nothing of the other.
        add("delete returns True", services.delete_user_data(nickname) is True, "delete_user_data")
        add("after delete: no history", services.get_history(nickname, 7) == [], "empty list")
        summary = services.get_mood_summary(nickname, 7)
        add("after delete: empty summary", (summary.dates, summary.avg_risk, summary.emotion_counts) == ([], [], {}), "empty lists")
        left = 0
        with connection.connect() as db:
            for table in ("users", "sessions", "emotions", "risk_scores"):
                left += len(db.fetchall(f"SELECT 1 FROM {table} WHERE user_hash = %s", (user_hash,)))
        add("after delete: no rows in any table", left == 0, f"{left} rows left")
        add("after delete: the other user is untouched", len(services.get_history(other, 7)) == 1, "1 record")
    finally:
        services.delete_user_data(other)  # clean up even when a check failed
        try:
            services.delete_user_data(nickname)
        finally:
            shutil.rmtree(backup_dir, ignore_errors=True)
    return results


def main() -> int:
    from config import settings
    from src import services
    from src.database import connection, crud
    from src.schemas import ServiceError
    from src.utils import db_backup, privacy

    forced = {"MOCK_DB": False, "MOCK_TEXT": True, "MOCK_SPEECH": True, "MOCK_CHATBOT": True}
    saved = {name: getattr(settings, name) for name in forced}
    try:
        for name, value in forced.items():
            setattr(settings, name, value)
        where = settings.SQLITE_PATH if settings.DB_BACKEND == "sqlite" else f"{settings.DB_USER}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
        print(f"DB_BACKEND={settings.DB_BACKEND}  database: {where}  MOCK_RISK={settings.MOCK_RISK}")
        try:
            results = run_checks(services, settings, connection, crud, privacy, db_backup)
        except ServiceError as exc:
            print(f"FAIL  could not use the database: {exc}")
            if exc.__cause__ is not None:  # the real reason (the driver's message holds no password)
                print(f"      reason: {type(exc.__cause__).__name__}: {exc.__cause__}")
            print("Check DB_BACKEND, DB_HOST, DB_PORT, DB_USER, DB_PASSWORD and DB_NAME in your .env, that MySQL is running,")
            print("and that the driver is installed (pip install pymysql).")
            return 1
    finally:
        for name, value in saved.items():
            setattr(settings, name, value)
    for name, status, detail in results:
        print(f"{status:5} {name}  ({detail})")
    failed = [r for r in results if r[1] == "FAIL"]
    print(f"\n{len(results) - len(failed)} of {len(results)} passed; {len(failed)} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
