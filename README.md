# AI-Based Mental Health Companion

A Streamlit app that reads a user's **text** and **voice**, detects their emotion, tracks an emotional-risk trend over time, flags crisis language with verified helplines, and replies with supportive, non-diagnostic coping suggestions. Final-year project, Dhaka City College (CSE).

> **This is a support tool, not a diagnosis or a replacement for professional help.** If someone is in danger, they should contact local emergency services or a verified helpline (see the Resources page once built).

## Team

| Role | Name | GitHub | Guide |
|------|------|--------|-------|
| Backend developer | Shawon Islam | @_fill in_ | [docs/backend/README.md](docs/backend/README.md) |
| Frontend developer | Tanvir Hasan Akash | @_fill in_ | [docs/frontend/README.md](docs/frontend/README.md) |

## How the project is split

> If the user can **see or click** it → **frontend**. If it **thinks, predicts, calculates, remembers or stores** → **backend**.

The two halves talk only through a small **contract**: `src/services.py` (functions) and `src/schemas.py` (data shapes). Each side owns its own folders. While a backend feature is unfinished, a **mock switch** in your local `.env` makes `services.py` return fake data, so nobody is blocked.

Read: [docs/shared/contract.md](docs/shared/contract.md) · [docs/shared/folder-structure.md](docs/shared/folder-structure.md) · [docs/Team_Workflow_Guide.docx](docs/Team_Workflow_Guide.docx)

## Quick start

```bash
git clone <repository-url>
cd mental-health-companion
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env   (never commit .env)
streamlit run app.py
```

Keep every `MOCK_*` switch `true` until the matching backend feature is released and you have downloaded its model (links in [models/README.md](models/README.md)).

> **Current state:** only the scaffold exists. `app.py` and the `src/` code are created in Sprint 0, so `streamlit run app.py` will not work until the frontend's FE-001 and the backend's BE-001…BE-004 are merged.

## Roadmap and status

Seven sprints (0–6); each ends with a working, demo-able increment and a Git tag. Status mirrors the trackers in the Team Workflow Guide; update the boxes at each sprint review.

| Sprint | Theme | Backend | Frontend | Tag | Status |
|--------|-------|---------|----------|-----|--------|
| 0 | Foundation and contract | Repo, settings, schemas, mock services, dataset choice | Streamlit skeleton, wireframes, theme, disclaimer | `v0.0` | ☐ Not started |
| 1 | Text emotion | Dataset, baseline, DistilBERT, evaluation, real `analyze_text` | Chat page, emotion card, error states, results page | `v0.1` · **Defense 1** | ☐ Not started |
| 2 | Speech emotion | Librosa features, TensorFlow model, real `analyze_audio`, audio deletion | Audio upload/record, preview, validation | `v0.2` | ☐ Not started |
| 3 | Risk and safety | Risk scoring, crisis detector, tests | Risk badge, crisis banner, Resources page, demo mode | `v0.3` · **Defense 2** | ☐ Not started |
| 4 | Supportive chatbot | Reply generator, coping tips, follow-up logic | Chat history, tip cards, quick replies | `v0.4` | ☐ Not started |
| 5 | Storage and dashboard | MySQL, CRUD, mood summary, privacy tools | Identity, mood dashboard, history, delete-my-data | `v0.5` | ☐ Not started |
| 6 | Integration and polish | End-to-end tests, caching, final results table | UI polish, accessibility, screenshots, demo video | `v1.0` · **Defense 3** | ☐ Not started |

Sprint dates are not set yet. Fill them in once the defense dates are known (count back from the defenses, same sprint length every time) in the sprint calendar of the guide.

## Per-developer context (also for AI assistants)

| | Backend | Frontend |
|--|---------|----------|
| Guide | [docs/backend/README.md](docs/backend/README.md) | [docs/frontend/README.md](docs/frontend/README.md) |
| Sprint files | [docs/backend/sprints/](docs/backend/sprints/) | [docs/frontend/sprints/](docs/frontend/sprints/) |

When using an AI assistant, give it your sprint file **and** `docs/shared/contract.md`.

## Git rules in 30 seconds

- `main` always works. **Never push to `main`, never `git push --force`.**
- Branches: `backend/<name>`, `frontend/<name>`, `shared/<name>`, `docs/<name>`, `hotfix/<name>`; include the feature ID, e.g. `backend/BE-007-text-baseline`.
- Commit messages: `type(area): short description` — e.g. `feat(frontend): add emotion card`.
- One small PR per feature, reviewed by your partner within 24 hours, then **Squash and merge**.
- Contract files (`src/schemas.py`, `src/services.py`) need both people's approval.
- Never commit `.env`, datasets, trained models, user audio or real user data.

## Privacy

Anonymous or nickname IDs only (no real names or phone numbers); data stored locally; temporary audio deleted right after analysis; the user can delete all their data; demos and tests use dummy data only.

## License

_Not chosen yet._
