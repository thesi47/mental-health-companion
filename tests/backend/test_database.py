"""Tests for the storage layer (BE-025 to BE-028) and its wiring in services.py.

They run on a throwaway SQLite file in a temporary folder, never on real user data. The SQL is
written in a plain subset that MySQL and SQLite share; the same behaviour is checked against a
real MySQL by `notebooks/08_db_integration_check.py` (run it on a machine that has MySQL).
Dummy nicknames and sentences only.
"""

import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from config import settings
from src import schemas, services
from src.database import connection, crud
from src.schemas import ChatTurn, BotReply, CrisisResult, EmotionResult, RiskResult, ServiceError
from src.utils import privacy

REPO_ROOT = Path(__file__).resolve().parents[2]
TABLES = ("users", "sessions", "emotions", "risk_scores")
NOW = datetime(2026, 12, 6, 12, 0, 0)


@pytest.fixture(autouse=True)
def _salt_in_temp_folder(tmp_path, monkeypatch):
    """No test may create data/user_id_salt.txt in the real project folder."""
    monkeypatch.setattr(settings, "USER_ID_SALT", "")
    monkeypatch.setattr(settings, "USER_ID_SALT_FILE", tmp_path / "default_salt.txt")
    monkeypatch.setattr(privacy, "_cached_salt", None)


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """A fresh SQLite database file and a fixed salt; the real switches stay on mock except MOCK_DB."""
    path = tmp_path / "test_history.sqlite"
    monkeypatch.setattr(settings, "DB_BACKEND", "sqlite")
    monkeypatch.setattr(settings, "SQLITE_PATH", path)
    monkeypatch.setattr(settings, "USER_ID_SALT", "test-salt-not-a-secret")
    monkeypatch.setattr(settings, "USER_ID_SALT_FILE", tmp_path / "salt.txt")
    monkeypatch.setattr(settings, "MOCK_DB", False)
    monkeypatch.setattr(privacy, "_cached_salt", None)
    connection.reset_ready_cache()
    yield path
    connection.reset_ready_cache()


def turn(label="sad", conf=0.8, score=0.5, level="moderate", source="text", when=NOW):
    return ChatTurn(
        EmotionResult(label, conf, {label: conf}, source),
        RiskResult(score, level, "steady", []),
        CrisisResult(False, [], ""),
        BotReply("ok", [], ""),
        when,
    )


def count_rows(path, table, where=""):
    raw = sqlite3.connect(str(path))
    try:
        return raw.execute(f"SELECT COUNT(*) FROM {table} {where}").fetchone()[0]
    finally:
        raw.close()


def all_rows_text(path) -> str:
    """Everything stored in the database, as one string (to prove what is NOT in there)."""
    raw = sqlite3.connect(str(path))
    try:
        parts = []
        for table in TABLES:
            parts.append(repr(raw.execute(f"SELECT * FROM {table}").fetchall()))
        return "\n".join(parts)
    finally:
        raw.close()


# --- privacy: anonymous ids (BE-028) ---------------------------------------------------------
def test_the_same_nickname_always_gives_the_same_hash(db_path):
    assert privacy.anonymize_user_id("anna") == privacy.anonymize_user_id("anna")
    assert re.fullmatch(r"[0-9a-f]{64}", privacy.anonymize_user_id("anna"))


def test_spelling_variants_of_a_nickname_are_the_same_person(db_path):
    base = privacy.anonymize_user_id("anna")
    for variant in ("Anna", "  anna  ", "ANNA", "ａｎｎａ"):
        assert privacy.anonymize_user_id(variant) == base


def test_different_nicknames_and_different_salts_give_different_hashes(db_path, monkeypatch):
    assert privacy.anonymize_user_id("anna") != privacy.anonymize_user_id("annabel")
    first = privacy.anonymize_user_id("anna")
    monkeypatch.setattr(settings, "USER_ID_SALT", "another-salt")
    assert privacy.anonymize_user_id("anna") != first


def test_the_hash_does_not_contain_the_nickname(db_path):
    assert "anna" not in privacy.anonymize_user_id("anna")


