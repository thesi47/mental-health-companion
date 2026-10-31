# Frontend · Sprint 0 — Foundation and contract

> **Context file for AI assistants and the frontend developer (Tanvir Hasan Akash).**
> Source: Team Workflow Guide §6, B2, B4. Read `docs/shared/contract.md` too. Next: [sprint-1.md](sprint-1.md).

| | |
|---|---|
| **Release tag** | `v0.0` (skeleton, contract, mock app) |
| **Backend focus this sprint** | Repo, settings, schemas, services with mock data, dataset choice |
| **Mock switches in play** | All `MOCK_*` = `true`. Nothing real exists yet. |
| **Depends on** | Backend merging the contract + mock services (BE-001…BE-004) |

## Goal
Be able to open the app on both laptops, see every page in the menu with the disclaimer, and approve the contract. After this sprint you are never blocked by the backend because mock data exists.

## Always (applies to every sprint)
- Import **only** from `src.services` and `src.schemas`. Never TensorFlow, Transformers, Librosa or DB code in `app.py`, `pages/`, `ui/`.
- Edit only `app.py`, `pages/`, `ui/`, `assets/`, `tests/frontend/`, `docs/screenshots/`, `docs/frontend/`. For anything else, open an Issue (`contract-change` for contract changes).
- Catch `ServiceError` and show a friendly message; never let the app crash.
- Disclaimer ("support tool, not a diagnosis") visible on every page.
- Risk = text **and** color. Calm, supportive wording. Crisis banner impossible to miss. Test large fonts and a narrow window.
- Git: never work on `main`; branch `frontend/FE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Files you create or touch
| File | Purpose |
|------|---------|
| `app.py` | Streamlit entry point + navigation |
| `pages/1_Chat.py`, `2_Mood_Dashboard.py`, `3_Resources.py`, `4_Model_Results.py` | Empty pages (title + placeholder + disclaimer) |
| `ui/components.py` | First component: `disclaimer()` |
| `assets/style.css`, `assets/logo.png` | Theme |
| `docs/` wireframes | Photos or Figma export |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| FE-001 | Streamlit skeleton | `app.py` with navigation and empty pages; runs with `streamlit run app.py` | Must | S |
| FE-002 | Wireframes | Sketch every page on paper or Figma before coding; save photos in `docs/` | Must | S |
| FE-003 | Theme and assets | Logo, colors, `style.css` | Should | S |
| FE-004 | Disclaimer banner | Reusable component on every page: support tool, not a diagnosis (`ui/components.py`) | Must | S |

## Tasks (from the tracker)
- [ ] **FT-001** Clone repo, run a hello Streamlit page — `frontend/hello-app`
- [ ] **FT-002** Sketch wireframes of all pages — `docs/wireframes`
- [ ] **FT-003** Create `app.py` navigation and empty pages — `frontend/skeleton`
- [ ] **FT-004** Theme, logo and `style.css` — `frontend/theme`
- [ ] **FT-005** Disclaimer component — `frontend/disclaimer`
- [ ] **FT-006** Review `schemas.py` and approve or comment — `shared/contract-v1` (review)

## Needs from backend
Contract + mock services merged to `main` (BE-003, BE-004). Until then, build navigation and layout with no service calls.

## Your part of the Sprint 0 decisions (see contract.md)
- Risk levels and colors (you choose colors; text always shown too).
- Review the proposed emotion label list, because you pick emojis and colors per label.
- Agree audio limits, user identity method, `ServiceError` location, audio hand-off path, `docs/results/` file format.
- Agree wording of common error messages with the backend.

## Done when
App opens on both laptops with all pages in the menu and the disclaimer visible. Contract reviewed and approved.

## Implementation notes (suggestions, not from the guide)
- Streamlit multipage: `app.py` is the entry; files in `pages/` appear in the sidebar sorted by their numeric prefix.
- Load `assets/style.css` once in `app.py` and inject it with `st.markdown(..., unsafe_allow_html=True)`.
- Make the disclaimer a function in `ui/components.py` and call it at the top of every page so it can be changed in one place.
- Keep a placeholder list of emotion → emoji/color in `ui/components.py` so Sprint 1's emotion card is a small step.

## Out of scope
Any real service call, chat logic, charts, audio.

## Git and release
Branches `frontend/FE-001-skeleton`, `frontend/FE-003-theme`, etc. Backend tags `v0.0` after sprint review.

## Learning resources
Python basics (cs50.harvard.edu/python) · Git (learngitbranching.js.org) · Streamlit docs (docs.streamlit.io) · Wireframing (figma.com, free plan).

## Status
- [ ] FE-001 · [ ] FE-002 · [ ] FE-003 · [ ] FE-004 · [ ] Contract approved · [ ] Sprint review done · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/frontend/sprints/sprint-0.md` and `docs/shared/contract.md`. Create `app.py` with Streamlit multipage navigation and four empty pages in `pages/`, each showing a reusable `disclaimer()` from `ui/components.py`. Follow the golden rules; do not import anything from `src` yet."
