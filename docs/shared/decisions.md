# Decisions (proposed defaults)

> These fill the open Sprint 0 decisions so an AI assistant can start without guessing differently on each laptop.
> **Both developers: read this once, edit anything you disagree with, then set Status to Agreed.** AI assistants treat every row as binding once Agreed, and as the working default until then.
> Source of the open questions: Team Workflow Guide §2.7 and Part C3.

| # | Decision | Default (proposed) | Owner | Status |
|---|----------|--------------------|-------|--------|
| 1 | Emotion labels | `happy`, `sad`, `stressed`, `angry`, `neutral`. `depressed` is **not** a classifier label: no suitable public dataset has it without diagnostic-style classes, so it is handled as a risk concept by the Sprint 3 scorer. Dataset labels are mapped onto these (see the mapping below); unmappable classes are dropped and recorded. | Backend proposes, both approve | Agreed |
| 2 | Risk levels | `low`, `moderate`, `high`. Trend: `rising`, `steady`, `falling`. Colors chosen by frontend (green / amber / red family) and always shown with the word. | Frontend | Agreed |
| 3 | User identity | Nickname typed by the user; backend stores a hashed/anonymous id derived from it. No real names or phone numbers. | Both | Agreed |
| 4 | Audio limits | Formats `wav`, `mp3`; max length 30 seconds. Single constants in `config/settings.py` (backend) and `ui/` (frontend). | Both | Agreed |
| 5 | Language | English only. | Both | Decided in guide |
| 6 | Model sharing | Google Drive (or HuggingFace Hub); link in `models/README.md`. | Backend | Agreed |
| 7 | `ServiceError` location | Defined in `src/schemas.py` and re-exported by `src/services.py`. | Both | Agreed |
| 8 | Audio hand-off | Frontend saves the upload to `data/user_audio/<random>.wav` (git-ignored) and passes the path; backend deletes it after analysis, even on failure. | Both | Agreed |
| 9 | `docs/results/` format | `text_models.csv`, `speech_models.csv` with columns `model,accuracy,macro_f1,dataset,date`; confusion matrices as `<model>_confusion.csv` (rows = true, columns = predicted, header = labels). | Backend | Agreed |
| 10 | Mock switch mapping | `MOCK_TEXT`→`analyze_text`; `MOCK_SPEECH`→`analyze_audio`, `get_audio_preview_data`; `MOCK_RISK`→`calculate_risk`, `check_crisis`; `MOCK_CHATBOT`→`get_reply`; `MOCK_DB`→`get_history`, `get_mood_summary`, `delete_user_data`. `process_message` combines whichever are real. | Backend | Agreed |
| 11 | Interim risk history (before Sprint 5) | In-memory per-user list behind a small interface; replaced by the database in Sprint 5. | Backend | Agreed |
| 12 | Raw message storage | Do **not** store raw message text or audio; store only emotion, confidence, risk score/level, source, timestamp. | Both | Agreed |
| 13 | Sprint length and review day | _Fill in._ | Both | Open |
| 14 | Text dataset | Main: **GoEmotions** (Reddit, 27 emotions plus neutral), single-label examples only, mapped to the project labels. Quick baseline: **dair-ai/emotion** (Twitter, 6 labels, 20k examples). Optional for `stressed`: **Dreaddit** (Reddit, stress or not). Licenses are not confirmed: see "Dataset checks" below. | Backend | Agreed |

## Label mapping (proposed, for rows 1 and 14)

| Project label | GoEmotions | dair-ai/emotion |
|---------------|------------|-----------------|
| `happy` | joy, amusement, excitement, gratitude, pride, relief, optimism | joy, love |
| `sad` | sadness, grief, disappointment, remorse | sadness |
| `angry` | anger, annoyance, disgust | anger |
| `stressed` | nervousness, fear | fear (rough fit) |
| `neutral` | neutral | none |
| dropped | admiration, approval, caring, confusion, curiosity, desire, disapproval, embarrassment, love, realization, surprise | surprise |

Rules: GoEmotions examples with more than one label are dropped (single-label only); examples whose only label is a dropped class are dropped. The baseline and DistilBERT must be evaluated on the same mapped label set, and the mapping is recorded with each result in `docs/results/`.

