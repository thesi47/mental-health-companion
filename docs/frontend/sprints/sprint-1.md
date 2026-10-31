# Frontend · Sprint 1 — Text emotion

> **Context file for AI assistants and the frontend developer (Tanvir Hasan Akash).**
> Source: Team Workflow Guide §6, B2, B4. Read `docs/shared/contract.md` too. Previous: [sprint-0.md](sprint-0.md) · Next: [sprint-2.md](sprint-2.md).

| | |
|---|---|
| **Release tag** | `v0.1` — **Defense 1** |
| **Backend focus this sprint** | Text dataset, baseline (TF-IDF + LR), DistilBERT, evaluation, real `analyze_text` |
| **Mock switch in play** | `MOCK_TEXT` (true while building; false on integration day) |
| **Depends on** | Sprint 0 done (mock services on `main`) |

## Goal
Type a message in the Chat page and see the detected emotion in a card. A Model Results page shows baseline vs DistilBERT charts for the defense.

## Always (applies to every sprint)
- Import **only** from `src.services` and `src.schemas`. Never TensorFlow, Transformers, Librosa or DB code in `app.py`, `pages/`, `ui/`.
- Edit only `app.py`, `pages/`, `ui/`, `assets/`, `tests/frontend/`, `docs/screenshots/`, `docs/frontend/`. For anything else, open an Issue (`contract-change` for contract changes).
- Catch `ServiceError` and show a friendly message; never let the app crash.
- Disclaimer visible on every page.
- Risk = text **and** color. Calm, supportive wording. Test large fonts and a narrow window.
- Git: never work on `main`; branch `frontend/FE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
from src.services import process_message   # called once per user message
# returns ChatTurn(emotion: EmotionResult, risk, crisis, reply, timestamp)
# EmotionResult: emotion, confidence (0-1), all_scores {label: score}, source ("text"|"speech")
```
`analyze_text(text) -> EmotionResult` is the real function behind it from this sprint. Risk, crisis and reply are still fake in `process_message` until Sprints 3–4: **do not display them yet** (or clearly treat them as placeholders).

## Files you create or touch
| File | Purpose |
|------|---------|
| `pages/1_Chat.py` | Chat page (text) |
| `ui/components.py` | `emotion_card(emotion_result)`, `error_box(message)` |
| `ui/session.py` | Chat history in `st.session_state`, temporary user id helper |
| `pages/4_Model_Results.py` | Charts/tables from `docs/results/` |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| FE-005 | Chat page (text) | Text box, send button, message bubbles; calls `process_message` | Must | M |
| FE-006 | Emotion result card | Shows label, confidence bar and emoji from `EmotionResult` | Must | S |
| FE-007 | Loading and error states | Spinner while waiting; friendly message when a `ServiceError` happens | Must | S |
| FE-008 | Model results page | Charts and tables from `docs/results/` files for defenses | Should | M |

## Tasks (from the tracker)
- [ ] **FT-007** Chat page layout using mock data — `frontend/chat-page`
- [ ] **FT-008** Emotion result card — `frontend/emotion-card`
- [ ] **FT-009** Loading and error states — `frontend/states`
- [ ] **FT-010** Switch `MOCK_TEXT` off, test real `analyze_text` — `frontend/wire-text`

## Needs from backend
Real `analyze_text` (BE-010) and the results files in `docs/results/` (BE-009). Model files are shared via the link in `models/README.md`.

## Done when
Typing a message shows the emotion card. The results page shows charts for the defense.

## Implementation notes (suggestions, not from the guide)
- Streamlit has chat widgets: `st.chat_input`, `st.chat_message`. Keep messages in `st.session_state` (Sprint 4 expands this into full history).
- Confidence bar: `st.progress(result.confidence)`. Emoji and color per label live in one dict in `ui/components.py` and must cover **every** label in the agreed label list, plus a fallback for unknown labels.
- Wrap each service call: `try: ... except ServiceError as e: error_box(str(e))`, and put the call inside `with st.spinner(...)`. Do the first real load on integration day; the first model load can be slow.
- Empty or whitespace-only text: handle in the UI before calling the backend.
- Results page: use `pandas` to read CSV/JSON and `st.dataframe` / `st.bar_chart` / Altair. Show a friendly "results not available yet" message if files are missing (no crash).
- Confusion matrix: ask the backend which format they export (image or numbers) — agree it in Sprint 0/1.

## Out of scope
Audio, risk badge, crisis banner, coping tips, database, dashboard.

## Integration day (last 1–2 days)
1. Backend merges real `analyze_text` + tests and tells you.
2. Download model files per `models/README.md`; set `MOCK_TEXT=false` in your local `.env`.
3. Try varied sentences (sad, happy, stressed, neutral, very short, very long). Report bugs as Issues labelled `integration` with steps to reproduce.
4. Sprint review → backend tags `v0.1`; update trackers; write retrospective.

## Learning resources
Streamlit widgets and session state (Streamlit official YouTube) · Pandas for tables/charts (kaggle.com/learn/pandas).

## Status
- [ ] FE-005 · [ ] FE-006 · [ ] FE-007 · [ ] FE-008 · [ ] Tested with real `analyze_text` · [ ] Integration checklist (`analyze_text`) ticked · [ ] Sprint review done · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/frontend/sprints/sprint-1.md` and `docs/shared/contract.md`. Build `pages/1_Chat.py` with `st.chat_input`, calling `process_message` from `src.services`, and an `emotion_card` in `ui/components.py` showing label, emoji and a confidence bar. Catch `ServiceError`. Work with `MOCK_TEXT=true` first."
