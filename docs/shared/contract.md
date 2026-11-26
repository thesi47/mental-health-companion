# Frontend ↔ Backend Contract

> Shared context for both developers and for any AI assistant. Source: Team Workflow Guide §1–2.
> **Changing this contract needs both people to agree** (see "Changing the contract" below).

## The rule of thumb

If the user can **see or click** it → **frontend**. If it **thinks, predicts, calculates, remembers or stores** → **backend**.

## The four golden rules

1. The frontend **only imports from `src/services.py` and `src/schemas.py`**. Never TensorFlow, Transformers, Librosa or database code.
2. The backend **never writes Streamlit code** (`st.write`, `st.button`, …) inside `src/`.
3. Each person **edits only the folders they own**. Need a change in the other person's area → open an Issue or message them.
4. Changing `services.py` or `schemas.py` needs **both people to agree** before merge.

## Functions in `src/services.py`

| Function | Input | Output | Real version ready | Mock switch |
|----------|-------|--------|--------------------|-------------|
| `process_message` | `user_id`, `text` (optional), `audio_path` (optional) | `ChatTurn` | Sprint 4 (grows each sprint) | — |
| `analyze_text` | `text` | `EmotionResult` | Sprint 1 | `MOCK_TEXT` |
| `analyze_audio` | `audio_path` | `EmotionResult` | Sprint 2 | `MOCK_SPEECH` |
| `get_audio_preview_data` | `audio_path` | `dict` with waveform arrays | Sprint 2 (optional) | `MOCK_SPEECH` |
| `calculate_risk` | `user_id`, latest `EmotionResult` | `RiskResult` | Sprint 3 | `MOCK_RISK` |
| `check_crisis` | `text` | `CrisisResult` | Sprint 3 | `MOCK_RISK` |
| `get_reply` | `user_id`, `emotion`, `risk` | `BotReply` | Sprint 4 | `MOCK_CHATBOT` |
| `get_history` | `user_id`, `days` | `list[HistoryRecord]` | Sprint 5 | `MOCK_DB` |
| `get_mood_summary` | `user_id`, `days` | `MoodSummary` | Sprint 5 | `MOCK_DB` |
| `delete_user_data` | `user_id` | `bool` | Sprint 5 | `MOCK_DB` |

`process_message` is the main one. The Chat page calls it once; the backend runs the whole pipeline (emotion → risk → crisis check → reply → save). Until later sprints deliver the real parts, it returns fake values for them.

The guide does not say which switch each function reads. The column above is the natural mapping (the switch names come from the guide, the mapping is a suggestion). Confirm it in Sprint 0.

## Data shapes in `src/schemas.py`

| Shape | Fields |
|-------|--------|
| `EmotionResult` | `emotion` (str label), `confidence` (0–1), `all_scores` (dict label→score), `source` (`"text"` or `"speech"`) |
| `RiskResult` | `score` (0–1), `level` (`"low"` / `"moderate"` / `"high"`), `trend` (`"rising"` / `"steady"` / `"falling"`), `reasons` (list of short strings) |
| `CrisisResult` | `is_crisis` (bool), `matched` (list of matched phrases), `message` (text shown to the user) |
| `BotReply` | `message` (str), `suggestions` (list of coping tips), `follow_up` (str, may be empty) |
| `ChatTurn` | `emotion`, `risk`, `crisis`, `reply`, `timestamp` |
| `HistoryRecord` | `timestamp`, `emotion`, `confidence`, `risk_score`, `risk_level`, `source` |
| `MoodSummary` | `dates` (list), `avg_risk` (list), `emotion_counts` (dict) |

Pattern (from the guide): backend returns a ready-made dataclass; frontend only displays it.

```python
# src/schemas.py (shared)
from dataclasses import dataclass

@dataclass
class EmotionResult:
    emotion: str        # "sad", "happy", "stressed", "angry", ...
    confidence: float   # 0.0 to 1.0
    all_scores: dict    # {"sad": 0.61, "stressed": 0.30, ...}
    source: str         # "text" or "speech"

# src/services.py (backend implements, frontend calls)
from config.settings import MOCK_TEXT

def analyze_text(text: str) -> EmotionResult:
    if MOCK_TEXT:
        return EmotionResult("sad", 0.82, {"sad": 0.82, "stressed": 0.10}, "text")
    from src.text_emotion.predict import predict_text_emotion   # lazy import
    return predict_text_emotion(text)

# pages/1_Chat.py (frontend)
from src.services import process_message
turn = process_message(user_id, text=user_text)
st.write(turn.reply.message)
```

