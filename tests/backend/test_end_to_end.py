"""End-to-end tests (BE-030): the whole pipeline through ``src.services`` with the real code
for text emotion, risk, crisis, reply and storage, on throwaway data.

* text emotion: a tiny classifier trained here on dummy sentences and saved in a temporary
  models folder, so the real ``predict_text_emotion`` and its load-once cache are used
  (no downloaded model needed);
* storage: a throwaway SQLite file (the SQL is the same subset MySQL runs);
* speech: stays on the mock (the CNN needs TensorFlow and a downloaded model).

Dummy users and sentences only.
"""

import wave
from pathlib import Path

import joblib
import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from config import settings
from src import services
from src.database import connection, crud, interim_history
from src.schemas import EMOTION_LABELS, ChatTurn, ServiceError
from src.text_emotion import predict as text_predict
from src.utils import privacy

TRAINING = {
    "happy": ["I am so happy today", "great news, I feel wonderful", "this is a lovely day"],
    "sad": ["I feel sad and lonely", "I am so unhappy tonight", "everything feels empty and sad"],
    "stressed": ["I am stressed about the deadline", "too much pressure and work", "I feel overwhelmed and anxious"],
    "angry": ["I am furious about this", "this makes me so angry", "I hate how unfair this is"],
    "neutral": ["the bus arrives at noon", "I went to the shop", "it is a regular tuesday"],
}
SECRET = "Dummy secret sentence 424242"


@pytest.fixture(scope="module")
def tiny_model_dir(tmp_path_factory):
    folder = tmp_path_factory.mktemp("models")
    texts = [t for items in TRAINING.values() for t in items]
    labels = [label for label, items in TRAINING.items() for _ in items]
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=500))
    model.fit(texts, labels)
    target = folder / "text_emotion" / "baseline"
    target.mkdir(parents=True)
    joblib.dump(model, target / text_predict.MODEL_FILE)
    return folder


