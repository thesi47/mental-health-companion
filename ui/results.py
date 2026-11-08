"""Loading helpers for the Model Results page (FE-008). Never raises on bad/missing files."""
from pathlib import Path

import pandas as pd

DEFAULT_RESULTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "results"
TABLE_COLUMNS = ["model", "accuracy", "macro_f1", "dataset", "date"]  # decision 9


def load_model_table(filename: str, folder=None):
    """Return a DataFrame with the expected columns, or None if missing/malformed."""
    path = Path(folder or DEFAULT_RESULTS_DIR) / filename
    try:
        df = pd.read_csv(path)
    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):
        return None
    if df.empty or not {"model", "accuracy", "macro_f1"}.issubset(df.columns):
        return None
    for col in ("accuracy", "macro_f1"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["accuracy", "macro_f1"])
    return df if not df.empty else None


def load_confusions(folder=None) -> dict:
    """Return {model_name: DataFrame(rows=true, columns=predicted)} for <model>_confusion.csv."""
    out = {}
    base = Path(folder or DEFAULT_RESULTS_DIR)
    if not base.is_dir():
        return out
    for path in sorted(base.glob("*_confusion.csv")):
        try:
            df = pd.read_csv(path, index_col=0)
            df = df.apply(pd.to_numeric)
        except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):
            continue
        if not df.empty:
            out[path.name[: -len("_confusion.csv")]] = df
    return out
