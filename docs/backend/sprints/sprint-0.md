# Backend · Sprint 0 — Foundation and contract

> **Context file for AI assistants and the backend developer (Shawon Islam).**
> Source: Team Workflow Guide §6, A2, A4, A5. Read `docs/shared/contract.md` too. Next: [sprint-1.md](sprint-1.md).

| | |
|---|---|
| **Release tag** | `v0.0` (you tag it after the sprint review) |
| **Frontend focus this sprint** | Streamlit skeleton, wireframes, theme, disclaimer, contract review |
| **Mock switches** | Created this sprint; all default `true` |
| **Unblocks** | The frontend developer, for the whole project |

## Goal
Frontend can `import src.services`, call every contract function and receive believable fake data; the app runs on both laptops. **Never skip this sprint.**

## Always (applies to every sprint)
- Never write Streamlit code (`st.*`) inside `src/`.
- Edit only: `src/` (except `schemas.py`/`services.py`, which need agreement), `config/settings.py`, `notebooks/`, `data/`, `models/`, `tests/backend/`, `docs/results/`, `.env.example`, `docs/backend/`. Don't touch `app.py`, `pages/`, `ui/`, `assets/` without asking.
- Never crash: raise `ServiceError("clear short message")`.
- Keep function names and fields stable; announce every contract change (Issue `contract-change`).
- Mock data first, real implementation second. Lazy-import heavy libraries inside the real branch.
- Privacy: anonymous IDs, local storage only, dummy data in tests/demos, delete temp audio right after analysis.
- Never commit `.env`, datasets, models, recordings or passwords.
- Git: branch `backend/BE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Files you create or touch
| File | Purpose |
|------|---------|
| repo, `.gitignore`, `.env.example`, `.gitkeep` files | Already in the starter scaffold; push the first commit |
| `requirements.txt` | Keep the `# backend` block yours |
| `config/settings.py` | Reads `.env`: paths, thresholds, `MOCK_TEXT/SPEECH/RISK/CHATBOT/DB` |
| `src/schemas.py` | **Shared.** Dataclasses for the 7 shapes |
| `src/services.py` | **Shared.** All 10 contract functions, mock-aware |
| `src/mock_data.py` | Realistic fake values for every shape |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| BE-001 | Repository skeleton | Folder structure, `.gitignore`, `.env.example`, `.gitkeep`, `requirements.txt` | Must | S |
| BE-002 | Settings and mock switches | `config/settings.py` reads paths, thresholds and `MOCK_*` from `.env` | Must | S |
| BE-003 | Data contract (`schemas.py`) | `EmotionResult`, `RiskResult`, `CrisisResult`, `BotReply`, `ChatTurn`, `HistoryRecord`, `MoodSummary`; agreed with frontend (shared file) | Must | S |
| BE-004 | Services with mock data | `services.py` exposes every contract function and returns realistic fake data while mock is on | Must | M |

## Tasks (from the tracker)
- [ ] **BT-001** Create GitHub repo, add partner, add `.gitignore` — `main` (initial commit)
- [ ] **BT-002** Create folder structure with `.gitkeep` files — `backend/repo-skeleton`
- [ ] **BT-003** Write `settings.py` and `.env.example` — `backend/settings`
- [ ] **BT-004** Draft `schemas.py` and send for review — `shared/contract-v1`
- [ ] **BT-005** Write `services.py` with mock data — `backend/services-mock`

Other Sprint 0 items from the guide: propose the emotion label list; pick the text dataset.

## Hand-off to frontend
Contract + mock services merged to `main`. Tell the frontend developer (message or Issue comment).

## Done when
Frontend can import `services` and receive fake data; the app runs on both laptops.

## Implementation notes (suggestions, not from the guide)
- GitHub setup (guide §4.1): create the repo (suggested name `mental-health-companion`), invite the frontend dev under Settings → Collaborators, enable branch protection (PR + 1 approval) if the plan allows, create labels `backend, frontend, shared, bug, integration, contract-change`, fill CODEOWNERS usernames.
- `settings.py`: load `.env` with `python-dotenv`; parse booleans explicitly (`"true"` → `True`); expose constants like `MOCK_TEXT`. Defaults live here and are updated at each sprint review.
- Use `@dataclass` as in the guide's example. Define **`ServiceError`** where the frontend can import it (`src/schemas.py` or re-exported by `src/services.py`) — the guide leaves this open (see contract.md).
- `services.py` pattern: `if MOCK_X: return mock...; from src.module import real_fn  # lazy; return real_fn(...)`. Lazy imports keep the frontend laptop free of TensorFlow/Transformers.
- Make mock values vary a little by input (e.g. keyword → emotion) so the frontend can demo different states (every emotion, every risk level, a crisis flag). Mock data must also include a crisis example and a high-risk example.
- `process_message` in mock mode builds a full `ChatTurn` from mock parts.
- Make a short list of common `ServiceError` messages (empty text, empty audio, wrong file type, too-long audio, DB unavailable) and agree the wording with the frontend.
- Propose the label mapping: dataset labels (e.g. sadness, joy, anger, fear) → project labels (e.g. happy, sad, stressed, angry, depressed, neutral). **Risk to check early:** public emotion datasets often lack "stressed" and "depressed" classes; decide whether to merge classes, add a second dataset, or drop labels, and record the decision.
- Candidate text datasets are **not decided in the guide**; shortlist two or three, check license and label set, and record the choice (decision log).

## Out of scope
Training, real predictions, database.

## Learning resources
Python basics (cs50.harvard.edu/python) · Git (learngitbranching.js.org) · Google Colab and notebooks (colab.research.google.com).

## Status
- [ ] BE-001 · [ ] BE-002 · [ ] BE-003 · [ ] BE-004 · [ ] Frontend approved contract · [ ] Label list proposed · [ ] Text dataset picked · [ ] Sprint review done · [ ] `v0.0` tagged · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/backend/sprints/sprint-0.md` and `docs/shared/contract.md`. Create `config/settings.py` (reads `.env`, MOCK switches), `src/schemas.py` (7 dataclasses + ServiceError), `src/mock_data.py`, and `src/services.py` with all 10 contract functions returning mock data when their MOCK switch is on and lazy-importing the real implementation otherwise. No Streamlit code."
