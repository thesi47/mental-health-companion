"""Tests for src/speech_emotion/predict.py and the real branch of analyze_audio (BE-015).

A tiny model is trained for one epoch on random dummy features; the audio is a synthetic tone.
"""

import json
import shutil
import wave

import numpy as np
import pytest

pytest.importorskip("librosa")
pytest.importorskip("tensorflow")

from config import settings
from src import services
from src.schemas import EMOTION_LABELS, ERR_AUDIO_TOO_LONG, ERR_FEATURE_UNAVAILABLE, EmotionResult, ServiceError
from src.speech_emotion import feature_extraction as fe
from src.speech_emotion import predict, train


def write_wav(path, seconds=2.0, hz=220.0, rate=fe.SAMPLE_RATE, amplitude=0.5):
    t = np.arange(int(seconds * rate)) / rate
    samples = amplitude * (1 + 0.3 * np.sin(2 * np.pi * 3 * t)) * np.sin(2 * np.pi * hz * t)
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes((samples * 32767).astype("<i2").tobytes())
    return path


@pytest.fixture(scope="module")
def model_dir(tmp_path_factory):
    root = tmp_path_factory.mktemp("speech_model")
    features = root / "features"
    features.mkdir()
    rng = np.random.default_rng(3)
    for split, n in (("train", 30), ("validation", 10)):
        np.save(features / f"X_{split}.npy", rng.normal(size=(n, fe.N_FRAMES, fe.N_FEATURES)).astype("float32"))
        np.save(features / f"y_{split}.npy", np.arange(n) % len(EMOTION_LABELS))
    train.train_model(features, root / "model", epochs=1, batch_size=16)
    return root / "model"


@pytest.fixture(autouse=True)
def fresh_cache_and_limits(monkeypatch):
    predict.clear_cache()
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 30)
    monkeypatch.setattr(settings, "ALLOWED_AUDIO_FORMATS", ("wav", "mp3"))
    yield
    predict.clear_cache()


def test_returns_an_emotion_result_with_a_score_per_label(tmp_path, model_dir):
    result = predict.predict_speech_emotion(str(write_wav(tmp_path / "clip.wav")), model_dir)
    assert isinstance(result, EmotionResult) and result.source == "speech"
    assert result.emotion in EMOTION_LABELS
    assert set(result.all_scores) == set(EMOTION_LABELS)
    assert result.confidence == max(result.all_scores.values())
    assert 0.0 <= result.confidence <= 1.0
    assert sum(result.all_scores.values()) == pytest.approx(1.0, abs=0.01)


def test_same_file_gives_the_same_result(tmp_path, model_dir):
    clip = str(write_wav(tmp_path / "clip.wav"))
    assert predict.predict_speech_emotion(clip, model_dir) == predict.predict_speech_emotion(clip, model_dir)


def test_model_is_loaded_once_and_reloaded_when_the_file_changes(tmp_path, model_dir, monkeypatch):
    clip = str(write_wav(tmp_path / "clip.wav"))
    predict.predict_speech_emotion(clip, model_dir)
    first = predict._CACHE[str(model_dir / train.MODEL_FILE)][1]
    predict.predict_speech_emotion(clip, model_dir)
    assert predict._CACHE[str(model_dir / train.MODEL_FILE)][1] is first
    copy = tmp_path / "copy"
    shutil.copytree(model_dir, copy)
    predict.predict_speech_emotion(clip, copy)
    assert len(predict._CACHE) == 2


def test_missing_model_is_a_friendly_error(tmp_path):
    with pytest.raises(ServiceError, match=ERR_FEATURE_UNAVAILABLE):
        predict.predict_speech_emotion(str(write_wav(tmp_path / "clip.wav")), tmp_path / "nothing")


def test_model_with_other_labels_is_refused(tmp_path, model_dir):
    broken = tmp_path / "other"
    shutil.copytree(model_dir, broken)
    meta = json.loads((broken / train.META_FILE).read_text())
    meta["labels"] = ["a", "b", "c", "d", "e"]
    (broken / train.META_FILE).write_text(json.dumps(meta))
    with pytest.raises(ServiceError, match=ERR_FEATURE_UNAVAILABLE):
        predict.predict_speech_emotion(str(write_wav(tmp_path / "clip.wav")), broken)


