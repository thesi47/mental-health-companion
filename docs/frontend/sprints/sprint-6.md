# Frontend · Sprint 6 — Integration and polish

> **Context file for AI assistants and the frontend developer (Tanvir Hasan Akash).**
> Source: Team Workflow Guide §6, B2, B4. Read `docs/shared/contract.md` too. Previous: [sprint-5.md](sprint-5.md).

| | |
|---|---|
| **Release tag** | `v1.0` — **Defense 3** |
| **Backend focus this sprint** | End-to-end tests, model caching, error-handling pass, final results table, backend README |
| **Mock switches** | All `false` on both laptops for the final demo |
| **Depends on** | Sprints 0–5 done |

## Goal
A smooth, accessible, fully integrated demo. Screenshots and a 2-minute backup recording are saved. Frontend README and report chapters are written.

## Always (applies to every sprint)
- Import **only** from `src.services` and `src.schemas`.
- Edit only your own folders. Catch `ServiceError`. Disclaimer on every page.
- Never commit screenshots of real user data (use dummy data).
- Git: branch `frontend/FE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| FE-025 | UI polish and accessibility | Spacing, contrast, font size, narrow window | Should | M |
| FE-026 | Screenshots and demo video | Final screenshots for the report; 2-minute backup demo recording | Must | S |
| FE-027 | Dark mode (future) | Only if time remains after Sprint 6 (priority Could, sprint "Later") | Could | S |

Other sprint-6 tasks from the guide (no feature ID): error-state review; frontend README and report chapters (finish `docs/frontend/README.md`).

## Needs from backend
Stable, fast services (BE-029 caching, BE-030 end-to-end tests, BE-031 final results log).

## Done when
The full demo runs smoothly. Screenshots and the recording are saved in `docs/` (`docs/screenshots/`).

## Checklist for the polish pass (suggestions)
- **Contrast:** check badge, banner and text colors with the WebAIM contrast checker.
- **Font size / narrow window:** browser zoom to 150–200% and a narrow window on every page.
- **Error states:** feed each page an empty input, a bad audio file, and a simulated `ServiceError`; every case shows a friendly message, never a traceback.
- **Wording:** calm, supportive, non-diagnostic everywhere (also check the backend's replies; report issues to them).
- **Crisis banner:** still impossible to miss at every screen size.
- **Disclaimer:** present on every page.
- **Consistency:** emoji/colors for every emotion label; same terms for risk levels everywhere.
- **Performance:** use Streamlit's own caching in `ui/` only for UI work. Do **not** cache models or services in the frontend: model caching is a backend job (BE-029).

## Demo preparation
1. Fresh clone on a second machine: follow the README exactly; fix anything that doesn't work.
2. Rehearse a script that covers: text emotion → speech emotion → rising risk badge → crisis banner → coping tips → dashboard → delete my data. Use the demo-mode messages from Sprint 3.
3. Record a ~2-minute backup demo in case the live demo fails.
4. Take screenshots for the report (dummy data only) and save them in `docs/screenshots/`.

## Release
After the sprint review the backend tags `v1.0`. Retrospective in Part C4 of the guide.

## Learning resources
Streamlit app gallery (streamlit.io/gallery) for polish ideas.

## Status
- [x] FE-025 · [ ] FE-026 · [ ] Error-state review · [ ] Frontend README finished · [ ] Report chapters written · [ ] Fresh-clone test passed · [ ] Backup recording saved · [ ] Integration checklist all ticked · [ ] `v1.0` tagged · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/frontend/sprints/sprint-6.md`. Audit every file in `pages/` and `ui/` against the polish checklist: contrast, narrow window, large fonts, friendly error states, disclaimer on every page. List the problems first, then fix them in small commits. Don't touch `src/`."
