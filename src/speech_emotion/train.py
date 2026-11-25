"""Train the speech emotion model: a small 1D CNN over the feature frames (BE-013).

Input: the arrays written by ``feature_extraction.build_feature_arrays`` (``X_<split>.npy`` of
shape ``(n, N_FRAMES, N_FEATURES)`` and ``y_<split>.npy``). Output: ``model.keras`` plus
``meta.json`` (labels, feature settings, training numbers) in ``models/speech_emotion/``.

TensorFlow is imported only inside the functions that need it. Training is meant for Google
Colab (see ``notebooks/05_speech_model_colab.py``); the unit tests train for two epochs on
random data to prove the plumbing. No Streamlit code here.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from src.schemas import EMOTION_LABELS, ERR_FEATURE_UNAVAILABLE, ServiceError
from src.speech_emotion import feature_extraction as fe

MODEL_FILE = "model.keras"
META_FILE = "meta.json"


def class_weights(y, n_classes: int) -> dict[int, float]:
    """Weight per class index: rare classes count more (``n / (n_classes * count)``).

    A class without examples gets weight 1.0 so training does not fail on it.
    """
    y = np.asarray(y, dtype=int)
    counts = np.bincount(y, minlength=n_classes).astype(float)
    total = counts.sum()
    return {i: float(total / (n_classes * c)) if c > 0 else 1.0 for i, c in enumerate(counts)}


def _keras():
    try:
        import tensorflow as tf

        return tf
    except ImportError as exc:
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc


def build_model(n_classes: int = len(EMOTION_LABELS), n_frames: int = fe.N_FRAMES, n_features: int = fe.N_FEATURES):
    """Three Conv1D blocks, global average pooling and a small dense head (about 130k weights)."""
    tf = _keras()
    layers = tf.keras.layers
    inputs = tf.keras.Input(shape=(n_frames, n_features))
    x = inputs
    for filters in (64, 128, 128):
        x = layers.Conv1D(filters, 5, padding="same")(x)
        x = layers.BatchNormalization()(x)
        x = layers.Activation("relu")(x)
        x = layers.MaxPooling1D(2)(x)
        x = layers.Dropout(0.2)(x)
    x = layers.GlobalAveragePooling1D()(x)
    x = layers.Dense(64, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(n_classes, activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs, name="speech_emotion_cnn")
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model


def load_split(features_dir: str | Path, split: str) -> tuple[np.ndarray, np.ndarray]:
    """``(X, y)`` of one split; an empty split gives empty arrays."""
    folder = Path(features_dir)
    return np.load(folder / f"X_{split}.npy"), np.load(folder / f"y_{split}.npy")


def train_model(
    features_dir: str | Path,
    out_dir: str | Path,
    epochs: int = 40,
    batch_size: int = 32,
    seed: int = 42,
    labels=EMOTION_LABELS,
    patience: int = 8,
) -> dict:
    """Train on the ``train`` split, pick the best epoch on ``validation``, save the model.

    Returns a small summary (epochs run, best validation loss/accuracy, class counts).
    """
    tf = _keras()
    tf.keras.utils.set_random_seed(seed)
    labels = list(labels)
    x_train, y_train = load_split(features_dir, "train")
    x_val, y_val = load_split(features_dir, "validation")
    if len(x_train) == 0 or len(x_val) == 0:
        raise ValueError("The train and validation splits must both contain examples.")

    model = build_model(len(labels), x_train.shape[1], x_train.shape[2])
    stop = tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=patience, restore_best_weights=True)
    history = model.fit(
        x_train,
        y_train,
        validation_data=(x_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        class_weight=class_weights(y_train, len(labels)),
        callbacks=[stop],
        verbose=0,
    )

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save(out_dir / MODEL_FILE)
    val_loss, val_accuracy = model.evaluate(x_val, y_val, verbose=0)
    summary = {
        "labels": labels,
        "feature_version": fe.FEATURE_VERSION,
        "sample_rate": fe.SAMPLE_RATE,
        "clip_seconds": fe.CLIP_SECONDS,
        "n_frames": int(x_train.shape[1]),
        "n_features": int(x_train.shape[2]),
        "epochs_run": len(history.history["loss"]),
        "val_loss": round(float(val_loss), 4),
        "val_accuracy": round(float(val_accuracy), 4),
        "train_examples": int(len(x_train)),
        "validation_examples": int(len(x_val)),
        "train_class_counts": {labels[i]: int(c) for i, c in enumerate(np.bincount(y_train, minlength=len(labels)))},
        "trained_on": date.today().isoformat(),
        "seed": seed,
    }
    (out_dir / META_FILE).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def predict_probabilities(model, features: np.ndarray) -> np.ndarray:
    """Probabilities ``(n, n_classes)`` for a batch of feature arrays."""
    return np.asarray(model.predict(features, verbose=0), dtype=float)