def test_blank_nickname_raises_a_service_error(db_path):
    for bad in ("", "   ", None, 5):
        with pytest.raises(ServiceError):
            privacy.anonymize_user_id(bad)


def test_salt_file_is_created_once_and_reused_when_env_salt_is_empty(db_path, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "USER_ID_SALT", "")
    salt_file = tmp_path / "salt.txt"
    first = privacy.anonymize_user_id("anna")
    assert salt_file.is_file() and len(salt_file.read_text().strip()) >= 32
    monkeypatch.setattr(privacy, "_cached_salt", None)  # as after an app restart
    assert privacy.anonymize_user_id("anna") == first


# --- schema (BE-025) --------------------------------------------------------------------------
def test_tables_are_created_on_first_use_and_hold_no_text_columns(db_path):
    assert crud.get_history("anna") == []
    raw = sqlite3.connect(str(db_path))
    try:
        names = {r[0] for r in raw.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert set(TABLES) <= names
        columns = {t: [r[1] for r in raw.execute(f"PRAGMA table_info({t})")] for t in TABLES}
    finally:
        raw.close()
    forbidden = ("nickname", "name", "text", "message", "audio", "phrase", "matched")
    for table, cols in columns.items():
        for col in cols:
            assert not any(word in col for word in forbidden), (table, col)
    assert "emotion" in columns["emotions"] and "score" in columns["risk_scores"]


def test_schema_file_uses_the_portable_subset():
    statements = connection.schema_statements()
    assert len(statements) == 4 and all(s.startswith("CREATE TABLE IF NOT EXISTS") for s in statements)
    text = " ".join(statements).upper()
    for word in ("AUTO_INCREMENT", "AUTOINCREMENT", "ENGINE", "PRAGMA"):
        assert word not in text
    assert "ON DELETE CASCADE" in text


# --- save and fetch (BE-026) ------------------------------------------------------------------
def test_saved_turns_come_back_in_order_with_the_same_values(db_path):
    crud.save_turn("anna", turn("sad", 0.8, 0.5, "moderate", "text", NOW - timedelta(minutes=10)))
    crud.save_turn("anna", turn("happy", 0.6, 0.1, "low", "speech", NOW))
    records = crud.get_history("anna", 30, now=NOW)
    assert [(r.emotion, r.confidence, r.risk_score, r.risk_level, r.source) for r in records] == [
        ("sad", 0.8, 0.5, "moderate", "text"),
        ("happy", 0.6, 0.1, "low", "speech"),
    ]
    assert records[0].timestamp == NOW - timedelta(minutes=10) and records[1].timestamp == NOW
    assert all(isinstance(r, schemas.HistoryRecord) for r in records)


def test_turns_in_the_same_second_keep_their_order(db_path):
    for i, label in enumerate(("sad", "stressed", "angry", "happy")):
        crud.save_turn("anna", turn(label, when=NOW + timedelta(microseconds=i)))
    assert [r.emotion for r in crud.get_history("anna", 1, now=NOW)] == ["sad", "stressed", "angry", "happy"]


def test_history_survives_a_restart_and_the_same_identity_finds_it(db_path, monkeypatch):
    crud.save_turn("Anna", turn("sad", when=NOW))
    # a restart: the program forgets everything it cached, the file stays
    connection.reset_ready_cache()
    monkeypatch.setattr(privacy, "_cached_salt", None)
    assert [r.emotion for r in crud.get_history("  anna ", 30, now=NOW)] == ["sad"]


def test_days_filter_counts_today_as_day_one(db_path):
    crud.save_turn("anna", turn("sad", when=NOW - timedelta(days=3)))
    crud.save_turn("anna", turn("happy", when=NOW - timedelta(days=1)))
    crud.save_turn("anna", turn("neutral", when=NOW))
    assert len(crud.get_history("anna", 1, now=NOW)) == 1
    assert len(crud.get_history("anna", 2, now=NOW)) == 2
    assert len(crud.get_history("anna", 4, now=NOW)) == 3
    assert len(crud.get_history("anna", None, now=NOW)) == 3


def test_users_do_not_see_each_other(db_path):
    crud.save_turn("anna", turn("sad", when=NOW))
    crud.save_turn("ben", turn("happy", when=NOW))
    assert [r.emotion for r in crud.get_history("anna", 30, now=NOW)] == ["sad"]
    assert [r.emotion for r in crud.get_history("ben", 30, now=NOW)] == ["happy"]
    assert crud.get_history("someone-new", 30, now=NOW) == []


def test_sessions_group_messages_and_a_long_pause_starts_a_new_one(db_path):
    crud.save_turn("anna", turn(when=NOW))
    crud.save_turn("anna", turn(when=NOW + timedelta(minutes=settings.SESSION_GAP_MINUTES - 1)))
    assert count_rows(db_path, "sessions") == 1
    crud.save_turn("anna", turn(when=NOW + timedelta(hours=5)))
    assert count_rows(db_path, "sessions") == 2
    assert count_rows(db_path, "users") == 1 and count_rows(db_path, "emotions") == 3
    assert count_rows(db_path, "risk_scores") == 3


def test_last_score(db_path):
    assert crud.last_score("anna") is None
    crud.save_turn("anna", turn(score=0.2, when=NOW - timedelta(hours=1)))
    crud.save_turn("anna", turn(score=0.7, level="high", when=NOW))
    assert crud.last_score("anna") == 0.7


# --- mood summary (BE-027) --------------------------------------------------------------------
def test_mood_summary_has_daily_averages_and_emotion_counts(db_path):
    crud.save_turn("anna", turn("sad", score=0.6, when=NOW - timedelta(days=1)))
    crud.save_turn("anna", turn("sad", score=0.4, when=NOW - timedelta(days=1, minutes=-5)))
    crud.save_turn("anna", turn("happy", score=0.1, when=NOW))
    summary = crud.get_mood_summary("anna", 7, now=NOW)
    assert isinstance(summary, schemas.MoodSummary)
    assert summary.dates == ["2026-12-05", "2026-12-06"]
    assert summary.avg_risk == [0.5, 0.1]
    assert summary.emotion_counts == {"sad": 2, "happy": 1}


def test_mood_summary_for_a_new_user_is_empty_never_none(db_path):
    summary = crud.get_mood_summary("nobody", 30, now=NOW)
    assert summary.dates == [] and summary.avg_risk == [] and summary.emotion_counts == {}


def test_mood_summary_has_the_same_shape_as_the_mock_summary(db_path):
    from src import mock_data

    crud.save_turn("anna", turn("sad", score=0.6, when=NOW))
    real = crud.get_mood_summary("anna", 7, now=NOW)
    mock = mock_data.mood_summary_from(crud.get_history("anna", 7, now=NOW))
    assert real == mock


# --- delete (BE-028) --------------------------------------------------------------------------
def test_delete_removes_every_row_of_the_user_from_every_table(db_path):
    for i in range(4):
        crud.save_turn("anna", turn(when=NOW + timedelta(hours=i * 2)))
    crud.save_turn("ben", turn("happy", when=NOW))
    assert crud.delete_user_data("Anna") is True
    anna = privacy.anonymize_user_id("anna")
    for table in TABLES:
        assert count_rows(db_path, table, f"WHERE user_hash = '{anna}'") == 0, table
    assert crud.get_history("anna", 30, now=NOW) == []
    summary = crud.get_mood_summary("anna", 30, now=NOW)
    assert (summary.dates, summary.avg_risk, summary.emotion_counts) == ([], [], {})
    assert [r.emotion for r in crud.get_history("ben", 30, now=NOW)] == ["happy"]  # other users untouched
    assert (count_rows(db_path, "users"), count_rows(db_path, "emotions"), count_rows(db_path, "risk_scores")) == (1, 1, 1)


def test_delete_leaves_nothing_behind_when_it_was_the_only_user(db_path):
    crud.save_turn("anna", turn(when=NOW))
    crud.delete_user_data("anna")
    assert all(count_rows(db_path, table) == 0 for table in TABLES)


def test_delete_of_an_unknown_user_is_fine_and_the_user_can_start_again(db_path):
    assert crud.delete_user_data("never-seen") is True
    crud.save_turn("anna", turn(when=NOW))
    crud.delete_user_data("anna")
    crud.save_turn("anna", turn("happy", when=NOW))
    assert [r.emotion for r in crud.get_history("anna", 30, now=NOW)] == ["happy"]


def test_a_failure_in_the_middle_of_a_delete_rolls_everything_back(db_path, monkeypatch):
    for i in range(3):
        crud.save_turn("anna", turn(when=NOW + timedelta(hours=i * 2)))
    real_execute = connection.Database.execute

    def failing(self, sql, params=()):
        if sql.startswith("DELETE FROM sessions"):
            raise sqlite3.OperationalError("simulated failure")
        return real_execute(self, sql, params)

    monkeypatch.setattr(connection.Database, "execute", failing)
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_DB_UNAVAILABLE)):
        crud.delete_user_data("anna")
    monkeypatch.setattr(connection.Database, "execute", real_execute)
    # nothing was removed: the rows that were deleted before the failure came back
    assert count_rows(db_path, "risk_scores") == 3 and count_rows(db_path, "emotions") == 3
    assert count_rows(db_path, "sessions") == 3 and count_rows(db_path, "users") == 1
    assert len(crud.get_history("anna", 30, now=NOW + timedelta(hours=10))) == 3


