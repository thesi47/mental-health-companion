"""The committed speech results keep the format the Model Results page reads (decision 9).

The files are produced by the Colab run (BE-014) and committed by the backend developer; the
tests skip while they are absent. Confusion files are also covered by ``test_text_results_files.py``.
"""

import csv
from pathlib import Path

import pytest

from src.schemas import EMOTION_LABELS

RESULTS = Path(__file__).resolve().parents[2] / "docs" / "results"
TABLE = RESULTS / "speech_models.csv"

pytestmark = pytest.mark.skipif(not TABLE.exists(), reason="speech results not committed yet")


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return [row for row in csv.reader(handle) if row]


def test_speech_models_table_format():
    rows = read_rows(TABLE)
    assert rows[0] == ["model", "accuracy", "macro_f1", "dataset", "date"]
    names = [row[0] for row in rows[1:]]
    assert names and len(names) == len(set(names)), "one row per model"
    for row in rows[1:]:
        assert len(row) == 5 and row[3] and len(row[4]) == 10
        assert 0.0 <= float(row[1]) <= 1.0 and 0.0 <= float(row[2]) <= 1.0


def test_every_speech_model_has_a_confusion_file_that_matches_its_accuracy():
    for model, accuracy, *_ in read_rows(TABLE)[1:]:
        rows = read_rows(RESULTS / f"{model}_confusion.csv")
        assert rows[0] == list(EMOTION_LABELS) or set(rows[0]) <= set(EMOTION_LABELS)
        matrix = [[int(cell) for cell in row] for row in rows[1:]]
        total = sum(map(sum, matrix))
        correct = sum(matrix[i][i] for i in range(len(matrix)))
        assert correct / total == pytest.approx(float(accuracy), abs=0.00006)


def test_per_class_files_list_every_label():
    for model, *_ in read_rows(TABLE)[1:]:
        path = RESULTS / f"{model}_per_class.csv"
        if not path.exists():
            continue
        rows = read_rows(path)
        assert rows[0] == ["label", "precision", "recall", "f1", "support"]
        assert [r[0] for r in rows[1:]] == list(EMOTION_LABELS)
