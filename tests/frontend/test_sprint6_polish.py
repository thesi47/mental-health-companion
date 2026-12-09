"""Sprint 6 polish checks (FE-025): final wording on the home page, the Model Results page theme,
readable chart numbers, and friendly empty states. Dummy data only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from src.schemas import MoodSummary  # noqa: E402
from ui import charts  # noqa: E402

HOME = str(ROOT / "app.py")
MODEL_PAGE = str(ROOT / "pages" / "4_Model_Results.py")


def md(at: AppTest) -> str:
    return "\n".join(str(m.value) for m in at.markdown)


# ---------------------------------------------------------------- home page
def test_home_page_has_no_leftover_skeleton_text():
    at = AppTest.from_file(HOME, default_timeout=30).run()
    assert not at.exception
    everything = md(at) + " ".join(c.value for c in at.caption)
    assert "skeleton" not in everything.lower()
    assert "placeholder" not in everything.lower()


# ---------------------------------------------------------------- Model Results page
def test_model_results_page_uses_the_shared_theme_and_disclaimer():
    at = AppTest.from_file(MODEL_PAGE, default_timeout=30).run()
    assert not at.exception
    html = md(at)
    assert "<style>" in html  # the theme from assets/style.css is loaded, like on every page
    assert 'class="disclaimer"' in html


def test_model_results_without_files_shows_a_friendly_message(monkeypatch):
    import ui.results as results

    monkeypatch.setattr(results, "load_model_table", lambda *a, **k: None)
    monkeypatch.setattr(results, "load_confusions", lambda *a, **k: {})
    at = AppTest.from_file(MODEL_PAGE, default_timeout=30).run()
    assert not at.exception
    assert any("not available yet" in i.value for i in at.info)


def test_model_results_with_an_unusable_matrix_does_not_crash(monkeypatch):
    import ui.results as results

    monkeypatch.setattr(results, "load_model_table", lambda *a, **k: None)
    monkeypatch.setattr(results, "load_confusions", lambda *a, **k: {"broken": pd.DataFrame()})
    at = AppTest.from_file(MODEL_PAGE, default_timeout=30).run()
    assert not at.exception
    assert any("could not be drawn" in i.value for i in at.info)


# ---------------------------------------------------------------- confusion matrix chart
def _matrix(values):
    labels = ["happy", "sad", "angry"]
    return pd.DataFrame(values, index=labels, columns=labels).rename_axis("true")


def test_confusion_frame_is_long_and_skips_bad_cells():
    frame = charts.confusion_frame(_matrix([[8, 1, 1], [2, 7, 1], [1, 2, "x"]]))
    assert list(frame.columns) == ["true", "predicted", "count"]
    assert len(frame) == 8  # nine cells, one is not a number


@pytest.mark.parametrize("junk", [None, "text", 5, pd.DataFrame()])
def test_confusion_chart_is_none_for_unusable_input(junk):
    assert charts.confusion_chart(junk) is None


def test_confusion_numbers_turn_white_on_dark_cells_and_black_on_light_ones():
    spec = json.dumps(charts.confusion_chart(_matrix([[8, 1, 1], [2, 7, 1], [1, 2, 7]])).to_dict())
    assert '"white"' in spec and '"black"' in spec
    assert '"test": "(datum.count > 4.0)"' in spec  # the middle of the range (largest count is 8)


# ---------------------------------------------------------------- emotion bars on a dark page
def test_emotion_bars_have_an_outline_so_dark_bars_stay_visible(monkeypatch):
    seen = {}
    monkeypatch.setattr(st, "altair_chart", lambda chart, **kw: seen.setdefault("chart", chart))
    summary = MoodSummary(["2026-01-01"], [0.3], {"sad": 5, "angry": 3, "happy": 9})
    assert charts.emotion_distribution_chart(summary) is True
    mark = seen["chart"].to_dict()["mark"]
    assert mark.get("stroke") and mark.get("strokeWidth", 0) >= 1