Note the **lazy import** of the real model inside the `if` branch: this is what lets the frontend laptop run without TensorFlow/Transformers installed.

## Audio files (since Sprint 2)

How an audio file travels (decisions 4 and 8 in `decisions.md`; the function signatures did not change):

1. The frontend saves the upload or recording to `data/user_audio/<random>.wav` (or `.mp3`; at most 30 seconds, git-ignored) and passes that path.
2. `get_audio_preview_data(path)` may be called first. It **never deletes** the file.
3. `analyze_audio(path)` and `process_message(..., audio_path=path)` **always delete the file when they return or fail**: also when the file is rejected (wrong type, empty, too long), when the analysis fails, when the text is used instead of the audio, and **also in mock mode**, so the demo behaves like the real thing.
4. So the frontend must save a fresh file for every analysis. Calling `analyze_audio` again with the same path raises `ServiceError` ("The audio file could not be found...").
5. Only visible files directly inside `data/user_audio/` are ever deleted (never other folders, sub-folders or links leading elsewhere). A file that was previewed but never analysed stays until the frontend removes it.
6. The validation and its messages are the same in mock and real mode.

## Mock switches

`MOCK_TEXT`, `MOCK_SPEECH`, `MOCK_RISK`, `MOCK_CHATBOT`, `MOCK_DB` live in each person's local `.env` (never committed).

- While a switch is `true`, `services.py` returns believable fake data from `src/mock_data.py`.
- The frontend can build and demo every page from Sprint 0.
- At each sprint review the backend developer updates the **defaults** in `config/settings.py` (tiny PR) to show which features are really released.

## Errors

The backend never crashes the app. On failure (e.g. empty audio file) it raises `ServiceError("short human-readable message")`. The frontend catches `ServiceError` and shows the message in a friendly box. Exact wording of common errors is agreed in Sprint 0.

> **Gap to resolve in Sprint 0:** the guide does not say where `ServiceError` is defined. Because the frontend may only import `src.services` and `src.schemas`, define it in `src/schemas.py` (or re-export it from `src/services.py`) and record the decision.

## Changing the contract

1. Open a GitHub Issue labelled `contract-change` describing the new/changed function and fields.
2. The other person approves or comments.
3. Backend updates `schemas.py` and `services.py` (old behaviour keeps working until the frontend switches) and merges.
4. Frontend updates pages and merges.
5. Update this file and the contract tables in `docs/Team_Workflow_Guide.docx`.

## Decisions to make together in Sprint 0

> The Status column below is the Sprint 0 starting point. `docs/shared/decisions.md` is the current record: all rows there are Agreed except sprint length and review day.

| Decision | Notes | Status |
|----------|-------|--------|
| Final emotion label list | Dataset labels (e.g. sadness, joy, anger, fear) are mapped to project labels (e.g. happy, sad, stressed, angry, depressed, neutral). Backend proposes, both approve. | Open |
| Risk levels and colors | low / moderate / high. Frontend picks colors; always show text, not color alone. | Open |
| User identity | Nickname or anonymous ID. No real names or phone numbers stored. | Open |
| Audio limits | Allowed formats (wav, mp3) and max clip length (e.g. 30 s). | Open |
| Language | English only for now. | Decided in guide |
| Sharing model files | Google Drive or HuggingFace Hub; link goes in `models/README.md`. | Open |
| `ServiceError` location | See gap above. | Open |
| Audio hand-off path | Contract takes `audio_path`, so the frontend must save an upload to a temp file first (suggested: `data/user_audio/`, git-ignored); backend deletes it after analysis. | Open |
| Format of `docs/results/` files | So the Model Results page can read them (suggested: CSV/JSON with `model, accuracy, macro_f1`, plus confusion-matrix data). | Open |
| Sprint length and review day | Same length every sprint (1–2 weeks). | Open |

Record each decision in the decision log (Part C3 of the guide) as it is made.