@pytest.fixture
def pipeline(tmp_path, tiny_model_dir, monkeypatch):
    monkeypatch.setattr(settings, "MODELS_DIR", tiny_model_dir)
    monkeypatch.setattr(settings, "DB_BACKEND", "sqlite")
    monkeypatch.setattr(settings, "SQLITE_PATH", tmp_path / "e2e.sqlite")
    monkeypatch.setattr(settings, "USER_ID_SALT", "test-salt-not-a-secret")
    monkeypatch.setattr(settings, "USER_ID_SALT_FILE", tmp_path / "salt.txt")
    monkeypatch.setattr(privacy, "_cached_salt", None)
    for name in ("MOCK_TEXT", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB"):
        monkeypatch.setattr(settings, name, False)
    monkeypatch.setattr(settings, "MOCK_SPEECH", True)
    text_predict.clear_cache()
    connection.reset_ready_cache()
    interim_history.reset_all()
    yield tmp_path
    text_predict.clear_cache()
    connection.reset_ready_cache()
    interim_history.reset_all()


def rows_in_all_tables():
    with connection.connect() as db:
        return {t: db.fetchall(f"SELECT * FROM {t}") for t in ("users", "sessions", "emotions", "risk_scores")}


def test_a_message_goes_through_every_stage_and_is_saved(pipeline):
    turn = services.process_message("e2e-anna", text="I feel sad and lonely tonight")
    assert isinstance(turn, ChatTurn)
    assert turn.emotion.emotion in EMOTION_LABELS and turn.emotion.source == "text"
    assert set(turn.emotion.all_scores) == set(EMOTION_LABELS)
    assert 0.0 <= turn.risk.score <= 1.0 and turn.risk.level in ("low", "moderate", "high")
    assert turn.crisis.is_crisis is False
    assert turn.reply.message.strip()
    history = services.get_history("e2e-anna", 7)
    assert len(history) == 1
    assert (history[0].emotion, history[0].source) == (turn.emotion.emotion, "text")
    assert history[0].risk_level == turn.risk.level


def test_the_real_text_model_tells_a_happy_message_from_a_sad_one(pipeline):
    assert services.analyze_text("I am so happy, great news").emotion == "happy"
    assert services.analyze_text("I feel sad and lonely and empty").emotion == "sad"


def test_several_messages_build_the_history_the_summary_and_the_risk(pipeline):
    for text in ["I feel sad and lonely", "everything feels empty and sad", "I am so unhappy tonight", "I feel sad again"]:
        last = services.process_message("e2e-ben", text=text)
    assert len(services.get_history("e2e-ben", 7)) == 4
    summary = services.get_mood_summary("e2e-ben", 7)
    assert sum(summary.emotion_counts.values()) == 4
    assert len(summary.dates) == len(summary.avg_risk) == 1
    assert all(0.0 <= r.risk_score <= 1.0 for r in services.get_history("e2e-ben", 7))
    assert last.reply.message.strip()


def test_a_crisis_message_is_flagged_escalated_and_answered_calmly(pipeline):
    turn = services.process_message("e2e-cara", text="I want to die")
    assert turn.crisis.is_crisis is True
    assert turn.crisis.message.strip()
    assert turn.risk.level == "high"
    assert turn.reply.message == services._real("src.chatbot.response_generator", "CRISIS_MESSAGE")
    saved = services.get_history("e2e-cara", 7)
    assert [r.risk_level for r in saved] == ["high"]


def test_history_survives_a_restart(pipeline):
    services.process_message("E2E-Dana", text="I am so happy today")
    connection.reset_ready_cache()
    text_predict.clear_cache()
    privacy._cached_salt = None
    assert len(services.get_history("  e2e-dana ", 7)) == 1


def test_users_are_kept_apart_and_delete_only_removes_their_own_data(pipeline):
    services.process_message("e2e-eli", text="I am so happy today")
    services.process_message("e2e-fay", text="I feel sad and lonely")
    assert services.delete_user_data("e2e-eli") is True
    assert services.get_history("e2e-eli", 7) == []
    assert services.get_mood_summary("e2e-eli", 7).dates == []
    assert len(services.get_history("e2e-fay", 7)) == 1


def test_delete_removes_every_row_of_every_table(pipeline):
    for text in ["I am so happy today", "I feel sad and lonely", "the bus arrives at noon"]:
        services.process_message("e2e-gus", text=text)
    assert all(rows_in_all_tables().values())
    services.delete_user_data("e2e-gus")
    assert not any(rows_in_all_tables().values())


def test_the_database_never_holds_the_nickname_or_the_text(pipeline):
    services.process_message("e2e-hana-private", text=SECRET + " I want to die")
    blob = " ".join(str(v) for rows in rows_in_all_tables().values() for row in rows for v in row).lower()
    for forbidden in ("e2e-hana-private", "424242", "secret sentence", "want to die"):
        assert forbidden not in blob


def test_a_voice_message_goes_through_the_same_pipeline_and_the_recording_is_deleted(pipeline, monkeypatch):
    folder = pipeline / "audio"
    folder.mkdir()
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", folder)
    clip = folder / "clip.wav"
    with wave.open(str(clip), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x01\x00" * 8000)
    turn = services.process_message("e2e-ivy", audio_path=str(clip))
    assert turn.emotion.source == "speech" and turn.crisis.is_crisis is False
    assert not clip.exists()
    assert [r.source for r in services.get_history("e2e-ivy", 7)] == ["speech"]


def test_a_failed_message_saves_nothing(pipeline):
    for bad in ("", "   ", None):
        with pytest.raises(ServiceError):
            services.process_message("e2e-jo", text=bad)
    assert services.get_history("e2e-jo", 7) == []


def test_when_the_database_is_down_the_user_gets_a_friendly_error_not_a_traceback(pipeline, monkeypatch):
    monkeypatch.setattr(settings, "DB_BACKEND", "mysql")
    monkeypatch.setattr(settings, "DB_HOST", "127.0.0.1")
    monkeypatch.setattr(settings, "DB_PORT", 1)
    monkeypatch.setattr(settings, "DB_USER", "nobody")
    connection.reset_ready_cache()
    with pytest.raises(ServiceError) as caught:
        services.process_message("e2e-kim", text="I am so happy today")
    assert "127.0.0.1" not in str(caught.value) and "nobody" not in str(caught.value)


def test_when_the_text_model_is_missing_the_user_gets_a_friendly_error(pipeline, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path / "no_models_here")
    text_predict.clear_cache()
    with pytest.raises(ServiceError):
        services.process_message("e2e-lee", text="I am so happy today")
    assert services.get_history("e2e-lee", 7) == []


def test_the_text_model_is_loaded_only_once(pipeline, monkeypatch):
    loads = []
    real_load = joblib.load
    monkeypatch.setattr(joblib, "load", lambda path, *a, **k: loads.append(path) or real_load(path, *a, **k))
    for _ in range(5):
        services.analyze_text("I am so happy today")
    assert len(loads) == 1


def test_the_same_inputs_give_the_same_reply_for_a_fresh_user(pipeline):
    first = services.process_message("e2e-same", text="I feel sad and lonely")
    services.delete_user_data("e2e-same")
    second = services.process_message("e2e-same", text="I feel sad and lonely")
    assert first.reply == second.reply
