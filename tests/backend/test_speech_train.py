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


# --- augmentation, softer class weights, run options (accuracy round 2) ------------------
def test_softer_class_weights():
    y = [0] * 4 + [1] * 2 + [2] * 1
    full = train.class_weights(y, 3)
    soft = train.class_weights(y, 3, power=0.5)
    assert train.class_weights(y, 3, power=0.0) == {0: 1.0, 1: 1.0, 2: 1.0}
    assert soft[2] > soft[1] > soft[0]
    assert soft[2] / soft[0] < full[2] / full[0]  # less extreme than the balanced weights
    assert soft[2] == pytest.approx(full[2] ** 0.5)


def test_augmentation_keeps_shape_and_changes_values():
    pytest.importorskip("tensorflow")
    x = np.random.default_rng(0).normal(size=(16, fe.N_FRAMES, fe.N_FEATURES)).astype("float32")
    out = train.augment_features(x).numpy()
    assert out.shape == x.shape and out.dtype == np.float32 and np.isfinite(out).all()
    assert not np.allclose(out, x)
    assert np.abs(out - x).mean() < 1.5  # a change, not a replacement


def test_augmentation_masks_blocks_of_frames_and_mfcc_coefficients():
    pytest.importorskip("tensorflow")
    x = np.ones((64, fe.N_FRAMES, fe.N_FEATURES), dtype="float32")
    out = train.augment_features(x, noise=0.0, max_shift=0).numpy()
    assert (out == 0).any()  # some frames or coefficients were masked
    assert (out[:, :, fe.N_MFCC :] == 1.0).sum() > 0  # pitch/energy survive the frequency mask
    freq_masked = (out[:, 0, : fe.N_MFCC] == 0).sum(axis=1)
    assert freq_masked.max() <= 6  # at most mask_freq coefficients per example
    time_masked = (out[:, :, fe.N_FEATURES - 1] == 0).sum(axis=1)
    assert time_masked.max() <= 20  # at most mask_time frames per example


def test_augmentation_is_random_between_calls():
    pytest.importorskip("tensorflow")
    x = np.zeros((8, fe.N_FRAMES, fe.N_FEATURES), dtype="float32")
    assert not np.allclose(train.augment_features(x).numpy(), train.augment_features(x).numpy())


def test_training_records_the_run_options(tiny_features, tmp_path):
    summary = train.train_model(tiny_features, tmp_path / "a", epochs=1, batch_size=16)
    meta = json.loads((tmp_path / "a" / train.META_FILE).read_text())
    assert meta["augment"] is True and meta["class_weight_power"] == train.CLASS_WEIGHT_POWER
    train.train_model(tiny_features, tmp_path / "b", epochs=1, batch_size=16, augment=False, weight_power=1.0)
    meta = json.loads((tmp_path / "b" / train.META_FILE).read_text())
    assert meta["augment"] is False and meta["class_weight_power"] == 1.0
    assert summary["epochs_run"] == 1


def test_learning_rate_option():
    pytest.importorskip("tensorflow")
    assert float(train.build_model().optimizer.learning_rate) == pytest.approx(5e-4)
    assert float(train.build_model(learning_rate=1e-3).optimizer.learning_rate) == pytest.approx(1e-3)
