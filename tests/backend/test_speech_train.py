"""Tests for src/speech_emotion/train.py (BE-013). Random dummy features only; no real speech."""

import json

import numpy as np
import pytest

from src.schemas import EMOTION_LABELS
from src.speech_emotion import feature_extraction as fe
from src.speech_emotion import train


def test_class_weights_favour_rare_classes():
    weights = train.class_weights([0, 0, 0, 0, 1, 2, 2], n_classes=4)
    assert weights[1] > weights[2] > weights[0]
    assert weights[3] == 1.0  # a class without examples must not break training
    assert weights[0] == pytest.approx(7 / (4 * 4))


def test_class_weights_balanced_data_gives_one():
    assert train.class_weights([0, 1, 2, 3] * 5, 4) == {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0}


@pytest.fixture(scope="module")
def tiny_features(tmp_path_factory):
    pytest.importorskip("tensorflow")
    folder = tmp_path_factory.mktemp("features")
    rng = np.random.default_rng(0)
    for split, n in (("train", 40), ("validation", 15), ("test", 10)):
        y = np.arange(n) % len(EMOTION_LABELS)
        x = rng.normal(size=(n, fe.N_FRAMES, fe.N_FEATURES)).astype("float32")
        x[:, :, 0] += y[:, None]  # a signal the network can learn
        np.save(folder / f"X_{split}.npy", x)
        np.save(folder / f"y_{split}.npy", y)
    return folder


def test_model_shapes():
    pytest.importorskip("tensorflow")
    model = train.build_model()
    assert model.input_shape == (None, fe.N_FRAMES, fe.N_FEATURES)
    assert model.output_shape == (None, len(EMOTION_LABELS))
    assert model.count_params() < 300_000


def test_training_saves_model_and_metadata(tiny_features, tmp_path):
    summary = train.train_model(tiny_features, tmp_path / "out", epochs=2, batch_size=16)
    assert (tmp_path / "out" / train.MODEL_FILE).is_file()
    meta = json.loads((tmp_path / "out" / train.META_FILE).read_text())
    assert meta["labels"] == list(EMOTION_LABELS)
    assert meta["n_frames"] == fe.N_FRAMES and meta["n_features"] == fe.N_FEATURES
    assert meta["feature_version"] == fe.FEATURE_VERSION
    assert summary["epochs_run"] <= 2 and 0.0 <= summary["val_accuracy"] <= 1.0
    assert sum(meta["train_class_counts"].values()) == 40


def test_saved_model_reloads_and_gives_probabilities(tiny_features, tmp_path):
    import tensorflow as tf

    train.train_model(tiny_features, tmp_path / "out", epochs=1, batch_size=16)
    model = tf.keras.models.load_model(tmp_path / "out" / train.MODEL_FILE)
    probabilities = train.predict_probabilities(model, np.load(tiny_features / "X_test.npy"))
    assert probabilities.shape == (10, len(EMOTION_LABELS))
    assert np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-4)


def test_training_needs_train_and_validation_examples(tiny_features, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    for split in ("train", "validation"):
        np.save(empty / f"X_{split}.npy", np.zeros((0, fe.N_FRAMES, fe.N_FEATURES), dtype="float32"))
        np.save(empty / f"y_{split}.npy", np.zeros(0, dtype="int64"))
    with pytest.raises(ValueError):
        train.train_model(empty, tmp_path / "out", epochs=1)
