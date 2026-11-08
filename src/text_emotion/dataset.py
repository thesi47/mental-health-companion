"""Load the raw text-emotion datasets and map them onto the project labels (BE-005).

Used by the EDA script and by training. Datasets are never committed: they live in
``data/`` (git-ignored). No Streamlit code here.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.schemas import EMOTION_LABELS
from src.text_emotion.labels import goemotions_names, map_dair, map_goemotions

PREPARED_COLUMNS = ["text", "label", "split", "source"]


@dataclass
class MappingReport:
    """What happened to the examples of one source while mapping (kept for the results log)."""

    source: str
    total: int = 0
    kept: int = 0
    dropped_multi_label: int = 0
    dropped_unmapped: int = 0
    dropped_labels: dict = field(default_factory=dict)  # original label -> count dropped

    def as_dict(self) -> dict:
        return {
            "source": self.source,
            "total": self.total,
            "kept": self.kept,
            "dropped_multi_label": self.dropped_multi_label,
            "dropped_unmapped": self.dropped_unmapped,
            "dropped_labels": dict(sorted(self.dropped_labels.items())),
        }


def read_goemotions_tsv(path: str | Path) -> pd.DataFrame:
    """Read one official GoEmotions file (``train.tsv``, ``dev.tsv`` or ``test.tsv``).

    The files have no header: text, comma-separated label ids, comment id.
    """
    return pd.read_csv(
        path,
        sep="\t",
        header=None,
        names=["text", "label_ids", "comment_id"],
        dtype=str,
        keep_default_na=False,
        quoting=3,  # csv.QUOTE_NONE: the files are not quoted
    )


def prepare_goemotions(df: pd.DataFrame, split: str) -> tuple[pd.DataFrame, MappingReport]:
    """Map a GoEmotions frame (columns ``text``, ``label_ids``) to project labels."""
    report = MappingReport(source="goemotions")
    dropped = Counter()
    rows = []
    for text, label_ids in zip(df["text"], df["label_ids"]):
        report.total += 1
        ids = [int(part) for part in str(label_ids).split(",") if part.strip()]
        names = goemotions_names(ids)
        label = map_goemotions(names)
        if label is not None:
            rows.append((text, label, split, "goemotions"))
            report.kept += 1
        elif len(names) != 1:
            report.dropped_multi_label += 1
        else:
            report.dropped_unmapped += 1
            dropped[names[0]] += 1
    report.dropped_labels = dict(dropped)
    return pd.DataFrame(rows, columns=PREPARED_COLUMNS), report


def prepare_dair(df: pd.DataFrame, split: str) -> tuple[pd.DataFrame, MappingReport]:
    """Map a dair-ai/emotion frame (columns ``text``, ``label`` as name or id)."""
    report = MappingReport(source="dair-ai/emotion")
    dropped = Counter()
    rows = []
    for text, raw in zip(df["text"], df["label"]):
        report.total += 1
        key = int(raw) if str(raw).strip().lstrip("-").isdigit() else str(raw).strip()
        label = map_dair(key)
        if label is not None:
            rows.append((text, label, split, "dair-ai/emotion"))
            report.kept += 1
        else:
            report.dropped_unmapped += 1
            dropped[str(key)] += 1
    report.dropped_labels = dict(dropped)
    return pd.DataFrame(rows, columns=PREPARED_COLUMNS), report


def class_distribution(df: pd.DataFrame) -> pd.Series:
    """Examples per project label, in ``EMOTION_LABELS`` order (missing labels count 0)."""
    return df["label"].value_counts().reindex(list(EMOTION_LABELS), fill_value=0)


def imbalance_ratio(counts: pd.Series) -> float:
    """Largest class size divided by the smallest non-empty class size (1.0 = balanced)."""
    non_empty = counts[counts > 0]
    if non_empty.empty:
        return 1.0
    return float(non_empty.max() / non_empty.min())
