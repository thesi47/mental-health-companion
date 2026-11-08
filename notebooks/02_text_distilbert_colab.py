# %% [markdown]
# # BE-008 · Fine-tune DistilBERT for text emotion (run on Google Colab, GPU)
#
# Uses the SAME prepared data and the SAME test split as the baseline, so the two models
# are compared fairly (`docs/shared/decisions.md`, row 14). Datasets and models are never committed.
#
# **Before you start (Colab):**
# 1. Runtime > Change runtime type > **T4 GPU**.
# 2. Put the project on Colab's disk (upload a zip of the repo and unzip it, or `git clone` it)
#    and set `ROOT` below to that folder. The folder must contain `src/` and `config/`.
# 3. Upload `data/text_emotion/prepared.csv` (made by `notebooks/01_text_eda.py`) to
#    `ROOT/data/text_emotion/prepared.csv`.
# 4. First run with `SMOKE = True` (2 minutes) to check everything works, then set it to `False`.
#
# **After training:** download `models/text_emotion/distilbert/` and the two files
# `docs/results/text_models.csv` and `docs/results/distilbert_confusion.csv`, put them in the
# same places in your own copy of the repo, and share the model folder through the link in
# `models/README.md` (model files are never committed).
#
# Run once on Colab (T4 GPU) on 2026-11-08: about 5 minutes for 3 epochs; test macro-F1 0.7314
# (see docs/results/text_models.csv). Do the SMOKE run first after any change.

# %%
# !pip install -q "transformers>=4.40" "scikit-learn" "pandas"

# %%
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

ROOT = Path(os.environ.get("PROJECT_ROOT", "/content/mental-health-companion"))
sys.path.insert(0, str(ROOT))

from src.schemas import EMOTION_LABELS  # noqa: E402
from src.text_emotion.evaluate import evaluate_predictions, export_results  # noqa: E402
from src.text_emotion.labels import GOEMOTIONS_TO_PROJECT  # noqa: E402
from src.text_emotion.preprocess import clean_text  # noqa: E402

SMOKE = True  # True: tiny quick run to test the notebook; False: the real training run
BASE_MODEL = "distilbert-base-uncased"
MAX_LENGTH = 64  # GoEmotions comments have at most 32 words
BATCH_SIZE = 32
EPOCHS = 1 if SMOKE else 3
LEARNING_RATE = 5e-5
SEED = 42

DATA = ROOT / "data" / "text_emotion" / "prepared.csv"
MODEL_DIR = ROOT / "models" / "text_emotion" / "distilbert"
RESULTS_DIR = ROOT / "docs" / "results"

random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Device:", device, "(a GPU is strongly recommended)" if device.type == "cpu" else "")

# %% [markdown]
# ## 1. Data: GoEmotions only, official splits (same test set as the baseline)

# %%
df = pd.read_csv(DATA, keep_default_na=False)
df = df[df["source"] == "goemotions"].copy()
df["text"] = df["text"].map(clean_text)
df = df[df["text"] != ""]
label_to_id = {label: i for i, label in enumerate(EMOTION_LABELS)}
df["y"] = df["label"].map(label_to_id)

train_df = df[df["split"] == "train"]
valid_df = df[df["split"] == "validation"]
test_df = df[df["split"] == "test"]
if SMOKE:
    train_df, valid_df, test_df = train_df.sample(600, random_state=SEED), valid_df.head(200), test_df.head(200)
print(len(train_df), len(valid_df), len(test_df))

# Class weights (same idea as class_weight="balanced" in the baseline)
counts = train_df["y"].value_counts().reindex(range(len(EMOTION_LABELS)), fill_value=0).to_numpy()
weights = len(train_df) / (len(EMOTION_LABELS) * np.maximum(counts, 1))
loss_fn = torch.nn.CrossEntropyLoss(weight=torch.tensor(weights, dtype=torch.float).to(device))

# %%
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)


