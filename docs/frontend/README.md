# Frontend Guide — Tanvir Hasan Akash

Everything the frontend developer needs: what you own, how to run the project, what is done and what is left. For AI assistants: read this file, `docs/shared/contract.md` and the current sprint file in [`sprints/`](sprints/).

## Your role

You own everything the user **sees and touches**: pages, layout, widgets, charts, messages, accessibility and the demo experience. You build against the contract, using mock data until the real backend features are ready.

| | |
|--|--|
| **You own** | `app.py`, `pages/`, `ui/`, `assets/`, `tests/frontend/`, `docs/screenshots/`, `docs/frontend/` |
| **You consume** | Functions in `src/services.py` and shapes in `src/schemas.py` — **nothing else from `src/`** |
| **Tools** | Python (basic), Streamlit, Pandas, Altair or Plotly, Figma or paper, Git/GitHub |
| **You never** | Import TensorFlow, Transformers, Librosa or database code in `pages/`/`ui/`; edit `src/` (except agreed contract changes); commit screenshots of real user data |

### Promises to the backend developer
1. Only import from `src.services` and `src.schemas`.
2. Show every `ServiceError` as a friendly message instead of crashing.
3. Tell the backend early if a field or function is missing (open a `contract-change` Issue).
4. Keep the disclaimer visible on every page.
5. Test each real backend feature on integration day and report bugs with steps to reproduce.

### Design rules
Show risk with **text and color** (not color alone) · calm, supportive wording · crisis banner impossible to miss · test with large fonts and a narrow window.

## How to run the project

```bash
git clone <repository-url>
cd mental-health-companion
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # frontend block + backend basics; heavy ML libs are commented out
cp .env.example .env               # Windows: copy .env.example .env
streamlit run app.py
```

Leave all `MOCK_*` = `true`. You do **not** need TensorFlow, Transformers or Librosa on your laptop until integration day.

**To test a real backend feature (integration day):** the backend developer tells you it is merged → download the model files from the link in `models/README.md` into the listed folder → install any extra libraries they list (they are commented in `requirements.txt`) → set the matching switch to `false` in **your local** `.env` (not committed, so no conflicts):

| Switch | Feature | Sprint |
|--------|---------|--------|
| `MOCK_TEXT` | Text emotion | 1 |
| `MOCK_SPEECH` | Speech emotion | 2 |
| `MOCK_RISK` | Risk score + crisis check | 3 |
| `MOCK_CHATBOT` | Replies and tips | 4 |
| `MOCK_DB` | History, dashboard, delete | 5 |

> **Right now:** `app.py` does not exist yet. Your first task is FE-001. `src/services.py` (mock) comes from the backend's BE-004; until it is merged, build layout and navigation without service calls.

## Contract cheat sheet

```python
from src.services import (process_message, analyze_text, analyze_audio, get_audio_preview_data,
                          calculate_risk, check_crisis, get_reply,
                          get_history, get_mood_summary, delete_user_data)
from src.schemas import EmotionResult, RiskResult, CrisisResult, BotReply, ChatTurn, HistoryRecord, MoodSummary
```

The Chat page calls **`process_message(user_id, text=..., audio_path=...)`** once per message and gets a `ChatTurn` (`emotion`, `risk`, `crisis`, `reply`, `timestamp`). Full tables: [docs/shared/contract.md](../shared/contract.md).

## Status — what is finished and what is left

Nothing has been built yet (all items are Backlog in the guide). Tick a box only when the feature meets the **Definition of Done** below, and update the sprint file and the guide's tracker at the same time.

### Sprint 0 — Foundation → `v0.0` · [sprint file](sprints/sprint-0.md)
- [x] FE-001 Streamlit skeleton (Must, S)
- [x] FE-002 Wireframes (Must, S)
- [x] FE-003 Theme and assets (Should, S)
- [x] FE-004 Disclaimer banner (Must, S)
- [x] Contract reviewed and approved

### Sprint 1 — Text emotion → `v0.1` · Defense 1 · [sprint file](sprints/sprint-1.md)
- [x] FE-005 Chat page (text) (Must, M)
- [x] FE-006 Emotion result card (Must, S)
- [x] FE-007 Loading and error states (Must, S)
- [x] FE-008 Model results page (Should, M)