# --- nothing sensitive is stored (decisions 3 and 12) -------------------------------------------
def test_no_nickname_text_phrase_or_audio_is_ever_stored(db_path):
    secret_text = "My secret sentence 12345, and I want to die"
    services.process_message("Zorblax-Nickname", text=secret_text)
    stored = all_rows_text(db_path)
    assert "Zorblax" not in stored and "zorblax" not in stored.lower()
    assert "secret sentence" not in stored and "12345" not in stored and "want to die" not in stored
    assert privacy.anonymize_user_id("Zorblax-Nickname") in stored


def test_the_database_file_has_no_nickname_even_in_raw_bytes(db_path):
    services.process_message("Zorblax-Nickname", text="a harmless sentence")
    assert b"orblax" not in db_path.read_bytes()


# --- connection errors (BE-025) -----------------------------------------------------------------
def test_missing_mysql_user_gives_the_friendly_database_message(monkeypatch):
    monkeypatch.setattr(settings, "DB_BACKEND", "mysql")
    monkeypatch.setattr(settings, "DB_USER", "")
    with pytest.raises(ServiceError) as caught:
        crud.get_history("anna")
    assert str(caught.value) in (schemas.ERR_DB_UNAVAILABLE, schemas.ERR_FEATURE_UNAVAILABLE)


