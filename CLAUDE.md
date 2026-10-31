# Instructions for AI coding assistants (auto-loaded by Claude Code; other tools: also copy to AGENTS.md)

This repo is built by two developers, one per side. You work for **one** of them at a time. Follow this file first, every session.

## Step 1 — Know who you are working for
1. Read the file `.role` in the repo root (git-ignored, one word: `backend` or `frontend`).
2. If it does not exist, ask the user "Backend or frontend?", then create `.role` with the answer.
3. From now on you may edit **only** that side's folders:
   - **backend:** `src/` (except `schemas.py`/`services.py` need the partner's agreement), `config/settings.py`, `notebooks/`, `data/`, `models/`, `tests/backend/`, `docs/results/`, `.env.example`, `docs/backend/`
   - **frontend:** `app.py`, `pages/`, `ui/`, `assets/`, `tests/frontend/`, `docs/screenshots/`, `docs/frontend/`
   - If the task needs a change outside your side, stop and tell the user to ask their partner / open a `contract-change` Issue.

## Step 2 — Load context (always, in this order)
1. `docs/<your side>/README.md` (role, run steps, status)
2. `docs/shared/contract.md` and `docs/shared/decisions.md`
3. The **current sprint file**: the lowest-numbered `docs/<your side>/sprints/sprint-N.md` that still has unchecked items in its **Status** line.

## Step 3 — Build (when the user says "go", "continue" or "start")
1. Work through the sprint file's **Features** table in ID order. One feature = one branch (`<side>/<ID>-short-name`) = one small commit set.
2. For each feature: create/edit the files listed under "Files you create or touch", follow "Implementation notes", write the tests that prove "Done when".
3. Run the tests and, for the frontend, start the app (`streamlit run app.py`) to check it boots. Fix failures before moving on.
4. When a feature works: tick its box in the sprint file **and** in `docs/<your side>/README.md` (update the progress count), then commit with `type(area): description` (e.g. `feat(backend): add settings and mock switches`).
5. Do not start the next sprint until every Must feature in the current one is ticked and the user confirms.
6. At the end, report: what was built, what was tested, what is left, and anything you had to assume.

## Hard rules (never break)
- The frontend imports **only** from `src.services` and `src.schemas`. No TensorFlow/Transformers/Librosa/DB code in `app.py`, `pages/`, `ui/`.
- No Streamlit code (`st.*`) inside `src/`.
- Heavy libraries are imported lazily inside the real (non-mock) branch of `services.py`.
- Errors: backend raises `ServiceError` with a short human message; frontend catches it and shows a friendly message. The app must never crash.
- Disclaimer ("support tool, not a diagnosis") on every page. Risk shown with text **and** color. No diagnostic or harmful wording anywhere.
- **Never invent helpline numbers.** `config/helplines.json` is filled only with numbers the two developers verified.
- Never commit `.env`, datasets, models, recordings, passwords or real user data. Never use dummy data that looks like a real person's.
- Never push to `main`, never force-push. Only `git add` specific files you changed. Do not run `git push` or open PRs unless the user asks.
- Changing `src/schemas.py` or `src/services.py` signatures = contract change: stop and ask the user first.
- If something is ambiguous and not covered by `decisions.md`, ask one short question, or pick the simplest option and record it under "Assumptions" in `docs/shared/decisions.md`.
