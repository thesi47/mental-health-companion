# %% [markdown]
# # Sprint 2 · BE-013 and BE-014 · Train and evaluate the speech emotion model (Colab)
#
# Steps on Google Colab (a GPU is not needed, the model is small):
# 1. Upload or clone the project; `%cd` into it.
# 2. `!pip install -q librosa soundfile tensorflow scikit-learn pandas matplotlib`
# 3. Put the three datasets in `data/speech/` (see `03_speech_dataset.py`), then run
#    `03_speech_dataset.py` and `04_speech_features.py` first (manifest + feature arrays).
# 4. Run the cells below. Download `models/speech_emotion/` and put it on Drive; add the link to
#    `models/README.md`. The model is NOT committed to Git.
# 5. Commit the three result files in `docs/results/` (small CSVs).

# %%
import sys
from pathlib import Path

# Make "import src" work when the script is started as `python notebooks/<name>.py`.
ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))

from src.speech_emotion import evaluate, train

FEATURES = ROOT / "data" / "speech_emotion" / "features"
MODEL_DIR = ROOT / "models" / "speech_emotion"

# %% [markdown]
# ## Train (BE-013)
# Defaults since round 2: feature augmentation (time shift, time and MFCC masks, light noise),
# softer class weights (power 0.5), learning rate 5e-4 that halves when the validation loss
# stalls, at most 60 epochs with early stopping (best epoch kept). Round 1 (no augmentation,
# fully balanced weights, learning rate 1e-3) gave accuracy 0.4778 and macro-F1 0.4646; see
# `docs/shared/decisions.md`. To reproduce round 1:
# `train.train_model(FEATURES, MODEL_DIR, epochs=40, patience=8, augment=False, weight_power=1.0)`
# (the learning rate stays 5e-4 unless you change `build_model`).

# %%
summary = train.train_model(FEATURES, MODEL_DIR)
print(summary)

# %% [markdown]
# ## Evaluate on speakers the model has never heard (BE-014)
# Writes `docs/results/speech_models.csv` (one row per model name), `<name>_confusion.csv` and
# `<name>_per_class.csv`. Copy the earlier `speech_models.csv` into `docs/results/` first if you
# want the round 1 row to stay in the table.

# %%
results = evaluate.evaluate_saved_model(MODEL_DIR, FEATURES, model_name="speech_cnn_augmented")
print({k: v for k, v in results.items() if k in ("accuracy", "macro_f1")})
print(results["note"])
