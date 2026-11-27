# Sprint retrospectives

> Joint log (Part C4 of the Team Workflow Guide). One row per sprint: what went well, what did not, and **one** thing to change.
> Written together after the sprint review (about 15 minutes). The same table can be copied into `docs/Team_Workflow_Guide.docx`, Part C4.

## Sprint 0: Foundation and contract (`v0.0`)

**Draft: edit this together before treating it as final.**

| Sprint | What went well | What did not go well | One thing we will change |
|--------|----------------|----------------------|--------------------------|
| 0 | **The contract came first.** `schemas.py` and the mock services were merged early, so the frontend built the skeleton against real function names and never waited for the backend. The frontend's contract review (audio limits, the audio hand-off, a note for audio-only messages) found real gaps before any feature depended on them. <br>**Tests from day one.** 142 backend tests and the frontend boot tests check the golden rules automatically: no Streamlit in `src/`, no heavy imports in `services.py`, frontend imports only `src.services` and `src.schemas`. <br>**A risky assumption was caught early.** Checking the datasets before training showed that none has a `depressed` class, so the label was dropped now instead of after weeks of training. <br>**The review flow worked.** Nine pull requests were reviewed and merged, and `v0.0` is tagged. Both of us ran the app on our own laptops. | **The starter files and the docs disagreed.** `decisions.md` was missing from the repo, and the docs used folder names (`storage`, `risk`) that differ from the scaffold (`database`, `risk_scoring`), so the first patch failed and some code was reworked. <br>**The GitHub workflow was new and cost time.** Branches, patches, the CLI install and rebasing a stack of four pull requests took far longer than the code they carried. <br>**Decisions stayed "Proposed" until the end.** Nothing was marked Agreed until the last day; the `ERR_*` message wording and sprint length (row 13) were never settled; the wireframes are a text version only. <br>**Loose ends remain:** `CODEOWNERS` and the README team table still have placeholders, the theme loads a font from Google's servers (a privacy question for a local-only app), and the frontend trackers lagged behind the code. | **Settle decisions and fill placeholders on day 1 of each sprint, not on the last day.** At sprint planning, go through the open rows of `decisions.md` together, set each to Agreed, and fix the placeholders in the same session. |

## Carry-over into Sprint 1

- [ ] Fill in sprint length and review day (`decisions.md` row 13) and the real sprint dates.
- [ ] Replace the placeholders in `.github/CODEOWNERS` and the README team table.
- [ ] Agree the wording of the `ERR_*` messages.
- [ ] Decide whether to keep the Google Fonts import in `assets/style.css` (frontend).
- [ ] Confirm the GoEmotions license (`decisions.md`, "Dataset checks") before training.
- [ ] Wireframes: add photos or a Figma export, or accept the text version.
