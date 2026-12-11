"""Final results log (BE-031): one table of every model for the report and the defense.

Reads the per-task files that training already writes (``text_models.csv``,
``speech_models.csv``; the Model Results page reads those two, so they are left as they are) and
writes ``docs/results/all_models.csv`` with extra columns: task, split, test size and model link.

    python -m src.utils.results_log

Only facts already in the decision log are written here. The model link is a Drive or download
link that only the team knows, so it stays empty until it is filled in by hand in ``MODEL_LINKS``
(or in the CSV). No Streamlit code, no heavy imports.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from config import settings

RESULTS_DIR = Path(settings.BASE_DIR) / "docs" / "results"
OUTPUT_FILE = "all_models.csv"
COLUMNS = ["task", "model", "accuracy", "macro_f1", "dataset", "split", "test_examples", "date", "model_link", "notes"]

# What the decision log says about each model (decisions of 2026-11-07, 11-08 and 11-26 / 11-27).
TEXT_SPLIT = "GoEmotions official test split"
SPEECH_SPLIT = "speaker-independent test split (15% of speakers)"
DETAILS = {
    "tfidf_logreg": ("text", TEXT_SPLIT, "3037", "baseline; TF-IDF 1-2 grams with class-weighted Logistic Regression"),
    "distilbert": ("text", TEXT_SPLIT, "3037", "distilbert-base-uncased, 3 epochs, trained on Colab"),
    "speech_cnn": ("speech", SPEECH_SPLIT, "1354", "round 1, no augmentation; acted speech, not real microphone audio"),
    "speech_cnn_augmented": ("speech", SPEECH_SPLIT, "1354", "round 2, augmentation; the model used by the app; acted speech"),
}
# Fill in the real links here once the models are shared (never invent one).
MODEL_LINKS: dict[str, str] = {}

SOURCES = ("text_models.csv", "speech_models.csv")


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_table(results_dir: Path | str | None = None) -> list[dict]:
    """Rows for every model found in the per-task files, text models first."""
    folder = Path(results_dir) if results_dir is not None else RESULTS_DIR
    table = []
    for filename in SOURCES:
        for row in _read(folder / filename):
            name = (row.get("model") or "").strip()
            task, split, size, notes = DETAILS.get(name, ("", "", "", "not described yet: add it to DETAILS"))
            table.append(
                {
                    "task": task or ("text" if filename.startswith("text") else "speech"),
                    "model": name,
                    "accuracy": row.get("accuracy", ""),
                    "macro_f1": row.get("macro_f1", ""),
                    "dataset": row.get("dataset", ""),
                    "split": split,
                    "test_examples": size,
                    "date": row.get("date", ""),
                    "model_link": MODEL_LINKS.get(name, ""),
                    "notes": notes,
                }
            )
    return table


def missing_details(table: list[dict]) -> list[str]:
    """What is still empty in the table (reported by the script and checked by the tests)."""
    problems = []
    for row in table:
        for column in COLUMNS:
            if column not in ("model_link", "notes") and not str(row.get(column, "")).strip():
                problems.append(f"{row['model']}: {column} is empty")
    return problems


def write_table(results_dir: Path | str | None = None) -> Path:
    folder = Path(results_dir) if results_dir is not None else RESULTS_DIR
    table = build_table(folder)
    target = folder / OUTPUT_FILE
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(table)
    return target


def main() -> int:
    table = build_table()
    if not table:
        print("No results found in docs/results/. Run the training notebooks first.")
        return 1
    path = write_table()
    print(f"Wrote {len(table)} models to {path}")
    for row in table:
        print(f"  {row['task']:6} {row['model']:22} accuracy {row['accuracy']}  macro-F1 {row['macro_f1']}")
    for problem in missing_details(table):
        print(f"  still empty: {problem}")
    empty_links = [row["model"] for row in table if not row["model_link"]]
    if empty_links:
        print(f"  model_link is empty for: {', '.join(empty_links)} (add the shared links by hand)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
