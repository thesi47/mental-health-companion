"""Train the baseline text emotion model: TF-IDF + Logistic Regression (BE-007).

The baseline is the sanity check and the fallback if DistilBERT is not ready. Input is
the ``prepared.csv`` written by ``notebooks/01_text_eda.py`` (columns ``text``,
``label``, ``split``, ``source``). Datasets and models are never committed.

Run from the project root::

    python -m src.text_emotion.train --data data/text_emotion/prepared.csv

No Streamlit code here; scikit-learn is imported at the top because this module is
only used for training, never by ``services.py`` at import time.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from config import settings
from src.schemas import EMOTION_LABELS
from src.text_emotion.evaluate import evaluate_predictions, export_results
from src.text_emotion.labels import GOEMOTIONS_TO_PROJECT
from src.text_emotion.preprocess import tokenize

MODEL_NAME = "tfidf_logreg"
SEED = 42


def default_model_dir() -> Path:
    """Where the baseline is saved and loaded (``models/text_emotion/baseline``)."""
    return Path(settings.MODELS_DIR) / "text_emotion" / "baseline"


@dataclass
class TrainResult:
    pipeline: Pipeline
    labels: list  # project labels seen in the training data, in EMOTION_LABELS order
    y_true: list
    y_pred: list
    metrics: dict  # accuracy, macro_f1, n_train, n_test


def build_pipeline(min_df: int = 2, c: float = 1.0, seed: int = SEED) -> Pipeline:
    """TF-IDF (1-2 grams) feeding a class-weighted Logistic Regression."""
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    tokenizer=tokenize,
                    lowercase=False,  # tokenize() lowercases
                    token_pattern=None,
                    ngram_range=(1, 2),
                    min_df=min_df,
                    sublinear_tf=True,
                ),
            ),
            (
                "clf",
                LogisticRegression(C=c, max_iter=1000, class_weight="balanced", random_state=seed),
            ),
        ]
    )


def split_data(df: pd.DataFrame, test_size: float = 0.2, seed: int = SEED):
    """Return ``(train, test)`` frames.

    Uses the official ``split`` column when it has both ``train`` and ``test`` rows;
    otherwise a stratified split, so every class keeps its share.
    """
    if "split" in df.columns and {"train", "test"} <= set(df["split"]):
        return df[df["split"] == "train"], df[df["split"] == "test"]
    return train_test_split(df, test_size=test_size, random_state=seed, stratify=df["label"])


def train_baseline(
    df: pd.DataFrame, min_df: int = 2, c: float = 1.0, test_size: float = 0.2, seed: int = SEED
) -> TrainResult:
    """Fit the baseline on ``df`` (columns ``text`` and ``label``) and score it on the test part."""
    unknown = set(df["label"]) - set(EMOTION_LABELS)
    if unknown:
        raise ValueError(f"Labels outside the project label list: {sorted(unknown)}")
    train, test = split_data(df, test_size=test_size, seed=seed)
    if train.empty or test.empty:
        raise ValueError("Need both training and test examples.")

    pipeline = build_pipeline(min_df=min_df, c=c, seed=seed)
    pipeline.fit(train["text"].tolist(), train["label"].tolist())

    y_true = test["label"].tolist()
    y_pred = pipeline.predict(test["text"].tolist()).tolist()
    labels = [label for label in EMOTION_LABELS if label in set(train["label"])]
    metrics = {
        **evaluate_predictions(y_true, y_pred, labels),
        "n_train": int(len(train)),
        "n_test": int(len(test)),
    }
    return TrainResult(pipeline, labels, y_true, y_pred, metrics)


def save_model(result: TrainResult, model_dir: str | Path, dataset: str) -> Path:
    """Write ``model.joblib`` and ``metadata.json`` into ``model_dir`` (created if needed)."""
    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(result.pipeline, model_dir / "model.joblib")
    metadata = {
        "model": MODEL_NAME,
        "dataset": dataset,
        "date": date.today().isoformat(),
        "labels": result.labels,
        "label_mapping": GOEMOTIONS_TO_PROJECT if dataset == "goemotions" else None,
        "sklearn_version": sklearn.__version__,
        **result.metrics,
    }
    (model_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return model_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train the TF-IDF + Logistic Regression baseline.")
    parser.add_argument("--data", default="data/text_emotion/prepared.csv", help="prepared.csv from the EDA script")
    parser.add_argument("--source", default="goemotions", help="which dataset in prepared.csv to train on")
    parser.add_argument("--model-dir", default=None, help="where to save (default: models/text_emotion/baseline)")
    parser.add_argument("--min-df", type=int, default=2)
    parser.add_argument("--results-dir", default=None, help="where to write the metrics (default: docs/results)")
    parser.add_argument("--no-export", action="store_true", help="do not write files into docs/results")
    args = parser.parse_args(argv)

    df = pd.read_csv(args.data, keep_default_na=False)
    if "source" in df.columns:
        df = df[df["source"] == args.source]
    if df.empty:
        raise SystemExit(f"No rows for source '{args.source}' in {args.data}.")

    result = train_baseline(df, min_df=args.min_df)
    out = save_model(result, args.model_dir or default_model_dir(), dataset=args.source)
    print(json.dumps(result.metrics, indent=2))
    print("Saved to", out)
    if not args.no_export:
        results_csv, confusion_csv = export_results(
            MODEL_NAME, args.source, result.y_true, result.y_pred, result.labels, args.results_dir
        )
        print("Results:", results_csv, "and", confusion_csv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
