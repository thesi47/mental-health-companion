# Backend Guide — Shawon Islam

Everything the backend developer needs: what you own, how to run the project, what is done and what is left. For AI assistants: read this file, `docs/shared/contract.md` and the current sprint file in [`sprints/`](sprints/).

## Your role

You own everything the user **cannot see**: AI models, datasets, risk logic, reply logic, database and privacy. You also keep the contract and the mock data up to date.

| | |
|--|--|
| **You own** | `src/` (except shared `schemas.py` and `services.py`), `config/settings.py`, `notebooks/`, `data/`, `models/`, `tests/backend/`, `docs/results/`, `.env.example`, `src/mock_data.py`, `docs/backend/` |
| **You deliver** | `analyze_text`, `analyze_audio`, `calculate_risk`, `check_crisis`, `get_reply`, `process_message`, `get_history`, `get_mood_summary`, `delete_user_data`, optionally `get_audio_preview_data` |
| **Tools** | Python, Pandas, Scikit-Learn, HuggingFace Transformers, Librosa, TensorFlow/Keras, MySQL, pytest, Google Colab, Jupyter |
| **You never** | Edit `app.py`, `pages/`, `ui/`, `assets/` without asking; write Streamlit code inside `src/`; commit datasets, models, recordings or passwords |

### Promises to the frontend developer
1. Keep function names and fields stable.
2. Mock data is always available first.
3. Never crash: raise `ServiceError` with a clear message.
4. Announce every change that affects the contract.
5. Share model files through the agreed link (`models/README.md`).
6. Export metrics to `docs/results/` so the UI can show them.

### Privacy duties
Delete temporary audio right after analysis · anonymous user IDs · local storage only · dummy data in tests and demos.

## How to run the project

```bash
git clone <repository-url>
cd mental-health-companion
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # backend basics; uncomment heavy groups per sprint
cp .env.example .env               # Windows: copy .env.example .env   (never commit .env)
streamlit run app.py               # needs the frontend's app.py (FE-001)
pytest tests/backend               # once tests exist
```

Use **Python 3.12** for the backend environment: TensorFlow did not install on Python 3.15 (November 2026). For Sprint 2 also run `pip install librosa soundfile tensorflow matplotlib`.

Heavy libraries are commented out in the `# backend` block of `requirements.txt`; uncomment each group when its sprint starts (Sprint 1: `transformers`, `torch`; Sprint 2: `librosa`, `soundfile`, `tensorflow`; Sprint 5: a MySQL driver). Train on **Google Colab**; save models into `models/` and put the download link in `models/README.md`.

**Testing a real feature locally:** set its switch to `false` in your local `.env`:

| Switch | Feature | Sprint |
|--------|---------|--------|
| `MOCK_TEXT` | Text emotion | 1 |
| `MOCK_SPEECH` | Speech emotion | 2 |
| `MOCK_RISK` | Risk score + crisis check | 3 |
| `MOCK_CHATBOT` | Replies and tips | 4 |
| `MOCK_DB` | History, dashboard, delete | 5 |

At each **sprint review** you update the defaults in `config/settings.py` (tiny PR) to show which features are really released.

> **Right now:** Sprint 0 (contract, mock services) and Sprint 1 (real text emotion) are done; Sprint 2 (speech emotion) is finished on the backend (trained, tested, retrospective and hand-off note written) and merged into `main` (squash and merge). `v0.1` is tagged. Open for Sprint 2 are only the joint release steps: integration day with the frontend developer, the `MOCK_SPEECH` default and the `v0.2` tag. The next backend work is Sprint 3 (risk and safety). `config/helplines.json` is an empty placeholder until the two of you verify real helplines.

## Contract cheat sheet

`src/services.py` is the **only** file the frontend imports. Pattern:

```python
def analyze_text(text: str) -> EmotionResult:
    if MOCK_TEXT:
        return mock_data.emotion_for(text)        # fake while the model is not ready
    from src.text_emotion.predict import predict_text_emotion   # lazy import of the heavy code
    return predict_text_emotion(text)
```

Full tables and open Sprint 0 decisions: [docs/shared/contract.md](../shared/contract.md). Changing the contract: open a `contract-change` Issue → partner approves → you update `schemas.py`/`services.py` (old behaviour keeps working) → frontend updates → update the docs.

## Status — what is finished and what is left

Sprints 0 and 1 are built (BE-001…BE-010); the rest is Backlog in the guide. Tick a box only when the feature meets the **Definition of Done** below, and update the sprint file and the guide's tracker at the same time.

### Sprint 0 — Foundation → `v0.0` · ✔ Done and tagged · [sprint file](sprints/sprint-0.md)
- [x] BE-001 Repository skeleton (Must, S) — *folder scaffold is provided; push the first commit*
- [x] BE-002 Settings and mock switches (Must, S)
- [x] BE-003 Data contract `schemas.py` (Must, S) — shared
- [x] BE-004 Services with mock data (Must, M)
- [x] Emotion label list proposed · [x] Text dataset picked

### Sprint 1 — Text emotion → `v0.1` · Defense 1 · ✔ Features done, merged and tagged `v0.1` · [sprint file](sprints/sprint-1.md)
- [x] BE-005 Text dataset and EDA (Must, M)
- [x] BE-006 Text preprocessing (Must, S)
- [x] BE-007 Baseline text model, TF-IDF + LR (Must, M)
- [x] BE-008 DistilBERT fine-tuning (Must, L)
- [x] BE-009 Text model evaluation (Must, M)
- [x] BE-010 Real `analyze_text` (Must, S)

