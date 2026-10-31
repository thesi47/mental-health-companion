# Backend · Sprint 5 — Storage and dashboard

> **Context file for AI assistants and the backend developer (Shawon Islam).**
> Source: Team Workflow Guide §6, A2, A4, A5. Read `docs/shared/contract.md` too. Previous: [sprint-4.md](sprint-4.md) · Next: [sprint-6.md](sprint-6.md).

| | |
|---|---|
| **Release tag** | `v0.5` |
| **Frontend focus this sprint** | User identity, mood dashboard, history table, delete-my-data |
| **Mock switch** | `MOCK_DB` |
| **Delivered to frontend** | Real `get_history`, `get_mood_summary`, `delete_user_data` |

## Goal
History persists after restarting the app; deleting removes all of a user's rows.

## Always (applies to every sprint)
- No Streamlit code in `src/`. Edit only your own folders.
- Raise `ServiceError` instead of crashing (e.g. DB unavailable → clear message).
- Privacy: anonymous user IDs, **local** storage only, no real names or phone numbers, dummy data in tests/demos.
- Never commit `.env` (DB password), data, models, backups containing user data.
- Git: branch `backend/BE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
get_history(user_id, days) -> list[HistoryRecord]     # timestamp, emotion, confidence, risk_score, risk_level, source
get_mood_summary(user_id, days) -> MoodSummary        # dates[], avg_risk[], emotion_counts{}
delete_user_data(user_id) -> bool
# process_message now also SAVES every turn
```

## Files you create or touch
| File | Purpose |
|------|---------|
| `src/database/schema.sql` | Tables: users, sessions, emotions, risk_scores |
| `src/database/connection.py` | MySQL connection using `.env` settings |
| `src/database/crud.py` | Insert turn, fetch history, summary queries, delete user |
| `src/utils/privacy.py` | Anonymous ID helpers |
| backup script (e.g. in `src/utils/` or `notebooks/`) | Backup of the local DB (never commit the dump) |
| `config/settings.py`, `.env.example` | DB settings (fake values only in the example) |
| `src/services.py` | Real branches for the three functions; `process_message` saves each turn (shared; tell frontend) |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| BE-025 | MySQL schema and connection | `schema.sql` (users, sessions, emotions, risk_scores) and `connection.py` | Must | M |
| BE-026 | Save and fetch history | Save every turn; `get_history` by user and date range | Must | M |
| BE-027 | Mood summary queries | Daily averages and counts for dashboard charts | Must | M |
| BE-028 | Privacy tools | Anonymous user IDs and `delete_user_data` | Must | M |

Other Sprint 5 task from the guide: backup script.

## Hand-off to frontend
Merge with tests. The frontend developer needs MySQL set up on the machine where they run `MOCK_DB=false`; give them setup steps (or keep the real DB on your machine for the demo). Message them when ready.

## Done when
History persists after restarting the app; deleting removes all rows.

## Implementation notes (suggestions, not from the guide)
- Install MySQL locally, create the DB and a limited-privilege user; credentials only in `.env`.
- Store only what the contract needs: user id (anonymous), timestamp, emotion, confidence, risk score/level, source. **Prefer not to store raw message text or audio** unless you both decide otherwise; if you do store text, say so in the README and make sure `delete_user_data` removes it.
- Use parameterized queries (never string-formatted SQL).
- `delete_user_data` must remove rows from **every** table for that user, in a transaction; return `True` on success, `False`/`ServiceError` otherwise. Test it: after deleting, `get_history` returns an empty list and `get_mood_summary` returns empty arrays.
- `get_mood_summary`: group by date (daily average risk, counts per emotion) within `days`; return empty lists/dict for a new user, never `None`.
- Replace the interim recent-emotions store from Sprint 3 with the database behind the same interface.
- Pre-existing unknown user id: create on first use.
- Tests need a throwaway DB (or fixtures) — never run tests against the real user data.
- Keep `MOCK_DB=true` working so the frontend laptop doesn't need MySQL.
- Backup: a small script that dumps the local DB to a file outside the repo (or git-ignored).

## Out of scope
UI, performance tuning (Sprint 6).

## Integration day
Test with the frontend: new user, several messages, restart the app, same identity returns the history, date filters, delete (everything gone). Update the `MOCK_DB` default; tag `v0.5`.

## Learning resources
SQL and MySQL (sqlbolt.com).

## Status
- [ ] BE-025 · [ ] BE-026 · [ ] BE-027 · [ ] BE-028 · [ ] Backup script · [ ] Delete test passes · [ ] Integration checklist (`get_history`, `get_mood_summary`, `delete_user_data`) ticked · [ ] `v0.5` tagged · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/backend/sprints/sprint-5.md` and `docs/shared/contract.md`. Create `src/database/schema.sql` (users, sessions, emotions, risk_scores), `connection.py` (reads DB settings from config), and `crud.py` with parameterized queries for saving a turn, history, mood summary and deleting a user. Wire them into `services.py` behind `MOCK_DB`. Add tests using a throwaway database."
