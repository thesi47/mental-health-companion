# %% [markdown]
# # BE-005 · Text dataset and EDA
#
# Maps GoEmotions (main) and, if present, dair-ai/emotion (quick baseline) onto the
# project labels, prints what was dropped, plots the class distribution and writes
# `data/text_emotion/prepared.csv` (git-ignored) for training.
#
# Open it in Jupyter / VS Code / Colab (`# %%` cells) or run `python notebooks/01_text_eda.py`.
#
# Expected files (download them yourself; datasets are never committed):
# - `data/goemotions/train.tsv`, `dev.tsv`, `test.tsv`  (official GoEmotions files, no header)
# - optional: `data/dair_emotion/train.csv`, `validation.csv`, `test.csv` with columns `text,label`
#
# Override the folders with the environment variables `GOEMOTIONS_DIR`, `DAIR_DIR`,
# `PREPARED_DIR` and `RESULTS_DIR` if your files are somewhere else.

# %%
import json
import os
import sys
from pathlib import Path

try:
    ROOT = Path(__file__).resolve().parents[1]
except NameError:  # inside a notebook: assume it was started from the project root
    ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")  # no window: the chart is saved to a file
import matplotlib.pyplot as plt
import pandas as pd

from src.schemas import EMOTION_LABELS
from src.text_emotion.dataset import (
    PREPARED_COLUMNS,
    class_distribution,
    imbalance_ratio,
    prepare_dair,
    prepare_goemotions,
    read_goemotions_tsv,
)

GOEMOTIONS_DIR = Path(os.environ.get("GOEMOTIONS_DIR", ROOT / "data" / "goemotions"))
DAIR_DIR = Path(os.environ.get("DAIR_DIR", ROOT / "data" / "dair_emotion"))
PREPARED_DIR = Path(os.environ.get("PREPARED_DIR", ROOT / "data" / "text_emotion"))
RESULTS_DIR = Path(os.environ.get("RESULTS_DIR", ROOT / "docs" / "results"))

# %% [markdown]
# ## 1. Load and map GoEmotions

# %%
frames, reports = [], []
for split_file, split in (("train.tsv", "train"), ("dev.tsv", "validation"), ("test.tsv", "test")):
    path = GOEMOTIONS_DIR / split_file
    if not path.exists():
        raise SystemExit(f"Missing {path}. Download the GoEmotions files into {GOEMOTIONS_DIR} first.")
    df, report = prepare_goemotions(read_goemotions_tsv(path), split)
    frames.append(df)
    reports.append(report)

# %% [markdown]
# ## 2. Optional: dair-ai/emotion (baseline only, it has no `neutral`)

# %%
for split_file, split in (("train.csv", "train"), ("validation.csv", "validation"), ("test.csv", "test")):
    path = DAIR_DIR / split_file
    if path.exists():
        df, report = prepare_dair(pd.read_csv(path), split)
        frames.append(df)
        reports.append(report)

prepared = pd.concat(frames, ignore_index=True)[PREPARED_COLUMNS]
for report in reports:
    print(json.dumps(report.as_dict(), indent=2))

# %% [markdown]
# ## 3. Class distribution and imbalance (GoEmotions only, the main training set)

# %%
main = prepared[prepared["source"] == "goemotions"]
counts = class_distribution(main)
print(counts.to_string())
print(f"Imbalance (largest / smallest class): {imbalance_ratio(counts):.1f}")
print("Per split:")
print(pd.crosstab(main["split"], main["label"]).reindex(columns=list(EMOTION_LABELS), fill_value=0))

lengths = main["text"].str.split().str.len()
print(f"Words per example: mean {lengths.mean():.1f}, 95th percentile {lengths.quantile(0.95):.0f}, max {lengths.max()}")

# %%
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
fig, ax = plt.subplots(figsize=(6, 3.5))
counts.plot.bar(ax=ax, color="#4c78a8")
ax.set_title("GoEmotions mapped to project labels: examples per class")
ax.set_xlabel("")
ax.set_ylabel("examples")
fig.tight_layout()
fig.savefig(RESULTS_DIR / "text_class_distribution.png", dpi=150)
print("Saved", RESULTS_DIR / "text_class_distribution.png")

# %% [markdown]
# ## 4. Save the prepared data for training (git-ignored)

# %%
PREPARED_DIR.mkdir(parents=True, exist_ok=True)
prepared.to_csv(PREPARED_DIR / "prepared.csv", index=False)
(PREPARED_DIR / "mapping_report.json").write_text(
    json.dumps([r.as_dict() for r in reports], indent=2), encoding="utf-8"
)
print("Saved", PREPARED_DIR / "prepared.csv", f"({len(prepared)} rows)")
