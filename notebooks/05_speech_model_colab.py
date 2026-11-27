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
# Early stopping watches the validation loss; the best epoch is kept. Class weights compensate
# for the rare `stressed` class.

# %%
summary = train.train_model(FEATURES, MODEL_DIR, epochs=40, batch_size=32)
print(summary)

# %% [markdown]
# ## Evaluate on speakers the model has never heard (BE-014)
# Writes `docs/results/speech_models.csv`, `speech_cnn_confusion.csv` and `speech_cnn_per_class.csv`.

# %%
results = evaluate.evaluate_saved_model(MODEL_DIR, FEATURES)
print({k: v for k, v in results.items() if k in ("accuracy", "macro_f1")})
print(results["note"])
