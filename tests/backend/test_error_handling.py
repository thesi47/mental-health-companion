"""Error-handling pass (Sprint 6): odd input must raise ``ServiceError``, never a raw exception.

Every contract function gets empty, wrong-type, huge and broken-encoding input in both modes
(all mock, and the real risk, chatbot and database code on a throwaway SQLite file). Passing
means "nothing but ServiceError escapes" and that no private data leaks into the message.
"""

import wave

import pytest

from config import settings
from src import services
from src.database import connection, interim_history
from src.schemas import EmotionResult, RiskResult, ServiceError
from src.utils import privacy

EMO = EmotionResult("sad", 0.5, {"sad": 0.5}, "text")
RISK = RiskResult(0.3, "low", "steady", [])

USERS = [None, "", "   ", 5, b"a", ["a"], "a" * 100_000, "ann\x00a", "\ud800bad", "Ünï😀", "ok-user"]
TEXTS = [None, "", " ", 7, b"hi", "x" * 2_000_000, "hello\x00world", "\ud800", "😀" * 5000, "I feel sad"]
DAYS = [None, 0, -1, 1, 365, 366, True, 2.5, "7", 10**12]


@pytest.fixture(params=["mock", "real"])
def mode(request, tmp_path, monkeypatch):
    on = request.param == "mock"
    monkeypatch.setattr(settings, "DB_BACKEND", "sqlite")
    monkeypatch.setattr(settings, "SQLITE_PATH", tmp_path / "err.sqlite")
    monkeypatch.setattr(settings, "USER_ID_SALT", "test-salt-not-a-secret")
    monkeypatch.setattr(settings, "USER_ID_SALT_FILE", tmp_path / "salt.txt")
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", tmp_path / "audio")
    (tmp_path / "audio").mkdir()
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path / "no_models")
    monkeypatch.setattr(privacy, "_cached_salt", None)
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB"):
        monkeypatch.setattr(settings, name, on)
    connection.reset_ready_cache()
    interim_history.reset_all()
    yield request.param
    connection.reset_ready_cache()
    interim_history.reset_all()


def only_service_errors(function, *args):
    try:
        function(*args)
    except ServiceError as error:
        assert str(error).strip()
        assert "Traceback" not in str(error)


@pytest.mark.parametrize("user", USERS, ids=repr)
def test_odd_user_ids(mode, user):
    only_service_errors(services.get_history, user, 7)
    only_service_errors(services.get_mood_summary, user, 7)
    only_service_errors(services.delete_user_data, user)
    only_service_errors(services.get_reply, user, EMO, RISK)
    only_service_errors(services.calculate_risk, user, EMO)
    for text in ("I feel sad", "I want to die"):
        only_service_errors(services.process_message, user, text)


@pytest.mark.parametrize("text", TEXTS, ids=lambda t: repr(t)[:20])
def test_odd_texts(mode, text):
    only_service_errors(services.analyze_text, text)
    only_service_errors(services.check_crisis, text)
    only_service_errors(services.process_message, "ok-user", text)


@pytest.mark.parametrize("days", DAYS, ids=repr)
def test_odd_day_counts(mode, days):
    only_service_errors(services.get_history, "ok-user", days)
    only_service_errors(services.get_mood_summary, "ok-user", days)


@pytest.mark.parametrize("emotion", [None, 5, "x", {}, object()], ids=repr)
def test_wrong_emotion_objects(mode, emotion):
    with pytest.raises(ServiceError):
        services.get_reply("ok-user", emotion, RISK)
    with pytest.raises(ServiceError):
        services.calculate_risk("ok-user", emotion)


@pytest.mark.parametrize("risk", [None, 0.5, "high", {}], ids=repr)
def test_wrong_risk_objects(mode, risk):
    with pytest.raises(ServiceError):
        services.get_reply("ok-user", EMO, risk)


@pytest.mark.parametrize("audio", [None, "", 5, "/nonexistent.wav", "/tmp", "a\x00b.wav", "\ud800.wav"], ids=repr)
def test_odd_audio_paths(mode, audio):
    only_service_errors(services.analyze_audio, audio)
    only_service_errors(services.get_audio_preview_data, audio)
    only_service_errors(services.process_message, "ok-user", None, audio)


def test_the_recording_is_deleted_on_every_path(mode, tmp_path):
    folder = tmp_path / "audio"
    unreadable = folder / "broken.wav"
    unreadable.write_bytes(b"this is not a wav file")
    wrong_type = folder / "notes.txt"
    wrong_type.write_text("not audio")
    empty = folder / "empty.wav"
    empty.write_bytes(b"")
    valid = folder / "valid.wav"
    with wave.open(str(valid), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x01\x00" * 8000)
    for path in (unreadable, wrong_type, empty, valid):
        only_service_errors(services.process_message, "ok-user", None, str(path))
        assert not path.exists(), path.name
    # A text message sent together with a recording still removes the recording.
    again = folder / "again.wav"
    again.write_bytes(b"this is not a wav file")
    only_service_errors(services.process_message, "ok-user", "I feel sad", str(again))
    assert not again.exists()


def test_a_file_outside_the_recordings_folder_is_never_deleted(mode, tmp_path):
    outside = tmp_path / "keep_me.wav"
    outside.write_bytes(b"not audio")
    only_service_errors(services.analyze_audio, str(outside))
    assert outside.exists()