class TextDataset(Dataset):
    def __init__(self, frame):
        self.texts, self.y = frame["text"].tolist(), frame["y"].tolist()

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, i):
        return self.texts[i], self.y[i]


def collate(batch):
    texts, ys = zip(*batch)
    enc = tokenizer(list(texts), truncation=True, max_length=MAX_LENGTH, padding=True, return_tensors="pt")
    enc["labels"] = torch.tensor(ys)
    return enc


train_loader = DataLoader(TextDataset(train_df), batch_size=BATCH_SIZE, shuffle=True, collate_fn=collate)
valid_loader = DataLoader(TextDataset(valid_df), batch_size=64, collate_fn=collate)
test_loader = DataLoader(TextDataset(test_df), batch_size=64, collate_fn=collate)

# %% [markdown]
# ## 2. Fine-tune; keep the epoch with the best validation macro-F1

# %%
model = AutoModelForSequenceClassification.from_pretrained(
    BASE_MODEL,
    num_labels=len(EMOTION_LABELS),
    id2label=dict(enumerate(EMOTION_LABELS)),
    label2id=label_to_id,
).to(device)
optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
total_steps = EPOCHS * len(train_loader)
scheduler = get_linear_schedule_with_warmup(optimizer, int(0.06 * total_steps), total_steps)


def predict(loader):
    model.eval()
    y_true, y_pred = [], []
    with torch.no_grad():
        for batch in loader:
            labels = batch.pop("labels")
            logits = model(**{k: v.to(device) for k, v in batch.items()}).logits
            y_pred += logits.argmax(-1).cpu().tolist()
            y_true += labels.tolist()
    return [EMOTION_LABELS[i] for i in y_true], [EMOTION_LABELS[i] for i in y_pred]


best_f1, start = -1.0, time.time()
MODEL_DIR.mkdir(parents=True, exist_ok=True)
for epoch in range(1, EPOCHS + 1):
    model.train()
    for step, batch in enumerate(train_loader, 1):
        labels = batch.pop("labels").to(device)
        logits = model(**{k: v.to(device) for k, v in batch.items()}).logits
        loss = loss_fn(logits, labels)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        optimizer.zero_grad()
        if step % 200 == 0:
            print(f"epoch {epoch} step {step}/{len(train_loader)} loss {loss.item():.3f}")
    v_true, v_pred = predict(valid_loader)
    valid_f1 = evaluate_predictions(v_true, v_pred, EMOTION_LABELS)["macro_f1"]
    print(f"epoch {epoch}: validation macro-F1 {valid_f1:.4f}  ({time.time() - start:.0f}s)")
    if valid_f1 > best_f1:
        best_f1 = valid_f1
        model.save_pretrained(MODEL_DIR)
        tokenizer.save_pretrained(MODEL_DIR)

# %% [markdown]
# ## 3. Evaluate the best epoch on the test split and export the results (SMOKE runs are not exported)

# %%
model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR).to(device)
t_true, t_pred = predict(test_loader)
scores = evaluate_predictions(t_true, t_pred, EMOTION_LABELS)
print(json.dumps(scores, indent=2))

metadata = {
    "model": "distilbert",
    "base_model": BASE_MODEL,
    "dataset": "goemotions",
    "labels": list(EMOTION_LABELS),
    "label_mapping": GOEMOTIONS_TO_PROJECT,
    "max_length": MAX_LENGTH,
    "epochs": EPOCHS,
    "best_validation_macro_f1": best_f1,
    "smoke_run": SMOKE,
    **scores,
    "n_train": len(train_df),
    "n_test": len(test_df),
}
(MODEL_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

if SMOKE:
    print("SMOKE run: results NOT written to docs/results. Set SMOKE = False and run again.")
else:
    paths = export_results("distilbert", "goemotions", t_true, t_pred, list(EMOTION_LABELS), RESULTS_DIR)
    print("Wrote", *paths)
    print("Now download", MODEL_DIR, "and the two result files, and share the model folder (models/README.md).")
