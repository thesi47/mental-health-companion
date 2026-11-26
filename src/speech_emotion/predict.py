"""Real speech emotion prediction used by ``services.analyze_audio`` (BE-015).

Loads the saved CNN from ``models/speech_emotion/`` (``model.keras`` + ``meta.json``, written by
``train.py``) and scores one audio file with the SAME feature code as training
(``feature_extraction.extract_features``). TensorFlow and librosa are imported only when a
model is first loaded or a file is analysed, so importing this module is cheap.

Deleting the temporary recording is done by ``services.analyze_audio`` in a ``finally`` block
(BE-016), so it also covers files that fail validation. No Streamlit code here.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from config import settings
from src.schemas import (
    EMOTION_LABELS,
    ERR_AUDIO_TOO_LONG,
    ERR_FEATURE_UNAVAILABLE,
    EmotionResult,
    ServiceError,
)
from src.speech_emotion import feature_extraction as fe
from src.speech_emotion.train import META_FILE, MODEL_FILE
from src.utils.audio_utils import validate_audio_file

# Loaded models by folder; reloaded when the model file changes (for example after retraining).
_CACHE: dict[str, tuple[int, object, dict]] = {}


def speech_model_dir() -> Path:
    """Folder of the saved speech model (``models/speech_emotion``)."""
    return Path(settings.MODELS_DIR) / "speech_emotion"


def clear_cache() -> None:
    """Forget loaded models (used by tests)."""
    _CACHE.clear()


def _load_model(model_dir: Path) -> tuple[object, dict]:
    """``(keras_model, meta)``; any problem becomes the friendly "not ready" error."""
    model_path = model_dir / MODEL_FILE
    try:
        mtime = model_path.stat().st_mtime_ns
    except OSError as exc:  # model not downloaded yet
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc

    cached = _CACHE.get(str(model_path))
    if cached and cached[0] == mtime:
        return cached[1], cached[2]
    try:
        meta = json.loads((model_dir / META_FILE).read_text(encoding="utf-8"))
        if set(meta["labels"]) != set(EMOTION_LABELS) or meta["feature_version"] != fe.FEATURE_VERSION:
            raise ValueError("model was trained with other labels or features")
        import tensorflow as tf  # lazy: keeps importing this module cheap

        model = tf.keras.models.load_model(model_path)
    except Exception as exc:  # unreadable file, missing library or file, mismatching model
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc
    _CACHE[str(model_path)] = (mtime, model, meta)
    return model, meta


def predict_speech_emotion(audio_path: str, model_dir: str | Path | None = None) -> EmotionResult:
    """Emotion of one audio file: best label, its confidence and a score for every project label.

    Raises ``ServiceError`` for a missing, empty, unreadable, silent, wrong-type or too long
    file, and when the model is not available on this computer.
    """
    path = validate_audio_file(audio_path)
    model, meta = _load_model(Path(model_dir) if model_dir is not None else speech_model_dir())

    samples = fe.load_audio(path)
    if samples.size / fe.SAMPLE_RATE > settings.MAX_AUDIO_SECONDS:  # mp3 length is known only now
        raise ServiceError(ERR_AUDIO_TOO_LONG.format(max_seconds=settings.MAX_AUDIO_SECONDS))
    features = fe.features_from_samples(samples)

    try:
        probabilities = np.asarray(model.predict(features[None, ...], verbose=0), dtype=float)[0]
    except Exception as exc:
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc

    scores = dict.fromkeys(EMOTION_LABELS, 0.0)
    for label, probability in zip(meta["labels"], probabilities):
        scores[label] = round(min(max(float(probability), 0.0), 1.0), 4)
    emotion = max(EMOTION_LABELS, key=lambda label: scores[label])
    return EmotionResult(emotion, scores[emotion], scores, "speech")
