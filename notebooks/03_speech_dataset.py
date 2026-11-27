# %% [markdown]
# # Sprint 2 · BE-011 · Speech datasets and label mapping
#
# Run this after downloading the datasets into `data/speech/` (git-ignored):
#
# | Folder | Dataset | Where to get it |
# |--------|---------|-----------------|
# | `data/speech/ravdess/` | RAVDESS, speech part (`Audio_Speech_Actors_01-24`) | Zenodo, record 1188976 (CC BY-NC-SA 4.0) |
# | `data/speech/tess/` | TESS (Toronto emotional speech set) | University of Toronto / Scholars Portal (CC BY-NC-ND 4.0) |
# | `data/speech/crema_d/` | CREMA-D (`AudioWAV`) | github.com/CheyneyComputerScience/CREMA-D (ODbL 1.0) |
#
# It writes `data/speech_emotion/manifest.csv` (git-ignored) and
# `docs/results/speech_class_distribution.png` for the defense.

# %%
import sys
from pathlib import Path

# Make "import src" work when the script is started as `python notebooks/<name>.py`.
ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.schemas import EMOTION_LABELS
from src.speech_emotion import dataset as ds

SPEECH_DIR = ROOT / "data" / "speech"
OUT_CSV = ROOT / "data" / "speech_emotion" / "manifest.csv"
OUT_PNG = ROOT / "docs" / "results" / "speech_class_distribution.png"

# %%
roots = {name: SPEECH_DIR / name for name in ds.DATASETS if (SPEECH_DIR / name).is_dir()}
missing = [name for name in ds.DATASETS if name not in roots]
print("Found:", sorted(roots), "| missing:", missing)
manifest, reports = ds.build_manifest(roots)
for report in reports:
    print(report.as_dict())

# %%
OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
manifest.to_csv(OUT_CSV, index=False)
print(len(manifest), "files,", manifest["speaker"].nunique(), "speakers ->", OUT_CSV)
print(manifest.groupby(["split", "label"]).size().unstack(fill_value=0).reindex(columns=list(EMOTION_LABELS)))

# %%
counts = ds.class_counts(manifest)
imbalance = max(counts.values()) / max(1, min(v for v in counts.values() if v) if any(counts.values()) else 1)
print("Class sizes:", counts, "| largest / smallest:", round(imbalance, 1))

fig, ax = plt.subplots(figsize=(6, 3.5))
ax.bar(list(counts), list(counts.values()))
ax.set_title("Speech clips per project label (all datasets)")
ax.set_ylabel("clips")
fig.tight_layout()
OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_PNG, dpi=150)
print("saved", OUT_PNG)
