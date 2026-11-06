"""Tests for src/text_emotion/evaluate.py (BE-009): the files the Model Results page reads."""

import csv

import pytest

from src.text_emotion import evaluate

LABELS = ["happy", "sad", "neutral"]
Y_TRUE = ["happy", "happy", "sad", "sad", "sad", "neutral"]
Y_PRED = ["happy", "sad", "sad", "sad", "neutral", "neutral"]


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.reader(handle))


def test_evaluate_predictions_values():
    scores = evaluate.evaluate_predictions(Y_TRUE, Y_PRED, LABELS)
    assert scores["accuracy"] == pytest.approx(4 / 6)
    # per-class F1 by hand: happy P=1 R=1/2, sad P=2/3 R=2/3, neutral P=1/2 R=1 -> all 2/3
    assert scores["macro_f1"] == pytest.approx(2 / 3)


def test_confusion_rows_are_true_columns_are_predicted():
    frame = evaluate.confusion_frame(Y_TRUE, Y_PRED, LABELS)
    assert list(frame.columns) == LABELS
    assert frame.loc[0].tolist() == [1, 1, 0]  # true happy: 1 right, 1 predicted sad
    assert frame.loc[1].tolist() == [0, 2, 1]  # true sad: 2 right, 1 predicted neutral
    assert frame.loc[2].tolist() == [0, 0, 1]
    assert frame.values.sum() == len(Y_TRUE)


def test_confusion_keeps_label_with_no_true_examples():
    frame = evaluate.confusion_frame(["happy", "sad"], ["happy", "sad"], LABELS)
    assert frame.shape == (3, 3) and frame.loc[2].tolist() == [0, 0, 0]


def test_export_writes_agreed_formats(tmp_path):
    results, confusion = evaluate.export_results(
        "tfidf_logreg", "goemotions", Y_TRUE, Y_PRED, LABELS, tmp_path, today="2026-11-06"
    )
    assert results == tmp_path / "text_models.csv"
    assert confusion == tmp_path / "tfidf_logreg_confusion.csv"
    rows = read_rows(results)
    assert rows[0] == ["model", "accuracy", "macro_f1", "dataset", "date"]
    assert rows[1][0] == "tfidf_logreg" and rows[1][3:] == ["goemotions", "2026-11-06"]
    assert rows[1][1] == "0.6667"
    assert read_rows(confusion)[0] == LABELS  # header = labels, no index column
    assert read_rows(confusion)[1] == ["1", "1", "0"]


def test_export_replaces_same_model_and_keeps_others(tmp_path):
    evaluate.export_results("tfidf_logreg", "goemotions", Y_TRUE, Y_PRED, LABELS, tmp_path, today="2026-11-06")
    evaluate.export_results("distilbert", "goemotions", Y_TRUE, Y_TRUE, LABELS, tmp_path, today="2026-11-07")
    evaluate.export_results("tfidf_logreg", "goemotions", Y_TRUE, Y_TRUE, LABELS, tmp_path, today="2026-11-08")
    rows = read_rows(tmp_path / "text_models.csv")
    assert [r[0] for r in rows[1:]] == ["distilbert", "tfidf_logreg"]
    assert rows[2][1] == "1.0" and rows[2][4] == "2026-11-08"
    assert (tmp_path / "distilbert_confusion.csv").is_file()


def test_export_creates_missing_results_folder(tmp_path):
    target = tmp_path / "a" / "results"
    evaluate.export_results("tfidf_logreg", "goemotions", Y_TRUE, Y_PRED, LABELS, target)
    assert (target / "text_models.csv").is_file()


def test_default_results_dir_is_docs_results_of_this_repo():
    path = evaluate.default_results_dir()
    assert path.parts[-2:] == ("docs", "results") and path.parent.parent.joinpath("src").is_dir()
