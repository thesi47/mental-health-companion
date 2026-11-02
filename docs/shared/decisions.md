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
