from pathlib import Path

from ui.results import load_confusions, load_model_table

FIX = Path(__file__).parent / "fixtures"


def test_table_loads():
    df = load_model_table("text_models.csv", FIX)
    assert df is not None and len(df) == 2


def test_missing_table_is_none(tmp_path):
    assert load_model_table("text_models.csv", tmp_path) is None


def test_malformed_table_is_none(tmp_path):
    (tmp_path / "text_models.csv").write_text("foo,bar\n1,2\n")
    assert load_model_table("text_models.csv", tmp_path) is None


def test_confusions_load_and_missing_folder():
    cms = load_confusions(FIX)
    assert "distilbert" in cms and cms["distilbert"].shape == (3, 3)
    assert load_confusions(FIX / "nope") == {}
