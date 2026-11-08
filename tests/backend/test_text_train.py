"""Tests for the baseline training code (BE-007). Synthetic dummy sentences only."""

import json
import random

import joblib
import pandas as pd
import pytest

from config import settings
from src.schemas import EMOTION_LABELS
from src.text_emotion import train

CLASS_WORDS = {
    "happy": ["glad", "delighted", "wonderful", "cheerful"],
    "sad": ["sorrow", "tearful", "gloomy", "lonely"],
    "stressed": ["deadline", "anxious", "overwhelmed", "pressure"],
    "angry": ["furious", "outraged", "irritated", "hostile"],
    "neutral": ["table", "window", "schedule", "bus"],
}
FILLER = ["today", "really", "just", "so", "very", "again", "this", "week", "the", "and"]


def make_frame(per_class: int = 30, seed: int = 0, with_split: bool = False) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    for label in EMOTION_LABELS:
        for i in range(per_class):
            words = rng.sample(CLASS_WORDS[label], 2) + rng.sample(FILLER, 3)
            rng.shuffle(words)
            split = "test" if i % 5 == 0 else "train"
            rows.append((" ".join(words), label, split, "goemotions"))
    df = pd.DataFrame(rows, columns=["text", "label", "split", "source"])
    return df if with_split else df.drop(columns=["split"])


def test_train_baseline_learns_separable_classes():
    result = train.train_baseline(make_frame(), min_df=1)
    assert result.metrics["accuracy"] > 0.9
    assert result.metrics["macro_f1"] > 0.9
    assert result.labels == list(EMOTION_LABELS)
    assert len(result.y_true) == len(result.y_pred) == result.metrics["n_test"]
    assert result.metrics["n_train"] + result.metrics["n_test"] == 150


def test_stratified_split_keeps_every_class_in_both_parts():
    tr, te = train.split_data(make_frame())
    assert set(tr["label"]) == set(te["label"]) == set(EMOTION_LABELS)
    assert abs(len(te) - 30) <= 2


def test_official_split_column_is_used_when_present():
    df = make_frame(with_split=True)
    tr, te = train.split_data(df)
    assert set(tr["split"]) == {"train"} and set(te["split"]) == {"test"}
    assert len(tr) == 120 and len(te) == 30


def test_training_is_reproducible():
    a = train.train_baseline(make_frame(), min_df=1)
    b = train.train_baseline(make_frame(), min_df=1)
    assert a.y_pred == b.y_pred and a.metrics == b.metrics


def test_unknown_label_is_rejected():
    df = make_frame()
    df.loc[0, "label"] = "depressed"
    with pytest.raises(ValueError):
        train.train_baseline(df, min_df=1)


def test_save_model_writes_loadable_files(tmp_path):
    result = train.train_baseline(make_frame(), min_df=1)
    out = train.save_model(result, tmp_path / "baseline", dataset="goemotions")
    assert (out / "model.joblib").is_file() and (out / "metadata.json").is_file()
    meta = json.loads((out / "metadata.json").read_text(encoding="utf-8"))
    assert meta["model"] == train.MODEL_NAME and meta["dataset"] == "goemotions"
    assert meta["labels"] == list(EMOTION_LABELS)
    assert meta["label_mapping"]["sadness"] == "sad"
    assert 0 <= meta["macro_f1"] <= 1
    loaded = joblib.load(out / "model.joblib")
    assert loaded.predict(["glad delighted today"]).tolist() == ["happy"]


def test_cli_trains_from_prepared_csv(tmp_path, capsys):
    csv = tmp_path / "prepared.csv"
    make_frame(with_split=True).to_csv(csv, index=False)
    code = train.main(
        ["--data", str(csv), "--model-dir", str(tmp_path / "m"), "--results-dir", str(tmp_path / "res"), "--min-df", "1"]
    )
    assert code == 0
    assert (tmp_path / "m" / "model.joblib").is_file()
    assert (tmp_path / "res" / "text_models.csv").is_file()
    assert (tmp_path / "res" / "tfidf_logreg_confusion.csv").is_file()
    assert '"accuracy"' in capsys.readouterr().out


def test_cli_no_export_writes_no_results(tmp_path):
    csv = tmp_path / "prepared.csv"
    make_frame(with_split=True).to_csv(csv, index=False)
    train.main(
        ["--data", str(csv), "--model-dir", str(tmp_path / "m"), "--results-dir", str(tmp_path / "res"),
         "--min-df", "1", "--no-export"]
    )  # fmt: skip
    assert not (tmp_path / "res").exists()


def test_default_model_dir_follows_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path)
    assert train.default_model_dir() == tmp_path / "text_emotion" / "baseline"