### Sprint 2 — Speech emotion → `v0.2` · [sprint file](sprints/sprint-2.md)
- [x] FE-009 Audio upload and record (Must, M)
- [x] FE-010 Audio preview and waveform (Should, M)
- [x] FE-011 Audio input validation (Must, S)

### Sprint 3 — Risk and safety → `v0.3` · Defense 2 · [sprint file](sprints/sprint-3.md)
- [x] FE-012 Risk badge (Must, S)
- [x] FE-013 Crisis alert banner (Must, M)
- [x] FE-014 Resources page (Must, M)
- [x] FE-015 "Why this score" panel (Should, S)
- [x] FE-016 Defense demo mode (Should, S)

### Sprint 4 — Supportive chatbot → `v0.4` · [sprint file](sprints/sprint-4.md)
- [x] FE-017 Chat history (Must, M)
- [x] FE-018 Coping tip cards (Must, S)
- [x] FE-019 Follow-up and quick replies (Should, M)

### Sprint 5 — Storage and dashboard → `v0.5` · [sprint file](sprints/sprint-5.md)
- [x] FE-020 User identity screen (Must, S)
- [x] FE-021 Mood trend chart (Must, M)
- [x] FE-022 Emotion distribution chart (Must, S)
- [x] FE-023 History table and filter (Should, M)
- [x] FE-024 Delete my data (Must, S)

### Sprint 6 — Integration and polish → `v1.0` · Defense 3 · [sprint file](sprints/sprint-6.md)
- [x] FE-025 UI polish and accessibility (Should, M)
- [ ] FE-026 Screenshots and demo video (Must, S)
- [ ] Later: FE-027 Dark mode (Could, S) — only if time remains

**Progress: 25 of 26 planned features done** (FE-001…FE-026; FE-027 is "Later").
Priority: Must = project fails without it · Should = important · Could = nice to have. Size: S ≈ half a day, M = 1–2 days, L = 3+ days.

## Working with an AI assistant

Both developers use AI for the whole project. To keep it on track:

1. Start every session with: *"Read `docs/frontend/README.md`, `docs/shared/contract.md` and `docs/frontend/sprints/sprint-N.md`."*
2. Remind it of the rules: only import from `src.services`/`src.schemas`; edit only your folders; catch `ServiceError`; disclaimer on every page.
3. Ask for **one feature (one FE-ID) per branch**, small diffs.
4. Never paste real user data, `.env` contents or secrets into an AI chat.
5. After each feature: update the checkbox in the sprint file and here.

## Daily routine

```bash
git checkout main && git pull
git checkout -b frontend/FE-005-chat-page
# work, run, test (change only files you own)
git status
git add pages/1_Chat.py ui/components.py          # stage specific files
git commit -m "feat(frontend): add chat page"
git push -u origin frontend/FE-005-chat-page
# open a Pull Request; your partner reviews; "Squash and merge"
git checkout main && git pull && git branch -d frontend/FE-005-chat-page
```
Keep your branch current once a day: `git fetch origin` then `git merge origin/main`. Merge conflict? See §4.8 of the guide.

## Definition of Done

A feature is Done only when: it works on **both** laptops after pulling `main` · merged via a reviewed PR · no secrets/datasets/models committed · it follows the contract (or the change was agreed) · your partner has seen it working · feature list and tracker updated.

## Sprint cycle

Sprint planning (day 1) → daily check-in (what I finished / will do / blocked?) → integration day (last 1–2 days: switch mocks off, test together) → sprint review (demo, tag, update trackers) → retrospective.

## Skills by sprint

Python basics (cs50.harvard.edu/python) · Git (learngitbranching.js.org) · Streamlit (docs.streamlit.io) · Wireframing (figma.com) · Session state (Streamlit YouTube) · Pandas (kaggle.com/learn/pandas) · Accessible colors (webaim.org/resources/contrastchecker) · UX (lawsofux.com) · Altair (altair-viz.github.io) / Plotly (plotly.com/python) · Polish ideas (streamlit.io/gallery).