### Sprint 2 — Speech emotion → `v0.2` · ✔ Backend closed and merged into `main`; release steps open (integration day, `MOCK_SPEECH` default, tag) · [sprint file](sprints/sprint-2.md) · [retrospective](sprints/sprint-2-retrospective.md) · [hand-off to frontend](handoff-sprint-2-to-frontend.md)
- [x] BE-011 Speech dataset download (Must, M)
- [x] BE-012 Audio feature extraction (Must, M)
- [x] BE-013 Speech emotion model (Must, L)
- [x] BE-014 Speech model evaluation (Must, M)
- [x] BE-015 Real `analyze_audio` (Must, S)
- [x] BE-016 Audio auto-delete (Must, S)
- [x] BE-017 Waveform preview data (Could, S)
- [x] Retrospective · [x] Hand-off note for the frontend
- [ ] Release steps with the frontend developer: integration checklist · `MOCK_SPEECH` default · `v0.2` tag

### Sprint 3 — Risk and safety → `v0.3` · Defense 2 · [sprint file](sprints/sprint-3.md)
- [x] BE-018 Risk scoring v1 (Must, L)
- [x] BE-019 Crisis detector (Must, M)
- [ ] BE-019 Crisis detector (Must, M)
- [ ] BE-020 Risk and crisis unit tests (Should, M)
- [ ] BE-021 Text and speech fusion (Could, M)

### Sprint 4 — Supportive chatbot → `v0.4` · [sprint file](sprints/sprint-4.md)
- [ ] BE-022 Response generator (Must, M)
- [ ] BE-023 Coping suggestion bank (Must, M)
- [ ] BE-024 Follow-up logic (Should, M)

### Sprint 5 — Storage and dashboard → `v0.5` · [sprint file](sprints/sprint-5.md)
- [ ] BE-025 MySQL schema and connection (Must, M)
- [ ] BE-026 Save and fetch history (Must, M)
- [ ] BE-027 Mood summary queries (Must, M)
- [ ] BE-028 Privacy tools (Must, M)

### Sprint 6 — Integration and polish → `v1.0` · Defense 3 · [sprint file](sprints/sprint-6.md)
- [ ] BE-029 Performance and caching (Should, M)
- [ ] BE-030 End-to-end tests (Should, M)
- [ ] BE-031 Final results log (Must, S)
- [ ] Later: BE-032 Bangla text support (Could, L) — only if time remains

**Progress: 19 of 31 planned features done** (BE-001…BE-031; BE-032 is "Later").
**Progress: 18 of 31 planned features done** (BE-001…BE-031; BE-032 is "Later").
Priority: Must = project fails without it · Should = important · Could = nice to have. Size: S ≈ half a day, M = 1–2 days, L = 3+ days.

## Working with an AI assistant

1. Start every session with: *"Read `docs/backend/README.md`, `docs/shared/contract.md` and `docs/backend/sprints/sprint-N.md`."*
2. Remind it of the rules: no Streamlit code in `src/`; lazy-import heavy libraries; raise `ServiceError`; edit only your folders; no helpline numbers invented; no diagnostic wording.
3. Ask for **one feature (one BE-ID) per branch**, small diffs, with tests.
4. Never paste `.env` contents, DB passwords or real user data into an AI chat.
5. After each feature: update the checkbox in the sprint file and here.

## Daily routine

```bash
git checkout main && git pull
git checkout -b backend/BE-007-text-baseline
# work, run, test (change only files you own)
git status
git add src/text_emotion/preprocess.py            # stage specific files
git commit -m "feat(backend): add text preprocessing"
git push -u origin backend/BE-007-text-baseline
# open a Pull Request; your partner reviews; "Squash and merge"
git checkout main && git pull && git branch -d backend/BE-007-text-baseline
```

First-time repo setup (you do it): create the GitHub repo (suggested `mental-health-companion`), invite the frontend developer (Settings → Collaborators), protect `main` (PR + 1 approval, if the plan allows), create labels `backend, frontend, shared, bug, integration, contract-change`, fill the usernames in `.github/CODEOWNERS`.

Release at the end of each sprint: `git tag -a v0.1 -m "Sprint 1: text emotion (Defense 1)"` then `git push origin v0.1`.

## Definition of Done

A feature is Done only when: it works on **both** laptops after pulling `main` · merged via a reviewed PR · no secrets/datasets/models committed · it follows the contract (or the change was agreed) · your partner has seen it working · feature list and tracker updated · **for ML features, the result (accuracy, F1) is written in the results table**.

## Sprint cycle

Sprint planning (day 1) → daily check-in → integration day (last 1–2 days) → sprint review (demo, tag, update trackers, update `MOCK_*` defaults) → retrospective.

## Skills by sprint

Python (cs50.harvard.edu/python) · Git (learngitbranching.js.org) · Colab · Pandas (kaggle.com/learn/pandas) · Scikit-Learn (kaggle.com/learn/intro-to-machine-learning) · Transformers (huggingface.co/learn) · Librosa (librosa.org/doc/latest/tutorial.html) · Keras (kaggle.com/learn/intro-to-deep-learning) · pytest (docs.pytest.org) · SQL (sqlbolt.com).
