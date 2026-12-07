# Frontend · Sprint 5 — Storage and dashboard

> **Context file for AI assistants and the frontend developer (Tanvir Hasan Akash).**
> Source: Team Workflow Guide §6, B2, B4. Read `docs/shared/contract.md` too. Previous: [sprint-4.md](sprint-4.md) · Next: [sprint-6.md](sprint-6.md).

| | |
|---|---|
| **Release tag** | `v0.5` |
| **Backend focus this sprint** | MySQL schema and CRUD, save every turn, mood summary queries, anonymous IDs, `delete_user_data`, backup script |
| **Mock switch in play** | `MOCK_DB` |
| **Depends on** | Sprint 4 done; user identity method decided in Sprint 0 |

## Goal
The user picks a nickname (or gets an anonymous ID), sees a mood dashboard and history that survive an app restart, and can delete all of their data with a confirmation.

## Always (applies to every sprint)
- Import **only** from `src.services` and `src.schemas`.
- Edit only your own folders. Catch `ServiceError`. Disclaimer on every page.
- No real names or phone numbers anywhere. Never commit screenshots of real user data.
- Git: branch `frontend/FE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
get_history(user_id, days) -> list[HistoryRecord]
#   HistoryRecord: timestamp, emotion, confidence, risk_score, risk_level, source
get_mood_summary(user_id, days) -> MoodSummary
#   MoodSummary: dates [..], avg_risk [..], emotion_counts {label: n}
delete_user_data(user_id) -> bool
```
**Chart data is backend; drawing it is frontend.** Don't recompute averages in the UI.

## Files you create or touch
| File | Purpose |
|------|---------|
| `pages/2_Mood_Dashboard.py` | Trend chart, distribution chart, history table |
| `ui/charts.py` | `mood_trend_chart(summary)`, `emotion_distribution_chart(summary)` |
| `ui/session.py` | `user_id` helper (nickname or anonymous ID) |
| `pages/1_Chat.py` | Identity gate before chatting |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| FE-020 | User identity screen | Nickname or anonymous ID stored in session | Must | S |
| FE-021 | Mood trend chart | Line chart of risk or emotion over time | Must | M |
| FE-022 | Emotion distribution chart | Bar or pie chart of emotions in a date range | Must | S |
| FE-023 | History table and filter | Table of past turns with a date filter | Should | M |
| FE-024 | Delete my data | Button with confirmation that calls `delete_user_data` | Must | S |

## Needs from backend
Real `get_history`, `get_mood_summary`, `delete_user_data` (BE-026, BE-027, BE-028), anonymous ID rules, MySQL installed locally on the machine that runs the real DB.

## Done when
The dashboard updates after new messages and survives an app restart.

## Implementation notes (suggestions, not from the guide)
- Identity: ask for a nickname once, keep it in `st.session_state`, pass it as `user_id`. A browser refresh clears session state, so for "survives restart" the user must re-enter the same nickname (or whatever method was decided in Sprint 0 — follow the decision log; don't change it silently).
- Convert `MoodSummary` to a `pandas` DataFrame (`dates`, `avg_risk`) for the line chart; `emotion_counts` dict → DataFrame for the bar chart. Altair (altair-viz.github.io) or Plotly are the guide's suggestions.
- Handle empty data (new user, no history): show a friendly "No data yet — send a few messages" message instead of an empty chart or error.
- Date filter: a `days` selector (e.g. 7 / 30 / 90) passed to both `get_history` and `get_mood_summary`.
- Delete my data: two-step confirmation (button → confirmation checkbox/dialog → call). On `True`, clear session state and confirm; on `False` or `ServiceError`, show a friendly message and do **not** claim data was deleted.
- Don't show raw risk numbers without context; pair with level text.

## Out of scope
Backend DB internals, polish (Sprint 6).

## Integration day
Set `MOCK_DB=false`. Test: new user (empty state), several messages then dashboard, restart the app and reload with the same identity, date filter, delete (data really gone, empty state afterwards). Issues labelled `integration`.

## Learning resources
Altair (altair-viz.github.io) · Plotly for Python (plotly.com/python).

## Status
- [x] FE-020 · [x] FE-021 · [x] FE-022 · [x] FE-023 · [x] FE-024 · [ ] Integration checklist (`get_history`, `get_mood_summary`, `delete_user_data`) ticked · [ ] Sprint review done · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/frontend/sprints/sprint-5.md` and `docs/shared/contract.md`. Build `pages/2_Mood_Dashboard.py` using `get_mood_summary` and `get_history` from `src.services`, with chart helpers in `ui/charts.py` (Altair), a days filter, empty states, and a two-step delete-my-data button calling `delete_user_data`."
