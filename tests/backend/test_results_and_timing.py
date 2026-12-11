"""Final results log (BE-031) and the timing script (BE-029)."""

import csv
import importlib.util
import shutil
from pathlib import Path

import pytest

from config import settings
from src import services
from src.database import interim_history
from src.utils import results_log

ROOT = Path(__file__).resolve().parents[2]


def test_the_committed_results_table_is_complete():
    table = results_log.build_table()
    assert {row["model"] for row in table} >= {"tfidf_logreg", "distilbert", "speech_cnn", "speech_cnn_augmented"}
    assert results_log.missing_details(table) == []
    for row in table:
        assert 0.0 <= float(row["accuracy"]) <= 1.0 and 0.0 <= float(row["macro_f1"]) <= 1.0


def test_the_results_file_in_the_repo_matches_the_per_task_files():
    path = ROOT / "docs" / "results" / results_log.OUTPUT_FILE
    with path.open(newline="", encoding="utf-8") as handle:
        committed = list(csv.DictReader(handle))
    assert committed == results_log.build_table(), "run: python -m src.utils.results_log"
    assert list(committed[0]) == results_log.COLUMNS


def test_the_per_task_files_are_not_changed_by_the_log(tmp_path):
    for name in results_log.SOURCES:
        shutil.copy(ROOT / "docs" / "results" / name, tmp_path / name)
    before = {name: (tmp_path / name).read_bytes() for name in results_log.SOURCES}
    results_log.write_table(tmp_path)
    assert {name: (tmp_path / name).read_bytes() for name in results_log.SOURCES} == before
    assert (tmp_path / results_log.OUTPUT_FILE).exists()


def test_a_new_model_row_is_included_and_flagged_as_not_described(tmp_path):
    (tmp_path / "text_models.csv").write_text("model,accuracy,macro_f1,dataset,date\nnew_net,0.9,0.8,goemotions,2026-12-01\n")
    table = results_log.build_table(tmp_path)
    assert [r["model"] for r in table] == ["new_net"]
    assert any("split" in p for p in results_log.missing_details(table))


def test_missing_result_files_give_an_empty_table(tmp_path):
    assert results_log.build_table(tmp_path) == []


def test_the_log_never_invents_a_model_link():
    assert all(row["model_link"] == results_log.MODEL_LINKS.get(row["model"], "") for row in results_log.build_table())


@pytest.fixture
def timing():
    spec = importlib.util.spec_from_file_location("timing_check", ROOT / "notebooks" / "09_timing_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    interim_history.reset_all()
    yield module
    interim_history.reset_all()


def test_the_timing_script_measures_first_and_later_calls(timing):
    result = timing.measure(services, "timing-test-user", calls=3)
    assert result["calls"] == 3 and result["first"] >= 0 and result["slowest"] >= result["median"] >= 0


def test_the_timing_script_main_cleans_up_and_reports(timing, capsys):
    assert timing.main() == 0
    assert "first call" in capsys.readouterr().out
    assert interim_history.records("timing-test-user") == []
    assert all(getattr(settings, n) for n in ("MOCK_TEXT", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB"))


def test_the_timing_script_reports_a_missing_model(timing, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(settings, "MOCK_TEXT", False)
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path / "none")
    assert timing.main() == 1
    assert "Could not run" in capsys.readouterr().out
