# %% [markdown]
# # Sprint 2 · BE-012 · Audio features (MFCC, pitch, energy)
#
# Needs `data/speech_emotion/manifest.csv` from `03_speech_dataset.py` and `librosa`.
# Writes the feature arrays to `data/speech_emotion/features/` (git-ignored) and two plots
# for the defense to `docs/results/`: `speech_waveform_mfcc.png` and `speech_features_example.png`.
# On Colab: upload the project, `pip install librosa soundfile`, then run the cells.

# %%
import sys
from pathlib import Path

# Make "import src" work when the script is started as `python notebooks/<name>.py`.
ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.schemas import EMOTION_LABELS
from src.speech_emotion import feature_extraction as fe

MANIFEST = ROOT / "data" / "speech_emotion" / "manifest.csv"
FEATURES_DIR = ROOT / "data" / "speech_emotion" / "features"
RESULTS = ROOT / "docs" / "results"

manifest = pd.read_csv(MANIFEST)
print(len(manifest), "files")

# %% [markdown]
# ## Plots for the defense: one clip per label (waveform and MFCC)

# %%
RESULTS.mkdir(parents=True, exist_ok=True)
examples = manifest.groupby("label").head(1).set_index("label").reindex(list(EMOTION_LABELS)).dropna(subset=["path"])
fig, axes = plt.subplots(2, len(examples), figsize=(3.2 * len(examples), 5), squeeze=False)
for column, (label, row) in enumerate(examples.iterrows()):
    samples = fe.prepare_samples(fe.load_audio(row["path"]))
    features = fe.features_from_samples(fe.load_audio(row["path"]))
    axes[0][column].plot(np.arange(samples.size) / fe.SAMPLE_RATE, samples, linewidth=0.5)
    axes[0][column].set_title(f"{label}: waveform")
    axes[0][column].set_xlabel("seconds")
    axes[1][column].imshow(features[:, : fe.N_MFCC].T, aspect="auto", origin="lower")
    axes[1][column].set_title("MFCC (40 x frames)")
fig.tight_layout()
fig.savefig(RESULTS / "speech_waveform_mfcc.png", dpi=150)

# %% [markdown]
# ## Pitch and energy of the first example

# %%
label, row = next(iter(examples.iterrows()))
features = fe.extract_features(row["path"])
fig, axes = plt.subplots(2, 1, figsize=(6, 4), sharex=True)
axes[0].plot(features[:, fe.N_MFCC])
axes[0].set_ylabel("log pitch (standardised)")
axes[1].plot(features[:, fe.N_MFCC + 1])
axes[1].set_ylabel("log energy (standardised)")
axes[1].set_xlabel("frame")
fig.suptitle(f"Example: {label}")
fig.tight_layout()
fig.savefig(RESULTS / "speech_features_example.png", dpi=150)

# %% [markdown]
# ## Save the arrays (can take a while for CREMA-D: about 7,000 files)

# %%
summary = fe.build_feature_arrays(manifest, FEATURES_DIR, EMOTION_LABELS)
print(summary)