def test_an_unreachable_mysql_never_leaks_the_host_or_the_password(monkeypatch):
    monkeypatch.setattr(settings, "DB_BACKEND", "mysql")
    monkeypatch.setattr(settings, "DB_HOST", "127.0.0.1")
    monkeypatch.setattr(settings, "DB_PORT", 1)  # nothing listens here
    monkeypatch.setattr(settings, "DB_USER", "test_user")
    monkeypatch.setattr(settings, "DB_PASSWORD", "s3cret-pass-for-test")
    monkeypatch.setattr(settings, "DB_CONNECT_TIMEOUT", 1)
    with pytest.raises(ServiceError) as caught:
        crud.get_history("anna")
    message = str(caught.value)
    assert message in (schemas.ERR_DB_UNAVAILABLE, schemas.ERR_FEATURE_UNAVAILABLE)
    for secret in ("s3cret", "127.0.0.1", "test_user", "SELECT", "emotions"):
        assert secret not in message


def test_an_unknown_backend_gives_the_not_ready_message(monkeypatch):
    monkeypatch.setattr(settings, "DB_BACKEND", "oracle")
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_FEATURE_UNAVAILABLE)):
        crud.get_history("anna")


def test_a_broken_database_file_gives_the_friendly_message(db_path):
    db_path.write_bytes(b"this is not a database file at all" * 10)
    with pytest.raises(ServiceError, match=re.escape(schemas.ERR_DB_UNAVAILABLE)):
        crud.get_history("anna")


