# Backend · Sprint 1 — Text emotion

> **Context file for AI assistants and the backend developer (Shawon Islam).**
> Source: Team Workflow Guide §6, A2, A4, A5. Read `docs/shared/contract.md` too. Previous: [sprint-0.md](sprint-0.md) · Next: [sprint-2.md](sprint-2.md).

| | |
|---|---|
| **Release tag** | `v0.1` — **Defense 1** |
| **Frontend focus this sprint** | Chat page, emotion card, error states, model results page |
| **Mock switch** | `MOCK_TEXT` (you set it `false` locally to test; update the default in `settings.py` at the sprint review) |
| **Delivered to frontend** | Real `analyze_text`; results files in `docs/results/` |

## Goal
Sentences return sensible emotions, and the results table shows baseline vs DistilBERT, ready for Defense 1.

## Always (applies to every sprint)
- No Streamlit code in `src/`. Edit only your own folders (`src/` except shared files, `config/settings.py`, `notebooks/`, `data/`, `models/`, `tests/backend/`, `docs/results/`, `.env.example`, `docs/backend/`).
- Raise `ServiceError` with a clear message instead of crashing. Keep names/fields stable; announce contract changes.
- Never commit datasets, models, `.env`. Share models via the link in `models/README.md`.
- Git: branch `backend/BE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
analyze_text(text: str) -> EmotionResult
# EmotionResult(emotion: str, confidence: float 0-1, all_scores: dict[label, score], source="text")
```
`process_message` keeps returning fake risk/crisis/reply until Sprints 3–4 but must use the real emotion when `MOCK_TEXT` is off.

## Files you create or touch
| File | Purpose |
|------|---------|
| `notebooks/` | EDA, baseline, DistilBERT training (Colab), evaluation |
| `src/text_emotion/preprocess.py` | Cleaning and tokenization |
| `src/text_emotion/train.py` | Training code for the baseline (and DistilBERT if scripted) |
| `src/text_emotion/predict.py` | `predict_text_emotion(text) -> EmotionResult` |
| `src/services.py` | Wire `analyze_text` to the real predictor (shared: small change, tell frontend) |
| `models/text_emotion/` | Saved models (not in Git) + link in `models/README.md` |
| `docs/results/` | Exported metrics for the UI |
| `tests/backend/` | Tests for preprocessing and prediction shape |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| BE-005 | Text dataset and EDA | Download dataset, map labels to project labels, plot class distribution | Must | M |
| BE-006 | Text preprocessing | Cleaning and tokenization in `src/text_emotion/preprocess.py` | Must | S |
| BE-007 | Baseline text model | TF-IDF + Logistic Regression; save model; record accuracy and F1 | Must | M |
| BE-008 | DistilBERT fine-tuning | Fine-tune on Colab, save to `models/text_emotion/`, share via Drive | Must | L |
| BE-009 | Text model evaluation | Accuracy, F1 and confusion matrix for both models; export to `docs/results/` | Must | M |
| BE-010 | Real `analyze_text` | `predict.py` returns `EmotionResult`; services uses it when `MOCK_TEXT` is off | Must | S |

## Tasks (from the tracker)
- [ ] **BT-006** Download text dataset, first EDA notebook — `backend/text-eda`
- [ ] **BT-007** Baseline TF-IDF + Logistic Regression — `backend/text-baseline`
- [ ] **BT-008** Fine-tune DistilBERT on Colab — `backend/text-distilbert`
- [ ] **BT-009** Evaluate models, export results — `backend/text-eval`
- [ ] **BT-010** Connect real `analyze_text` and tell frontend — `backend/text-service`

## Hand-off to frontend
Merge the real function with tests → upload the model to Drive/HuggingFace and write the link in `models/README.md` → message the frontend dev. On integration day they download the files and set `MOCK_TEXT=false`.

## Done when
Sentences return sensible emotions; the results table shows baseline vs DistilBERT.

## Implementation notes (suggestions, not from the guide)
- Labels: map dataset labels to the **agreed** project labels (Sprint 0 decision). Plot the class distribution and check imbalance; use a stratified split and report macro-F1 alongside accuracy.
- Baseline first (scikit-learn `TfidfVectorizer` + `LogisticRegression`, saved with `joblib`); it is your sanity check and your fallback if DistilBERT is not ready for Defense 1.
- DistilBERT: fine-tune on Colab (GPU), then download the saved model. Pre-processing for transformers is mostly the tokenizer; avoid over-cleaning the text.
- `predict_text_emotion` must fill `all_scores` for **every** label (the frontend card may chart them), keep `confidence` in 0–1, and set `source="text"`.
- Reject empty/whitespace text with `ServiceError`; truncate very long input to the tokenizer's max length instead of failing.
- Export metrics in the format agreed with the frontend for `docs/results/` (suggested: CSV with `model, accuracy, macro_f1`, plus confusion-matrix data). Don't change the format after the frontend builds on it without telling them.
- Defense 1 evidence: class-distribution chart, baseline vs DistilBERT table, confusion matrix, a few example predictions (dummy sentences).
- Keep heavy imports (`transformers`, `torch`) inside `predict.py`/real branch; uncomment them in `requirements.txt` when you start.

## Out of scope
Speech, risk, crisis, replies, database.

## Integration day
Test real `analyze_text` with the frontend: short, long, empty, emoji-only, non-English text. Fix reported bugs from `integration` Issues in small branches. Update `MOCK_TEXT` default in `config/settings.py` after the review (tiny PR), then tag `v0.1`.

## Learning resources
Pandas (kaggle.com/learn/pandas) · Scikit-Learn (kaggle.com/learn/intro-to-machine-learning) · NLP/Transformers (huggingface.co/learn).

## Status
- [ ] BE-005 · [x] BE-006 · [ ] BE-007 · [ ] BE-008 · [ ] BE-009 · [x] BE-010 · [ ] Model link in `models/README.md` · [ ] Results in `docs/results/` · [ ] Integration checklist (`analyze_text`) ticked · [ ] Defense 1 · [ ] `v0.1` tagged · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/backend/sprints/sprint-1.md` and `docs/shared/contract.md`. Write `src/text_emotion/preprocess.py` and a TF-IDF + Logistic Regression training script, then `predict.py` exposing `predict_text_emotion(text) -> EmotionResult` with all_scores for every label. Wire it into `services.analyze_text` behind `MOCK_TEXT`. No Streamlit code."
