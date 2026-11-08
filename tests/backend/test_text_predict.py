"""Tests for src/text_emotion/predict.py and its use through services (BE-010). Dummy sentences only."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from test_text_train import make_frame

from config import settings
from src import services
from src.schemas import EMOTION_LABELS, ERR_EMPTY_TEXT, ERR_FEATURE_UNAVAILABLE, EmotionResult, ServiceError
from src.text_emotion import predict, train

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def model_dir(tmp_path_factory):
    folder = tmp_path_factory.mktemp("models") / "baseline"
    train.save_model(train.train_baseline(make_frame(), min_df=1), folder, dataset="goemotions")
    return folder


@pytest.fixture(autouse=True)
def fresh_cache():
    predict.clear_cache()
    yield
    predict.clear_cache()


def test_prediction_has_the_contract_shape(model_dir):
    result = predict.predict_text_emotion("glad delighted wonderful today", model_dir)
    assert isinstance(result, EmotionResult)
    assert result.emotion == "happy" and result.source == "text"
    assert 0.0 <= result.confidence <= 1.0
    assert result.confidence == result.all_scores[result.emotion] == max(result.all_scores.values())
    assert set(result.all_scores) == set(EMOTION_LABELS)  # a score for every label
    assert sum(result.all_scores.values()) == pytest.approx(1.0, abs=0.01)


@pytest.mark.parametrize(
    "text, label",
    [
        ("sorrow tearful gloomy again", "sad"),
        ("deadline anxious pressure this week", "stressed"),
        ("furious outraged irritated", "angry"),
        ("table window schedule bus", "neutral"),
    ],
)
def test_sensible_labels_on_dummy_sentences(model_dir, text, label):
    assert predict.predict_text_emotion(text, model_dir).emotion == label


def test_label_missing_from_the_model_gets_a_zero_score(tmp_path):
    frame = make_frame()
    result = train.train_baseline(frame[frame["label"] != "stressed"], min_df=1)
    train.save_model(result, tmp_path, dataset="goemotions")
    scores = predict.predict_text_emotion("glad delighted", tmp_path).all_scores
    assert set(scores) == set(EMOTION_LABELS) and scores["stressed"] == 0.0


@pytest.mark.parametrize("blank", ["", "   ", "\n\t", None, "https://example.com"])
def test_blank_text_raises_a_friendly_error(model_dir, blank):
    with pytest.raises(ServiceError) as error:
        predict.predict_text_emotion(blank, model_dir)
    assert str(error.value) == ERR_EMPTY_TEXT


@pytest.mark.parametrize(
    "text",
    ["word " * 20000, "\U0001F622\U0001F622", "!!! ??? ...", "আমি খুশি", "café naïve 你好"],
)
def test_long_emoji_symbol_and_non_english_text_do_not_crash(model_dir, text):
    result = predict.predict_text_emotion(text, model_dir)
    assert result.emotion in EMOTION_LABELS and set(result.all_scores) == set(EMOTION_LABELS)


def test_missing_model_is_a_friendly_error(tmp_path):
    with pytest.raises(ServiceError, match=re.escape(ERR_FEATURE_UNAVAILABLE)):
        predict.predict_text_emotion("hello", tmp_path / "nothing-here")


def test_corrupt_or_wrong_model_file_is_a_friendly_error(tmp_path):
    (tmp_path / predict.MODEL_FILE).write_bytes(b"this is not a model")
    with pytest.raises(ServiceError, match=re.escape(ERR_FEATURE_UNAVAILABLE)):
        predict.predict_text_emotion("hello", tmp_path)

    import joblib

    joblib.dump({"not": "a classifier"}, tmp_path / predict.MODEL_FILE)
    predict.clear_cache()
    with pytest.raises(ServiceError, match=re.escape(ERR_FEATURE_UNAVAILABLE)):
        predict.predict_text_emotion("hello", tmp_path)


def test_model_is_cached_and_reloaded_when_the_file_changes(model_dir, tmp_path):
    folder = tmp_path / "copy"
    folder.mkdir()
    target = folder / predict.MODEL_FILE
    target.write_bytes((model_dir / predict.MODEL_FILE).read_bytes())

    predict.predict_text_emotion("glad", folder)
    first = predict._CACHE[str(target)][1]
    predict.predict_text_emotion("glad", folder)
    assert predict._CACHE[str(target)][1] is first  # served from the cache

    stat = target.stat()
    os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))  # file "changed"
    predict.predict_text_emotion("glad", folder)
    assert predict._CACHE[str(target)][1] is not first


def test_default_location_follows_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path)
    assert predict.baseline_model_dir() == tmp_path / "text_emotion" / "baseline"


def test_importing_predict_loads_no_ml_libraries():
    code = (
        "import sys\n"
        "import src.text_emotion.predict\n"
        "heavy = ['sklearn', 'joblib', 'torch', 'transformers', 'tensorflow', 'streamlit']\n"
        "print([m for m in heavy if m in sys.modules])\n"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"


# --- through the services layer (the only thing the frontend imports) --------------------------
def test_services_use_the_real_model_when_the_switch_is_off(monkeypatch, model_dir, tmp_path):
    models = tmp_path / "models"
    target = models / "text_emotion" / "baseline"
    target.mkdir(parents=True)
    for item in model_dir.iterdir():
        (target / item.name).write_bytes(item.read_bytes())
    monkeypatch.setattr(settings, "MODELS_DIR", models)
    monkeypatch.setattr(settings, "MOCK_TEXT", False)

    result = services.analyze_text("  furious outraged irritated  ")
    assert result.emotion == "angry" and result.source == "text"

    turn = services.process_message("anna", text="sorrow tearful gloomy")
    assert turn.emotion.emotion == "sad" and turn.emotion.source == "text"
    assert turn.risk and turn.crisis and turn.reply.message  # the other parts are still mock


def test_services_raise_a_friendly_error_when_no_model_is_downloaded(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(settings, "MOCK_TEXT", False)
    with pytest.raises(ServiceError, match=re.escape(ERR_FEATURE_UNAVAILABLE)):
        services.analyze_text("hello")
    with pytest.raises(ServiceError, match=re.escape(ERR_EMPTY_TEXT)):
        services.analyze_text("   ")