def test_model_with_other_feature_version_is_refused(tmp_path, model_dir):
    old = tmp_path / "old"
    shutil.copytree(model_dir, old)
    meta = json.loads((old / train.META_FILE).read_text())
    meta["feature_version"] = fe.FEATURE_VERSION + 1
    (old / train.META_FILE).write_text(json.dumps(meta))
    with pytest.raises(ServiceError, match=ERR_FEATURE_UNAVAILABLE):
        predict.predict_speech_emotion(str(write_wav(tmp_path / "clip.wav")), old)


def test_corrupt_model_file_is_a_friendly_error(tmp_path, model_dir):
    broken = tmp_path / "corrupt"
    shutil.copytree(model_dir, broken)
    (broken / train.MODEL_FILE).write_bytes(b"not a keras model")
    with pytest.raises(ServiceError, match=ERR_FEATURE_UNAVAILABLE):
        predict.predict_speech_emotion(str(write_wav(tmp_path / "clip.wav")), broken)


@pytest.mark.parametrize("name, content", [("empty.wav", b""), ("notes.txt", b"hi"), ("broken.wav", b"x" * 100)])
def test_bad_files_raise_service_errors(tmp_path, model_dir, name, content):
    bad = tmp_path / name
    bad.write_bytes(content)
    with pytest.raises(ServiceError):
        predict.predict_speech_emotion(str(bad), model_dir)


def test_missing_file(tmp_path, model_dir):
    with pytest.raises(ServiceError):
        predict.predict_speech_emotion(str(tmp_path / "gone.wav"), model_dir)


def test_too_long_wav_uses_the_configured_limit(tmp_path, model_dir, monkeypatch):
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 1)
    with pytest.raises(ServiceError, match=ERR_AUDIO_TOO_LONG.format(max_seconds=1)):
        predict.predict_speech_emotion(str(write_wav(tmp_path / "long.wav", seconds=3)), model_dir)


def test_silent_recording_is_refused(tmp_path, model_dir):
    silent = tmp_path / "silent.wav"
    with wave.open(str(silent), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(16000)
        clip.writeframes(b"\x00\x00" * 16000)
    with pytest.raises(ServiceError):
        predict.predict_speech_emotion(str(silent), model_dir)


# --- through services.analyze_audio with the real switch --------------------------------
def test_services_uses_the_real_model_when_the_switch_is_off(tmp_path, model_dir, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_SPEECH", False)
    monkeypatch.setattr(settings, "MODELS_DIR", model_dir.parent.parent / "models_unused")
    monkeypatch.setattr(predict, "speech_model_dir", lambda: model_dir)
    uploads = tmp_path / "user_audio"
    uploads.mkdir()
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", uploads)
    clip = write_wav(uploads / "upload.wav")
    result = services.analyze_audio(str(clip))
    assert result.source == "speech" and set(result.all_scores) == set(EMOTION_LABELS)
    assert not clip.exists()  # BE-016: gone right after the analysis


def test_services_real_branch_without_a_model_is_friendly_and_still_deletes(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_SPEECH", False)
    monkeypatch.setattr(predict, "speech_model_dir", lambda: tmp_path / "no_model_here")
    uploads = tmp_path / "user_audio"
    uploads.mkdir()
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", uploads)
    clip = write_wav(uploads / "upload.wav")
    with pytest.raises(ServiceError, match=ERR_FEATURE_UNAVAILABLE):
        services.analyze_audio(str(clip))
    assert not clip.exists()


# --- mp3: its length is only known after decoding --------------------------------------
def write_mp3(path, seconds=2.0, rate=fe.SAMPLE_RATE):
    sf = pytest.importorskip("soundfile")
    if "MP3" not in sf.available_formats():
        pytest.skip("this libsndfile cannot write mp3")
    t = np.arange(int(seconds * rate)) / rate
    sf.write(str(path), 0.5 * np.sin(2 * np.pi * 220 * t), rate, format="MP3")
    return path


def test_mp3_is_analysed(tmp_path, model_dir):
    result = predict.predict_speech_emotion(str(write_mp3(tmp_path / "clip.mp3")), model_dir)
    assert result.source == "speech" and result.emotion in EMOTION_LABELS


def test_too_long_mp3_is_refused_after_decoding(tmp_path, model_dir, monkeypatch):
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 1)
    with pytest.raises(ServiceError, match=ERR_AUDIO_TOO_LONG.format(max_seconds=1)):
        predict.predict_speech_emotion(str(write_mp3(tmp_path / "long.mp3", seconds=3)), model_dir)
