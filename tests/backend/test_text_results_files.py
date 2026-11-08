"""The committed files in docs/results/ keep the format the Model Results page reads (decision 9)."""

import csv
from pathlib import Path

import pytest

from src.schemas import EMOTION_LABELS

RESULTS = Path(__file__).resolve().parents[2] / "docs" / "results"


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return [row for row in csv.reader(handle) if row]


@pytest.mark.skipif(not (RESULTS / "text_models.csv").exists(), reason="no results exported yet")
def test_text_models_table_format():
    rows = read_rows(RESULTS / "text_models.csv")
    assert rows[0] == ["model", "accuracy", "macro_f1", "dataset", "date"]
    names = [row[0] for row in rows[1:]]
    assert len(names) == len(set(names)), "one row per model"
    for row in rows[1:]:
        assert len(row) == 5
        assert 0.0 <= float(row[1]) <= 1.0 and 0.0 <= float(row[2]) <= 1.0
        assert row[3] and len(row[4]) == 10  # dataset name, ISO date


@pytest.mark.parametrize("path", sorted(RESULTS.glob("*_confusion.csv")), ids=lambda p: p.name)
def test_confusion_files_are_square_with_label_header(path):
    rows = read_rows(path)
    header, body = rows[0], rows[1:]
    assert set(header) <= set(EMOTION_LABELS) and len(header) == len(set(header))
    assert len(body) == len(header), "one row per true label, in header order"
    assert all(len(row) == len(header) and all(cell.isdigit() for cell in row) for row in body)


@pytest.mark.skipif(not (RESULTS / "text_models.csv").exists(), reason="no results exported yet")
def test_every_model_in_the_table_has_a_matching_confusion_file_and_accuracy():
    rows = read_rows(RESULTS / "text_models.csv")[1:]
    for model, accuracy, *_ in rows:
        matrix = [[int(cell) for cell in row] for row in read_rows(RESULTS / f"{model}_confusion.csv")[1:]]
        total = sum(map(sum, matrix))
        correct = sum(matrix[i][i] for i in range(len(matrix)))
        assert correct / total == pytest.approx(float(accuracy), abs=0.00006)
