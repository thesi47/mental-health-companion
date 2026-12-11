"""Backup script (Sprint 5) and the real-database integration script (notebooks/08).
Both run here on a throwaway SQLite file; the same script is meant to be run on MySQL by the user."""

import importlib.util
import json
from datetime import datetime
from pathlib import Path

import pytest

from config import settings
from src import services
from src.database import connection, crud
from src.schemas import BotReply, ChatTurn, CrisisResult, EmotionResult, RiskResult, ServiceError
from src.utils import db_backup, privacy

SCRIPT = Path(__file__).resolve().parents[2] / "notebooks" / "08_db_integration_check.py"
NOW = datetime(2026, 12, 6, 12, 0, 0)


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_BACKEND", "sqlite")
    monkeypatch.setattr(settings, "SQLITE_PATH", tmp_path / "h.sqlite")
    monkeypatch.setattr(settings, "USER_ID_SALT", "test-salt-not-a-secret")
    monkeypatch.setattr(settings, "USER_ID_SALT_FILE", tmp_path / "salt.txt")
    monkeypatch.setattr(settings, "MOCK_DB", False)
    monkeypatch.setattr(privacy, "_cached_salt", None)
    connection.reset_ready_cache()
    yield tmp_path
    connection.reset_ready_cache()


def _turn(label="sad"):
    return ChatTurn(EmotionResult(label, 0.8, {label: 0.8}, "text"), RiskResult(0.5, "moderate", "steady", []),
                    CrisisResult(False, [], ""), BotReply("ok", [], ""), NOW)


def test_backup_writes_every_table_and_no_nickname(db):
    crud.save_turn("dummy-person-one", _turn())
    path = db_backup.backup_database(db / "out", now=NOW)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert set(data["tables"]) == set(db_backup.TABLES)
    assert len(data["tables"]["emotions"]["rows"]) == 1
    assert "dummy-person-one" not in path.read_text(encoding="utf-8")


def test_backup_never_overwrites(db):
    a = db_backup.backup_database(db / "out", now=NOW)
    b = db_backup.backup_database(db / "out", now=NOW)
    assert a != b and a.exists() and b.exists()


def test_backup_refuses_a_tracked_folder_inside_the_repo(db):
    with pytest.raises(ServiceError):
        db_backup.backup_database(Path(settings.BASE_DIR) / "docs")


def test_backup_allows_the_data_folder(db, monkeypatch):
    target = Path(settings.BASE_DIR) / "data" / "backups_test_tmp"
    try:
        assert db_backup._safe_folder(target) == target.resolve()
    finally:
        assert not target.exists()


def test_backup_failure_is_a_friendly_error(db, monkeypatch):
    def broken(*a, **k):
        raise OSError("disk")
    monkeypatch.setattr(Path, "write_text", broken)
    with pytest.raises(ServiceError):
        db_backup.backup_database(db / "out")


@pytest.fixture
def check(db):
    spec = importlib.util.spec_from_file_location("db_integration_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_integration_script_passes_and_cleans_up(check, db):
    rows = check.run_checks(services, settings, connection, crud, privacy, db_backup)
    assert [(n, d) for n, s, d in rows if s == "FAIL"] == []
    assert len(rows) >= 15
    with connection.connect() as conn:
        assert all(conn.fetchall(f"SELECT 1 FROM {t}") == [] for t in db_backup.TABLES)


def test_integration_main_restores_switches_and_reports_errors(check, db, monkeypatch, capsys):
    monkeypatch.setattr(settings, "MOCK_DB", True)
    monkeypatch.setattr(settings, "MOCK_TEXT", True)
    monkeypatch.setattr(settings, "DB_BACKEND", "sqlite")
    assert check.main() == 0
    assert settings.MOCK_DB is True
    monkeypatch.setattr(settings, "DB_BACKEND", "mysql")
    monkeypatch.setattr(settings, "DB_HOST", "127.0.0.1")
    monkeypatch.setattr(settings, "DB_PORT", 1)
    monkeypatch.setattr(settings, "DB_USER", "nobody")
    monkeypatch.setattr(settings, "DB_PASSWORD", "sentinel-password-123")
    assert check.main() == 1
    assert settings.MOCK_DB is True
    out = capsys.readouterr().out
    assert "could not use the database" in out
    assert "reason:" in out and "sentinel-password-123" not in out
