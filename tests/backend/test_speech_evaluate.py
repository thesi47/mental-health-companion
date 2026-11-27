"""Tests for src/speech_emotion/evaluate.py (BE-014): same file formats as the text results."""

import csv

import numpy as np
import pytest

from src.schemas import EMOTION_LABELS
from src.speech_emotion import evaluate, feature_extraction as fe, train
from src.text_emotion import evaluate as text_evaluate

LABELS = ["happy", "sad", "neutral"]
Y_TRUE = ["happy", "happy", "sad", "sad", "sad", "neutral"]
Y_PRED = ["happy", "sad", "sad", "sad", "neutral", "neutral"]


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.reader(handle))


def test_text_export_default_file_is_unchanged(tmp_path):
    results, _ = text_evaluate.export_results("m", "d", Y_TRUE, Y_PRED, LABELS, tmp_path)
    assert results.name == "text_models.csv"


def test_export_writes_speech_table_confusion_and_per_class(tmp_path):
    out = evaluate.export_speech_results(Y_TRUE, Y_PRED, LABELS, tmp_path, today="2026-11-26")
    assert out["results"].name == "speech_models.csv" and out["confusion"].name == "speech_cnn_confusion.csv"
    rows = read_rows(out["results"])
    assert rows[0] == ["model", "accuracy", "macro_f1", "dataset", "date"]
    assert rows[1] == ["speech_cnn", "0.6667", "0.6667", "ravdess+tess+crema_d", "2026-11-26"]
    assert read_rows(out["confusion"])[0] == LABELS
    per_class = read_rows(out["per_class"])
    assert per_class[0] == ["label", "precision", "recall", "f1", "support"]
    assert per_class[1][0] == "happy" and per_class[1][4] == "2"
    assert not (tmp_path / "text_models.csv").exists()


def test_running_again_replaces_the_row(tmp_path):
    evaluate.export_speech_results(Y_TRUE, Y_PRED, LABELS, tmp_path)
    evaluate.export_speech_results(Y_TRUE, Y_TRUE, LABELS, tmp_path)
    rows = read_rows(tmp_path / "speech_models.csv")
    assert len(rows) == 2 and rows[1][1] == "1.0"


def test_per_class_report_handles_label_without_examples():
    report = evaluate.per_class_report(["happy", "sad"], ["happy", "sad"], LABELS)
    assert report.loc[report["label"] == "neutral", ["precision", "recall", "f1", "support"]].values.tolist() == [[0, 0, 0, 0]]


def test_evaluate_saved_model_end_to_end_on_dummy_data(tmp_path):
    pytest.importorskip("tensorflow")
    features = tmp_path / "features"
    features.mkdir()
    rng = np.random.default_rng(1)
    for split, n in (("train", 30), ("validation", 10), ("test", 10)):
        y = np.arange(n) % len(EMOTION_LABELS)
        np.save(features / f"X_{split}.npy", rng.normal(size=(n, fe.N_FRAMES, fe.N_FEATURES)).astype("float32"))
        np.save(features / f"y_{split}.npy", y)
    train.train_model(features, tmp_path / "model", epochs=1, batch_size=16)
    out = evaluate.evaluate_saved_model(tmp_path / "model", features, tmp_path / "results")
    assert 0.0 <= out["accuracy"] <= 1.0
    matrix = [[int(c) for c in row] for row in read_rows(out["confusion"])[1:]]
    assert sum(map(sum, matrix)) == 10 and len(matrix) == len(EMOTION_LABELS)


def test_evaluate_saved_model_rejects_an_empty_split(tmp_path):
    pytest.importorskip("tensorflow")
    features = tmp_path / "features"
    features.mkdir()
    rng = np.random.default_rng(2)
    for split, n in (("train", 20), ("validation", 10), ("test", 0)):
        np.save(features / f"X_{split}.npy", rng.normal(size=(n, fe.N_FRAMES, fe.N_FEATURES)).astype("float32"))
        np.save(features / f"y_{split}.npy", np.arange(n) % len(EMOTION_LABELS))
    train.train_model(features, tmp_path / "model", epochs=1)
    with pytest.raises(ValueError):
        evaluate.evaluate_saved_model(tmp_path / "model", features, tmp_path / "results")


def test_two_runs_can_sit_side_by_side_in_the_results_table(tmp_path):
    evaluate.export_speech_results(Y_TRUE, Y_PRED, LABELS, tmp_path, model="speech_cnn", today="2026-11-27")
    evaluate.export_speech_results(Y_TRUE, Y_TRUE, LABELS, tmp_path, model="speech_cnn_augmented", today="2026-11-27")
    rows = read_rows(tmp_path / "speech_models.csv")
    assert [r[0] for r in rows[1:]] == ["speech_cnn", "speech_cnn_augmented"]
    assert (tmp_path / "speech_cnn_augmented_confusion.csv").is_file()
    assert (tmp_path / "speech_cnn_per_class.csv").is_file()


def test_evaluate_saved_model_uses_the_given_model_name(tmp_path):
    pytest.importorskip("tensorflow")
    features = tmp_path / "features"
    features.mkdir()
    rng = np.random.default_rng(5)
    for split, n in (("train", 30), ("validation", 10), ("test", 10)):
        np.save(features / f"X_{split}.npy", rng.normal(size=(n, fe.N_FRAMES, fe.N_FEATURES)).astype("float32"))
        np.save(features / f"y_{split}.npy", np.arange(n) % len(EMOTION_LABELS))
    train.train_model(features, tmp_path / "model", epochs=1, batch_size=16)
    out = evaluate.evaluate_saved_model(tmp_path / "model", features, tmp_path / "results", model_name="speech_cnn_augmented")
    assert out["confusion"].name == "speech_cnn_augmented_confusion.csv"
    assert read_rows(out["results"])[1][0] == "speech_cnn_augmented"
