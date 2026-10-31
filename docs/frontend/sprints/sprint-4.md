# Frontend · Sprint 4 — Supportive chatbot

> **Context file for AI assistants and the frontend developer (Tanvir Hasan Akash).**
> Source: Team Workflow Guide §6, B2, B4. Read `docs/shared/contract.md` too. Previous: [sprint-3.md](sprint-3.md) · Next: [sprint-5.md](sprint-5.md).

| | |
|---|---|
| **Release tag** | `v0.4` |
| **Backend focus this sprint** | Reply templates by emotion and risk, coping suggestion bank, follow-up logic, tone tests, full `process_message` pipeline |
| **Mock switch in play** | `MOCK_CHATBOT` |
| **Depends on** | Sprints 1–3 done |

## Goal
A complete conversation looks natural: the user and the bot alternate in a visible history, each reply can include coping tip cards, and follow-up suggestions appear as quick-reply buttons.

## Always (applies to every sprint)
- Import **only** from `src.services` and `src.schemas`.
- Edit only your own folders. Catch `ServiceError`. Disclaimer on every page.
- Risk = text and color. Crisis banner stays impossible to miss and must still appear even during normal chat flow.
- Git: branch `frontend/FE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
get_reply(user_id, emotion, risk) -> BotReply
#   message: str, suggestions: [str] (coping tips), follow_up: str (may be empty)
process_message(...) -> ChatTurn      # now the full pipeline; turn.reply is real
```
**The reply text is backend; the card design is frontend.** Do not rewrite or filter the bot's message in the UI.

## Files you create or touch
| File | Purpose |
|------|---------|
| `ui/session.py` | Conversation history in `st.session_state` |
| `ui/components.py` | `tip_card(tip)`, `quick_replies(follow_up)` |
| `pages/1_Chat.py` | Render history, tip cards, quick replies, layout polish |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| FE-017 | Chat history | Keep conversation in session state and show it in order | Must | M |
| FE-018 | Coping tip cards | Display `BotReply.suggestions` as cards | Must | S |
| FE-019 | Follow-up and quick replies | Buttons for suggested next actions | Should | M |

## Needs from backend
Real `get_reply` (BE-022, BE-023, BE-024) and the full `process_message`.

## Done when
A complete conversation looks natural and tips appear as cards.

## Implementation notes (suggestions, not from the guide)
- Store each turn (user message + `ChatTurn`) in session state; re-render the history top to bottom on every run. Keep the emotion card/risk badge attached to the relevant turn, not just the latest.
- `st.session_state` is per browser session and is lost on restart. That is fine here: persistence comes in Sprint 5 (backend DB).
- Quick replies: render `follow_up` as one or more buttons; clicking one feeds its text back into `process_message` as the next user message. Handle the empty-string `follow_up` (render nothing).
- Handle an empty `suggestions` list gracefully (no empty card row).
- Keep the crisis banner logic from Sprint 3 working for every turn in the history (don't hide an earlier crisis banner when new messages arrive unless the design says so; decide and note it in the decision log).
- Layout polish: consistent bubble widths, spacing, readable font size, works in a narrow window.

## Out of scope
Persistence across restarts, dashboard, delete-my-data.

## Integration day
Set `MOCK_CHATBOT=false` (and keep the earlier switches false). Test every emotion in the label list and every risk level: check the reply is present, tips render, nothing looks diagnostic or harmful (report wording problems to the backend). Test a long conversation and a very short one.

## Status
- [ ] FE-017 · [ ] FE-018 · [ ] FE-019 · [ ] Integration checklist (`process_message`, `get_reply`) ticked · [ ] Sprint review done · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/frontend/sprints/sprint-4.md` and `docs/shared/contract.md`. Keep the conversation in `st.session_state` via helpers in `ui/session.py`, render each turn in order with `st.chat_message`, show `reply.suggestions` as tip cards and `reply.follow_up` as a quick-reply button that sends its text through `process_message`. Don't modify the bot's text."
