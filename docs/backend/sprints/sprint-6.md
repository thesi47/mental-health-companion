# Backend · Sprint 6 — Integration and polish

> **Context file for AI assistants and the backend developer (Shawon Islam).**
> Source: Team Workflow Guide §6, A2, A4, A5. Read `docs/shared/contract.md` too. Previous: [sprint-5.md](sprint-5.md).

| | |
|---|---|
| **Release tag** | `v1.0` — **Defense 3** |
| **Frontend focus this sprint** | UI polish, accessibility, screenshots, demo video |
| **Mock switches** | All defaults `false` in `config/settings.py` for the final release |
| **Delivered to frontend** | Stable, fast, tested services |

## Goal
The full demo runs without errors, and the results table is complete.

## Always (applies to every sprint)
- No Streamlit code in `src/`. Edit only your own folders.
- Raise `ServiceError` instead of crashing. No contract changes now unless essential (both approve).
- Never commit datasets, models, `.env`, recordings or user data.
- Git: branch `backend/BE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| BE-029 | Performance and caching | Load models once; keep reply time short | Should | M |
| BE-030 | End-to-end tests | Full pipeline tests from message to saved history | Should | M |
| BE-031 | Final results log | One table of all model results for the report and defense | Must | S |
| BE-032 | Bangla text support (future) | Only if time remains after Sprint 6 (sprint "Later", Could, L) | Could | L |

Other Sprint 6 tasks from the guide: error-handling pass; backend README; backend report chapters.

## Files you create or touch
| File | Purpose |
|------|---------|
| `src/services.py`, `src/text_emotion/predict.py`, `src/speech_emotion/predict.py` | Model caching / lazy singletons |
| `tests/backend/` | End-to-end tests |
| `docs/results/` | Final results table (and the Model Results page reads it) |
| `docs/backend/README.md` | Finish the backend README |
| `config/settings.py` | Final MOCK defaults |

## Done when
The full demo runs without errors; the results table is complete.

## Implementation notes (suggestions, not from the guide)
- **Caching without Streamlit:** load each model once per process (a module-level variable loaded on first use, or `functools.lru_cache` on a loader function). Don't use `st.cache_*` in `src/` — that is Streamlit code and breaks golden rule 2.
- Measure the time of `process_message` (first call vs later calls); report numbers in the README.
- Error-handling pass: for every service function try empty/None/huge/odd input, missing model file, DB down; each must raise a clear `ServiceError`, never a raw traceback. Check that temp audio is deleted in all paths.
- End-to-end tests: text → emotion → risk → crisis → reply → saved → `get_history`/`get_mood_summary` → `delete_user_data`. Use dummy users and a throwaway DB.
- Final results table: every model (text baseline, DistilBERT, speech) with accuracy, F1, dataset, split, date, model link; keep it in `docs/results/` in the agreed format.
- Pin dependency versions in `requirements.txt` once everything works on both laptops, and add a model download/setup section to the README.
- Fresh-clone test with the frontend developer on a second machine.
- Don't start Bangla support (BE-032) until everything above is done.

## Release
Set final MOCK defaults, review, tag `v1.0`, Defense 3. Retrospective in Part C4 of the guide.

## Status
- [ ] BE-029 · [ ] BE-030 · [ ] BE-031 · [ ] Error-handling pass · [ ] Backend README finished · [ ] Report chapters written · [ ] Fresh-clone test passed · [ ] Integration checklist all ticked · [ ] `v1.0` tagged · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/backend/sprints/sprint-6.md`. Add lazy, load-once model caching in `src/` without any Streamlit code, write end-to-end pytest tests for the full pipeline using dummy data and a throwaway DB, and audit every service function for inputs that could raise an unhandled exception instead of `ServiceError`."