Known risks: `stressed` has few examples in the mapped data, so check class balance in BE-005 (class weights, or add Dreaddit); dair-ai/emotion has no `neutral`, so it is a baseline only.

Dataset checks (not yet done):
- GoEmotions: the paper page names no license and one catalog lists "no known license". Checked 2026-11-07: the official repository and the Hugging Face dataset card both say Apache-2.0 (see Assumptions).
- dair-ai/emotion: card metadata says "other" and "educational and research purposes only". Fine for the project; cite it in the report.
- Dreaddit: no license stated on the paper page. Confirm before using; skip it if unclear.
- No `depressed` data is used. The Kaggle "Sentiment Analysis for Mental Health" data was rejected: it mixes in diagnostic-style classes, which the project rules forbid in the UI.

Follow-up for row 1 (done 2026-11-06): `depressed` was removed from `EMOTION_LABELS` in `src/schemas.py` and from `src/mock_data.py` and its tests. The frontend's `EMOTION_STYLE` in `ui/components.py` still lists it; it is harmless and can be removed by the frontend developer.

## Assumptions made by AI assistants
(AI: append one line each time you had to assume something: date · side · assumption.)

- 2026-11-01 · backend · `docs/shared/decisions.md` was missing from the repo although `AGENTS.md` and `CLAUDE.md` tell assistants to read it, so it was added with the proposed defaults unchanged.
- 2026-11-01 · backend · `.role` was added to `.gitignore`: `CLAUDE.md` describes it as git-ignored, but the scaffold's `.gitignore` did not list it.
- 2026-11-01 · backend · `config/settings.py` reads the scaffold's env names `ALLOWED_AUDIO_FORMATS` and `MAX_AUDIO_SECONDS`. Extra keys were added to `.env.example`: `USER_AUDIO_DIR`, `MODELS_DIR`, `HELPLINES_PATH`, `RISK_MODERATE_THRESHOLD`, `RISK_HIGH_THRESHOLD`. The risk thresholds (0.40 / 0.70) are placeholders to be tuned in Sprint 3.
- 2026-11-01 · backend · An invalid value in `.env` (for example `MOCK_TEXT=maybe`) falls back to the default with a warning instead of crashing the app.
- 2026-11-01 · backend · `tests/backend/conftest.py` puts the project root on `sys.path` so tests can import `config` and `src`.
- 2026-11-01 · backend · `schemas.py` field types the contract leaves open: `timestamp` (in `ChatTurn`, `HistoryRecord`) is a `datetime`; `MoodSummary.dates` is a list of ISO strings `"YYYY-MM-DD"`, oldest first; `MoodSummary.avg_risk` has one value per date. `BotReply.follow_up` defaults to `""`. The shapes stay plain dataclasses with no validation.
- 2026-11-01 · backend · `schemas.py` also exposes `EMOTION_LABELS`, `RISK_LEVELS`, `RISK_TRENDS`, `SOURCES` and draft `ERR_*` message constants (empty text, empty or missing audio, wrong audio type, audio too long, unreadable audio, empty user id, invalid number of days, database unavailable, feature not ready). These are additive; no contract field changed. The wording of the `ERR_*` messages still needs agreement with the frontend developer.
- 2026-11-02 · backend · Input is validated the same way in mock and real mode, so the frontend sees the same errors in both: empty text; blank user id; `days` must be an int from 1 to 365; audio must be an existing file, `.wav`/`.mp3`, not empty, and (for WAV) readable and no longer than `MAX_AUDIO_SECONDS`. Consequence: audio functions need a real saved file even in mock mode. Three extra messages were added to `schemas.py`: `ERR_AUDIO_UNREADABLE`, `ERR_INVALID_DAYS`, `ERR_FEATURE_UNAVAILABLE`.
- 2026-11-02 · backend · If a switch is off but its real module does not exist yet (or a library is missing), the service raises `ServiceError(ERR_FEATURE_UNAVAILABLE)` instead of an `ImportError`.
- 2026-11-02 · backend · `get_history` and `get_mood_summary` take `days=30` as a default (additive; the contract lists `days` without a default).
- 2026-11-02 · backend · `get_audio_preview_data` returns `{"sample_rate", "duration_seconds", "times", "amplitudes"}`; the contract only says "dict with waveform arrays".
- 2026-11-02 · backend · `process_message`: if both `text` and `audio_path` are given, the text is used (fusion is BE-021, Could); audio-only turns skip the crisis phrase scan; a crisis flag raises the risk to at least the high threshold and adds a reason, so a crisis is never shown with a low-risk badge.
- 2026-11-02 · backend · Mock history: on first request each user gets 30 days of fake records (same user id, same data); `process_message` adds records while `MOCK_DB` is true; `delete_user_data` empties it and it stays empty until new messages. In-memory only (`src/database/interim_history.py`, decision 11); user ids are used as given, hashing is left to Sprint 5.
- 2026-11-02 · backend · Placeholder names of the future real implementations, following `docs/shared/folder-structure.md`, so `services.py` can import them lazily: `src.text_emotion.predict.predict_text_emotion`, `src.speech_emotion.predict.predict_speech_emotion`, `src.speech_emotion.preview.get_audio_preview_data`, `src.risk_scoring.scorer.calculate_risk`, `src.risk_scoring.crisis_detector.check_crisis`, `src.chatbot.response_generator.get_reply`, `src.database.crud.{save_turn, get_history, get_mood_summary, delete_user_data}`. Rename them in `services.py` if the real modules end up with other names.
- 2026-11-02 · backend · Deleting temporary audio after analysis (decision 8) is BE-016 in Sprint 2; the mock services do not delete files yet.
- 2026-11-02 · backend · Row 14 is marked "Agreed (backend)" because the backend developer owns it and chose GoEmotions as the main dataset; row 1 stays "Proposed" until the frontend developer approves dropping `depressed` from the classifier labels.
- 2026-11-02 · backend · "Frontend approved contract" in the Sprint 0 status was ticked on the backend developer's statement that both developers reviewed all files.
- 2026-11-06 · backend · Both developers confirmed all Sprint 0 decisions, so rows 1-4 and 6-12 were set to Agreed (row 5 was decided in the guide). Row 13 (sprint length and review day) stays Open: no value was given.
- 2026-11-06 · backend · With `depressed` dropped, the mock layer keeps a high-risk example without a crisis flag: very heavy wording (`hopeless`, `worthless`, `empty`, `numb`, `no point`, `can't go on`) gives a `sad` result with confidence 0.90 or more, and any sad, stressed or angry result at 0.90 or more is shown as high risk. See `DEMO_MESSAGES["high_risk"]`. The replacement label weights for mock history changed from six to five labels, so mock history values differ from before.
- 2026-11-06 · backend · Sprint 1: the EDA is a percent-format script (`notebooks/01_text_eda.py`, opens as cells in Jupyter, VS Code or Colab) instead of an `.ipynb`, to keep diffs readable. It reads the official GoEmotions `train.tsv`, `dev.tsv`, `test.tsv` from `data/goemotions/` and writes `data/text_emotion/prepared.csv` (git-ignored) plus `docs/results/text_class_distribution.png`.
- 2026-11-06 · backend · Sprint 1: the single-label rule is applied literally: a GoEmotions example with several labels is dropped even when all its labels map to the same project label (for example joy + amusement).
- 2026-11-06 · backend · Sprint 1: the baseline trains on GoEmotions only, with the official train and test split (the validation split is not used by the baseline). dair-ai/emotion is optional and has no `neutral`. TF-IDF uses 1-2 grams, `min_df=2`, a tokenizer that keeps contractions such as "don't", and a class-weighted Logistic Regression.
- 2026-11-06 · backend · Sprint 1: `docs/results/text_models.csv` has one row per model and dataset (running a model again replaces its row). `<model>_confusion.csv` has the labels as header, no index column, and one row per true label in header order; only labels seen in training appear. Model names: `tfidf_logreg`, `distilbert`.
- 2026-11-06 · backend · Sprint 1: `predict_text_emotion` rounds scores to 4 decimals; text with nothing to analyse after cleaning (blank, only a URL or an @mention) raises `ERR_EMPTY_TEXT`; a missing or unreadable model raises `ERR_FEATURE_UNAVAILABLE`; the loaded model is cached and reloaded when the file changes. No contract change: `services.analyze_text` already imported `src.text_emotion.predict.predict_text_emotion`.
- 2026-11-06 · backend · Sprint 1: the services test that expected `ERR_FEATURE_UNAVAILABLE` for `MOCK_TEXT=false` was replaced by tests in `test_text_predict.py` that point `MODELS_DIR` at an empty folder, so the suite no longer depends on whether a trained model sits in `models/`.
- 2026-11-07 · backend · Sprint 1: GoEmotions license checked: the official repository (`google-research/google-research`) is Apache-2.0, and the Hugging Face dataset card for `google-research-datasets/go_emotions` lists `apache-2.0` and says the GitHub repository that houses the dataset has an Apache License 2.0. The goemotions folder README itself names no separate data license, so cite both the repository and the paper in the report.
- 2026-11-07 · backend · Sprint 1: baseline run on the real GoEmotions files (official `train.tsv`, `dev.tsv`, `test.tsv`, 28 labels, same order as `emotions.txt`). After mapping and the single-label rule: 30,115 examples (train 24,102, validation 2,976, test 3,037 by the kept counts of the EDA script). Class sizes over all splits: neutral 16,021, happy 7,352, angry 3,709, sad 2,375, stressed 658 (imbalance 24.3 to 1, so `stressed` stays the weak class; Dreaddit was not added). Baseline `tfidf_logreg` on the test split: accuracy 0.7478, macro-F1 0.6713 (per class F1: happy 0.83, neutral 0.80, stressed 0.60, angry 0.57, sad 0.56). The validation split was not used. Results are in `docs/results/text_models.csv` and `docs/results/tfidf_logreg_confusion.csv`.
- 2026-11-07 · backend · Sprint 1: BE-005 and BE-007 are ticked. BE-009 stays open because the sprint file asks for both models and DistilBERT (BE-008) is not trained yet; BE-008 needs a GPU (Colab) and its notebook is `notebooks/02_text_distilbert_colab.py`. The model file is not uploaded anywhere yet, so the link in `models/README.md` is still TBD.
- 2026-11-07 · backend · Sprint 1: with the real model, text in languages other than English and emoji-only text are predicted as `neutral` with moderate confidence (about 0.5 to 0.7) instead of failing; this is expected for an English-only model (decision 5).
- 2026-11-08 · backend · Sprint 1: DistilBERT (`distilbert-base-uncased`, 3 epochs, max length 64, batch 32, learning rate 5e-5, class-weighted loss, best epoch picked by validation macro-F1) was trained on Google Colab (T4) with `notebooks/02_text_distilbert_colab.py` on the same prepared data and the same 3,037-example test split as the baseline. Test result: accuracy 0.7833, macro-F1 0.7314 (baseline: 0.7478 and 0.6713). Per-class F1 from the confusion matrix: happy 0.86, neutral 0.82, stressed 0.70, sad 0.65, angry 0.64. Validation macro-F1 by epoch: 0.695, 0.720, 0.731.
- 2026-11-08 · backend · Sprint 1: the DistilBERT row in `docs/results/text_models.csv` and `docs/results/distilbert_confusion.csv` were taken from the Colab run (the confusion matrix as exported; its row sums equal the test class sizes and its diagonal gives the accuracy). `tests/backend/test_text_results_files.py` now checks the format of these files. BE-009 is ticked. BE-008 stays open until the DistilBERT model link is in `models/README.md`. `predict.py` still loads only the baseline, so the app does not use DistilBERT yet; that is a possible follow-up and needs `torch` and `transformers` on the machine that runs it.
- 2026-11-08 · backend · Sprint 1: the DistilBERT model was shared as `distilbert.zip` on Google Drive (decision 6) and the link is in `models/README.md`; unzipped in the project root it creates `models/text_emotion/distilbert/`. BE-008 and the "Model link" box are ticked. The links were given by the backend developer and could not be opened from this session, so check them in a private window.
