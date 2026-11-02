# Decisions (proposed defaults)

> These fill the open Sprint 0 decisions so an AI assistant can start without guessing differently on each laptop.
> **Both developers: read this once, edit anything you disagree with, then set Status to Agreed.** AI assistants treat every row as binding once Agreed, and as the working default until then.
> Source of the open questions: Team Workflow Guide §2.7 and Part C3.

| # | Decision | Default (proposed) | Owner | Status |
|---|----------|--------------------|-------|--------|
| 1 | Emotion labels | `happy`, `sad`, `stressed`, `angry`, `depressed`, `neutral` (from the guide's examples). Dataset labels are mapped onto these; unmappable classes are merged into the nearest label or dropped, and recorded below. | Backend proposes, both approve | Proposed |
| 2 | Risk levels | `low`, `moderate`, `high`. Trend: `rising`, `steady`, `falling`. Colors chosen by frontend (green / amber / red family) and always shown with the word. | Frontend | Proposed |
| 3 | User identity | Nickname typed by the user; backend stores a hashed/anonymous id derived from it. No real names or phone numbers. | Both | Proposed |
| 4 | Audio limits | Formats `wav`, `mp3`; max length 30 seconds. Single constants in `config/settings.py` (backend) and `ui/` (frontend). | Both | Proposed |
| 5 | Language | English only. | Both | Decided in guide |
| 6 | Model sharing | Google Drive (or HuggingFace Hub); link in `models/README.md`. | Backend | Proposed |
| 7 | `ServiceError` location | Defined in `src/schemas.py` and re-exported by `src/services.py`. | Both | Proposed |
| 8 | Audio hand-off | Frontend saves the upload to `data/user_audio/<random>.wav` (git-ignored) and passes the path; backend deletes it after analysis, even on failure. | Both | Proposed |
| 9 | `docs/results/` format | `text_models.csv`, `speech_models.csv` with columns `model,accuracy,macro_f1,dataset,date`; confusion matrices as `<model>_confusion.csv` (rows = true, columns = predicted, header = labels). | Backend | Proposed |
| 10 | Mock switch mapping | `MOCK_TEXT`→`analyze_text`; `MOCK_SPEECH`→`analyze_audio`, `get_audio_preview_data`; `MOCK_RISK`→`calculate_risk`, `check_crisis`; `MOCK_CHATBOT`→`get_reply`; `MOCK_DB`→`get_history`, `get_mood_summary`, `delete_user_data`. `process_message` combines whichever are real. | Backend | Proposed |
| 11 | Interim risk history (before Sprint 5) | In-memory per-user list behind a small interface; replaced by the database in Sprint 5. | Backend | Proposed |
| 12 | Raw message storage | Do **not** store raw message text or audio; store only emotion, confidence, risk score/level, source, timestamp. | Both | Proposed |
| 13 | Sprint length and review day | _Fill in._ | Both | Open |
| 14 | Text dataset | _Backend picks in Sprint 0 and records it here (check license and label set)._ | Backend | Open |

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
