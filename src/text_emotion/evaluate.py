"""Metrics and results export for the text emotion models (BE-009).

Writes the files the frontend's Model Results page reads, in the format agreed in
``docs/shared/decisions.md`` row 9:

- ``docs/results/text_models.csv``: columns ``model,accuracy,macro_f1,dataset,date``
  (one row per model and dataset; running a model again replaces its row)
- ``docs/results/<model>_confusion.csv``: header = the labels, one row per true label in
  the same order as the header (rows = true, columns = predicted), counts only

Use the same function for the baseline and for DistilBERT so both are scored on the same
mapped label set. No Streamlit code here.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

RESULTS_FILE = "text_models.csv"
RESULTS_COLUMNS = ["model", "accuracy", "macro_f1", "dataset", "date"]


def default_results_dir() -> Path:
    """``docs/results`` of this repository."""
    return Path(__file__).resolve().parents[2] / "docs" / "results"


def evaluate_predictions(y_true, y_pred, labels) -> dict:
    """Accuracy and macro-F1 (macro over ``labels``)."""
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=list(labels), average="macro", zero_division=0)),
    }


def confusion_frame(y_true, y_pred, labels) -> pd.DataFrame:
    """Confusion counts: rows = true label, columns = predicted label, both in ``labels`` order."""
    labels = list(labels)
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    return pd.DataFrame(matrix, columns=labels)


def export_results(
    model: str,
    dataset: str,
    y_true,
    y_pred,
    labels,
    results_dir: str | Path | None = None,
    today: str | None = None,
    results_file: str = RESULTS_FILE,
) -> tuple[Path, Path]:
    """Write/update the results table row and the confusion matrix of ``model``.

    ``results_file`` names the table (default ``text_models.csv``; speech uses ``speech_models.csv``).
    Returns ``(results_csv_path, confusion_csv_path)``.
    """
    results_dir = Path(results_dir) if results_dir is not None else default_results_dir()
    results_dir.mkdir(parents=True, exist_ok=True)

    scores = evaluate_predictions(y_true, y_pred, labels)
    row = {
        "model": model,
        "accuracy": round(scores["accuracy"], 4),
        "macro_f1": round(scores["macro_f1"], 4),
        "dataset": dataset,
        "date": today or date.today().isoformat(),
    }

    results_path = results_dir / results_file
    if results_path.exists():
        table = pd.read_csv(results_path, dtype=str, keep_default_na=False)
        same = (table["model"] == model) & (table["dataset"] == dataset)
        table = table[~same]
    else:
        table = pd.DataFrame(columns=RESULTS_COLUMNS)
    table = pd.concat([table, pd.DataFrame([row])], ignore_index=True)[RESULTS_COLUMNS]
    table.to_csv(results_path, index=False)

    confusion_path = results_dir / f"{model}_confusion.csv"
    confusion_frame(y_true, y_pred, labels).to_csv(confusion_path, index=False)
    return results_path, confusion_path