# --- through services.py with MOCK_DB=false -----------------------------------------------------
def test_services_save_read_summarise_and_delete(db_path):
    for text in ("I feel sad and lonely tonight.", "I got great news today and I feel really happy!"):
        services.process_message("anna", text=text)
    history = services.get_history("anna", 7)
    assert [r.emotion for r in history] == ["sad", "happy"]
    summary = services.get_mood_summary("anna", 7)
    assert summary.emotion_counts == {"sad": 1, "happy": 1} and len(summary.dates) == 1
    assert services.delete_user_data("anna") is True
    assert services.get_history("anna", 7) == []
    assert services.get_mood_summary("anna", 7).dates == []


def test_services_validate_input_the_same_way_as_in_mock_mode(db_path):
    with pytest.raises(ServiceError):
        services.get_history("  ", 7)
    with pytest.raises(ServiceError):
        services.get_history("anna", 0)
    with pytest.raises(ServiceError):
        services.delete_user_data("")


def test_the_real_scorer_and_reply_logic_read_the_database_history(db_path, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    monkeypatch.setattr(settings, "MOCK_CHATBOT", False)
    turns = [services.process_message("anna", text="I feel sad and lonely tonight.") for _ in range(5)]
    scores = [t.risk.score for t in turns]
    assert scores[-1] > scores[0] and turns[-1].risk.level == "high"
    assert len(services.get_history("anna", 7)) == 5
    # the reply logic saw the heavy streak that exists only in the database
    from src.chatbot import response_generator as rg

    for _ in range(2):
        services.process_message("ben", text="I feel sad and lonely tonight.")
    third = services.process_message("ben", text="I feel sad and lonely tonight.")
    expected = rg.FOLLOW_UP_TRUSTED if third.risk.level == "high" else rg.FOLLOW_UP_CHECK_IN
    assert third.reply.follow_up == expected
    fresh = services.process_message("carla", text="I feel sad and lonely tonight.")
    assert fresh.reply.follow_up in rg.FOLLOW_UPS["sad"]


def test_a_crisis_turn_is_saved_as_high_risk_without_the_words(db_path, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    result = services.process_message("anna", text="I had a great day but I want to die")
    assert result.crisis.is_crisis and result.risk.level == "high"
    history = services.get_history("anna", 7)
    assert len(history) == 1 and history[0].risk_level == "high"
    assert "want to die" not in all_rows_text(db_path)


def test_when_the_database_is_down_process_message_raises_a_service_error(monkeypatch):
    monkeypatch.setattr(settings, "MOCK_DB", False)
    monkeypatch.setattr(settings, "DB_BACKEND", "mysql")
    monkeypatch.setattr(settings, "DB_USER", "")
    with pytest.raises(ServiceError):
        services.process_message("anna", text="I feel fine")


def test_mock_mode_still_needs_no_database(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_BACKEND", "mysql")
    monkeypatch.setattr(settings, "DB_USER", "")  # would fail if the database were touched
    assert services.process_message("anna", text="I feel fine").reply.message
    assert services.get_history("anna", 7)


# --- architecture ---------------------------------------------------------------------------------
def test_importing_the_storage_code_loads_no_driver_and_no_streamlit():
    code = (
        "import sys; import src.services, src.database.connection, src.database.crud, "
        "src.database.history_store, src.utils.privacy; "
        "print([m for m in ('pymysql', 'mysql', 'streamlit', 'tensorflow', 'torch') if m in sys.modules])"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"


def test_all_sql_uses_placeholders_not_string_formatting():
    source = (REPO_ROOT / "src" / "database" / "crud.py").read_text(encoding="utf-8")
    assert "%s" in source
    for line in source.splitlines():
        if "execute(" in line or "fetchall(" in line:
            assert ".format(" not in line and "% (" not in line and "+ user" not in line
    # the only f-string in a statement is the delete over four fixed table names
    assert source.count('f"DELETE FROM {table}') == 1


def test_the_tests_leave_the_real_database_file_alone():
    assert not Path(settings.BASE_DIR, "data", "local_history.sqlite").exists()
