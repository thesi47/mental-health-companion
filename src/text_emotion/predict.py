"""Real text emotion prediction used by ``services.analyze_text`` (BE-010).

Loads the saved baseline (TF-IDF + Logistic Regression) from
``models/text_emotion/baseline/``. A DistilBERT loader can be added here later; the
function below keeps its signature either way. No Streamlit code, and scikit-learn /
joblib are imported only when a model is first loaded, so importing this module is cheap.
"""

from __future__ import annotations

from pathlib import Path

from config import settings
from src.schemas import EMOTION_LABELS, ERR_FEATURE_UNAVAILABLE, EmotionResult, ServiceError
from src.text_emotion.preprocess import prepare_input

MODEL_FILE = "model.joblib"

# Loaded models by folder; reloaded when the file changes (for example after retraining).
_CACHE: dict[str, tuple[int, object]] = {}


def baseline_model_dir() -> Path:
    """Folder of the saved baseline (``models/text_emotion/baseline``)."""
    return Path(settings.MODELS_DIR) / "text_emotion" / "baseline"


def clear_cache() -> None:
    """Forget loaded models (used by tests)."""
    _CACHE.clear()


def _load_model(model_dir: Path):
    path = model_dir / MODEL_FILE
    try:
        mtime = path.stat().st_mtime_ns
    except OSError as exc:  # no model downloaded yet
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc

    cached = _CACHE.get(str(path))
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        import joblib  # lazy: keeps importing this module cheap

        model = joblib.load(path)
        if not (hasattr(model, "predict_proba") and hasattr(model, "classes_")):
            raise TypeError("not a classifier with probabilities")
    except Exception as exc:  # unreadable file, missing library, wrong object
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc
    _CACHE[str(path)] = (mtime, model)
    return model


def predict_text_emotion(text: str, model_dir: str | Path | None = None) -> EmotionResult:
    """Emotion of ``text``: best label, its confidence and a score for every project label.

    Raises ``ServiceError`` for blank text and when the model is not available on this
    computer. Very long text is cut (see ``preprocess.MAX_INPUT_CHARS``) instead of failing.
    """
    cleaned = prepare_input(text)
    model = _load_model(Path(model_dir) if model_dir is not None else baseline_model_dir())

    try:
        probabilities = model.predict_proba([cleaned])[0]
    except Exception as exc:
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc

    scores = dict.fromkeys(EMOTION_LABELS, 0.0)
    for label, probability in zip(model.classes_, probabilities):
        if label in scores:
            scores[label] = round(min(max(float(probability), 0.0), 1.0), 4)
    emotion = max(EMOTION_LABELS, key=lambda label: scores[label])
    return EmotionResult(emotion, scores[emotion], scores, "text")
