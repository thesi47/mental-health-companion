# Folder Structure and Ownership

Tags: **[BE]** backend · **[FE]** frontend · **[SHARED]** both (changes need agreement).
`(S#)` = the sprint in which the file is first created. Files without `(S#)` already exist in the starter scaffold.

```
mental-health-companion/
├── README.md                    [SHARED]  project overview, how to run
├── app.py                       [FE]  (S0) Streamlit entry point, navigation
├── requirements.txt             [SHARED]  two blocks: "# backend" and "# frontend"
├── .gitignore                   [SHARED]
├── .env.example                 [BE]      template, fake values only
├── .env                                   local only, NEVER committed
│
├── .github/
│   ├── CODEOWNERS               [SHARED]  who must review which folder
│   └── pull_request_template.md [SHARED]
│
├── config/
│   ├── settings.py              [BE]  (S0) paths, thresholds, MOCK switches
│   └── helplines.json           [SHARED]  verified helpline data (placeholder now; verify by S3)
│
├── pages/                       [FE]
│   ├── 1_Chat.py                     (S1)
│   ├── 2_Mood_Dashboard.py           (S5)
│   ├── 3_Resources.py                (S3)
│   └── 4_Model_Results.py            (S1)
│
├── ui/                          [FE]  reusable interface pieces
│   ├── components.py            (S0)  disclaimer, emotion card, risk badge, tip card, banners
│   ├── charts.py                (S5)  chart drawing functions
│   └── session.py               (S1)  chat history and user id helpers
│
├── assets/                      [FE]  logo.png, style.css (S0)
│
├── src/
│   ├── __init__.py
│   ├── schemas.py               [SHARED]  (S0) data shapes (the contract)
│   ├── services.py              [SHARED]  (S0) the ONLY file the frontend imports
│   ├── mock_data.py             [BE]  (S0) fake data for mock mode
│   ├── text_emotion/            [BE]  preprocess.py, train.py, predict.py            (S1)
│   ├── speech_emotion/          [BE]  dataset.py, feature_extraction.py, train.py,
│   │                                  evaluate.py, predict.py, preview.py            (S2)
│   ├── risk_scoring/            [BE]  scorer.py, crisis_detector.py                  (S3)
│   ├── chatbot/                 [BE]  response_generator.py, suggestions.py          (S4)
│   ├── database/                [BE]  connection.py, schema.sql, crud.py             (S5)
│   └── utils/                   [BE]  audio_utils.py, privacy.py, helpers.py
│
├── data/                        [BE]  datasets, NOT in Git (.gitkeep only)
├── models/                      [BE]  trained models, NOT in Git (README.md + .gitkeep only)
├── notebooks/                   [BE]  experiments and training (backend-only: avoids merge conflicts)
│
├── tests/
│   ├── backend/                 [BE]
│   └── frontend/                [FE]
│
└── docs/
    ├── Team_Workflow_Guide.docx [SHARED]  master copy of the guide
    ├── shared/                  [SHARED]  contract.md, folder-structure.md (this file)
    ├── frontend/                [FE]      README.md + sprints/sprint-0.md … sprint-6.md (AI context)
    ├── backend/                 [BE]      README.md + sprints/sprint-0.md … sprint-6.md (AI context)
    ├── results/                 [BE]      exported metrics (csv/json) read by the UI
    └── screenshots/             [FE]
```

## What changed compared with the guide's tree

- Added `docs/frontend/` and `docs/backend/` (READMEs + one context file per sprint), and `docs/shared/` (contract and this file).
- Added `docs/Team_Workflow_Guide.docx` as the master copy the guide asks you to keep in `docs/`.
- Added `__init__.py` to `src/` and its sub-packages so imports like `from src.text_emotion.predict import ...` work.
- Added `.gitkeep` to otherwise-empty folders so Git stores them.
- Everything else (ownership tags, file names, page numbering) is unchanged from the guide.

## Ownership rules

- Edit only your own tags. For `[SHARED]` files, tell your partner first and keep the change small.
- Notebooks are backend-only (large files, hard to merge).
- `requirements.txt` has a `# backend` block and a `# frontend` block; add lines only to yours.
- `config/helplines.json` is used by the backend (crisis message) and the frontend (Resources page). Verify numbers together before Defense 2.
- Never commit: `.env`, datasets, trained models, user audio, real user messages, `__pycache__`, virtual environments.
