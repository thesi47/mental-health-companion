# Docs hand-off: you own the documentation from now on

Written on 2026-12-01 for Shawon. From now on you are in charge of the `.md` files and the other documents. This note says what to update now and gives a rule you can paste into the instruction files for your AI assistant. Delete this note when you are done with it.

## 1. What to update now

I ticked the BE-018 and BE-019 boxes and wrote their `decisions.md` lines in those two commits. BE-020, the retrospective and the release state are left for you.

| File | What to change |
|------|----------------|
| `docs/backend/README.md` | Tick BE-020 (Should, M). Progress becomes **20 of 31**. Update the "Right now" paragraph (Sprint 3: scorer, detector and tests done and pushed; waiting for the helplines, the integration day, the `MOCK_RISK` default and `v0.3`). Add the Sprint 3 retrospective link. |
| `docs/backend/sprints/sprint-3.md` | In **Status**: tick BE-020. Leave BE-021 unticked and write "skipped, replaced by the transcription plan" if you agree. Leave `helplines.json` verified, integration checklist, Defense 2 and `v0.3` unticked until they happen. |
| `docs/shared/decisions.md` | Add one dated line under "Assumptions" for BE-020 (the `07` script and its tests, no contract change), and one for BE-021 (skipped in Sprint 3; transcription planned instead). Row 13 (sprint length and review day) is still open. |
| `README.md` (root, shared) | The roadmap table is behind: Sprint 2 still says "Not started" (merged; release steps open) and Sprint 3 will need a row update at its review. Tell Akash because it is a shared file. |
| `docs/shared/decisions.md` (correction) | My BE-019 line says the crisis detector matches "36 phrases". The correct number is **35** (`len(CRISIS_PHRASES)`). Fix it in that line. |
| `docs/shared/retrospective.md` | All retrospectives now live in this one file (Sprint 3 moved here from its own file). Read the Sprint 3 and Sprint 4 sections, edit them together with Akash, then remove the word "Draft". |

Akash's files are his: his trackers (`docs/frontend/README.md` says 10 of 26, `docs/frontend/sprints/sprint-3.md` has FE-012 to FE-016 unticked and `sprint-2.md` has "Tested with real `analyze_audio`" unticked) are behind his finished code. Ask him to update them.

## 2. A rule for your AI assistant

`CLAUDE.md` and `AGENTS.md` are shared files, so changing them needs Akash's agreement. This is the text I suggest adding to both, under "Hard rules":

> - **Documentation is owned by the backend developer (Shawon).** Do not create or edit `.md` files or other documents (README files, sprint files, `decisions.md`, retrospectives, trackers) unless the user asks for that specific change in the current request. After a feature, do not tick boxes or change progress counts. Instead, end your report with a short "Docs to update" list that names each file and the exact change, and let the user make it. Code comments and docstrings are part of the code and stay with the code.

If you would rather keep the current rule, where the assistant ticks boxes itself, leave `CLAUDE.md` and `AGENTS.md` as they are. Either way, I will stop editing docs in this session unless you ask.

## 3. Something to remember for the report

Two sentences you can reuse, so the caveats are never lost:

- The speech model scores 0.538 accuracy and 0.512 macro-F1, speaker-independent on acted speech; real microphone audio is expected to score lower.
- The risk score and the crisis phrase list are design choices tested on dummy sequences, not clinically validated, and the app is a support tool, not a diagnosis.
