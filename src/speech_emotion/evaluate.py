"""Evaluate the speech emotion model on the test split and export the results (BE-014).

Uses the same metric and export code as the text models (``src.text_emotion.evaluate``), so the
Model Results page reads ``docs/results/speech_models.csv`` (columns
``model,accuracy,macro_f1,dataset,date``) and ``docs/results/<model>_confusion.csv`` in the
agreed format (decision 9). The test split holds speakers the model never saw in training.

Datasets are acted speech, so expect lower accuracy on real microphone audio; the notes saved
next to the numbers say so. TensorFlow is imported lazily. No Streamlit code here.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_fscore_support

from src.schemas import EMOTION_LABELS
from src.speech_emotion import train
from src.text_emotion import evaluate as shared

SPEECH_RESULTS_FILE = "speech_models.csv"
MODEL_NAME = "speech_cnn"
DATASET_NAME = "ravdess+tess+crema_d"
NOTE = (
    "Acted speech corpora, speaker-independent test split. Real microphone recordings are "
    "noisier and spontaneous speech is less exaggerated, so expect lower accuracy in the app."
)


def per_class_report(y_true, y_pred, labels) -> pd.DataFrame:
    """Precision, recall, F1 and number of true examples for every label."""
    labels = list(labels)
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0
    )
    return pd.DataFrame(
        {
            "label": labels,
            "precision": np.round(precision, 4),
            "recall": np.round(recall, 4),
            "f1": np.round(f1, 4),
            "support": support.astype(int),
        }
    )


def export_speech_results(
    y_true,
    y_pred,
    labels=EMOTION_LABELS,
    results_dir: str | Path | None = None,
    model: str = MODEL_NAME,
    dataset: str = DATASET_NAME,
    today: str | None = None,
) -> dict:
    """Write the speech results table row, the confusion matrix and the per-class report.

    Returns the scores and the paths of the three files.
    """
    labels = list(labels)
    results_path, confusion_path = shared.export_results(
        model, dataset, y_true, y_pred, labels, results_dir, today, results_file=SPEECH_RESULTS_FILE
    )
    report_path = results_path.parent / f"{model}_per_class.csv"
    per_class_report(y_true, y_pred, labels).to_csv(report_path, index=False)
    scores = shared.evaluate_predictions(y_true, y_pred, labels)
    return {**scores, "results": results_path, "confusion": confusion_path, "per_class": report_path, "note": NOTE}


def evaluate_saved_model(
    model_dir: str | Path,
    features_dir: str | Path,
    results_dir: str | Path | None = None,
    split: str = "test",
    model_name: str = MODEL_NAME,
) -> dict:
    """Load ``model_dir``/model.keras, predict the ``split`` features and export the results.

    ``model_name`` is the name in the results table (and in the ``<name>_confusion.csv`` file),
    so two training runs can sit side by side, for example ``speech_cnn`` and ``speech_cnn_augmented``.
    """
    train._keras()  # friendly error if TensorFlow is missing
    import tensorflow as tf

    model_dir = Path(model_dir)
    meta = json.loads((model_dir / train.META_FILE).read_text(encoding="utf-8"))
    labels = meta["labels"]
    model = tf.keras.models.load_model(model_dir / train.MODEL_FILE)
    x, y = train.load_split(features_dir, split)
    if len(x) == 0:
        raise ValueError(f"The {split} split has no examples.")
    predicted = train.predict_probabilities(model, x).argmax(axis=1)
    y_true = [labels[i] for i in y]
    y_pred = [labels[i] for i in predicted]
    return export_speech_results(y_true, y_pred, labels, results_dir, model=model_name)
