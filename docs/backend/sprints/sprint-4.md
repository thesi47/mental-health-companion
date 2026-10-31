# Backend · Sprint 4 — Supportive chatbot

> **Context file for AI assistants and the backend developer (Shawon Islam).**
> Source: Team Workflow Guide §6, A2, A4, A5. Read `docs/shared/contract.md` too. Previous: [sprint-3.md](sprint-3.md) · Next: [sprint-5.md](sprint-5.md).

| | |
|---|---|
| **Release tag** | `v0.4` |
| **Frontend focus this sprint** | Chat history, tip cards, quick replies |
| **Mock switch** | `MOCK_CHATBOT` |
| **Delivered to frontend** | Real `get_reply` and the full `process_message` |

## Goal
The chat returns a sensible reply with coping tips for every emotion, and `process_message` runs the whole pipeline.

## Always (applies to every sprint)
- No Streamlit code in `src/`. Edit only your own folders.
- Raise `ServiceError` instead of crashing. Keep names/fields stable; announce contract changes.
- **Tone:** supportive, non-diagnostic, non-harmful. This is a support tool, not a diagnosis or therapy.
- Dummy data only in tests/demos.
- Git: branch `backend/BE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
get_reply(user_id, emotion: EmotionResult, risk: RiskResult) -> BotReply
# BotReply(message: str, suggestions: list[str], follow_up: str)   # follow_up may be ""
process_message(user_id, text=None, audio_path=None) -> ChatTurn
# pipeline: emotion (text or audio) -> risk -> crisis check -> reply -> save (save becomes real in Sprint 5)
```

## Files you create or touch
| File | Purpose |
|------|---------|
| `src/chatbot/response_generator.py` | Choose a reply by emotion and risk level |
| `src/chatbot/suggestions.py` | Coping suggestion bank (breathing, grounding, journaling), grouped by emotion |
| `src/services.py` | `get_reply` real branch; `process_message` full pipeline (shared; tell frontend) |
| `tests/backend/` | Tone tests and "every emotion × every risk level has a reply" tests |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| BE-022 | Response generator | Choose a supportive reply by emotion and risk level | Must | M |
| BE-023 | Coping suggestion bank | Breathing, grounding and journaling tips grouped by emotion | Must | M |
| BE-024 | Follow-up logic | Decide when and what to ask next based on history | Should | M |

## Hand-off to frontend
Merge `get_reply` and the full `process_message` with tests, then message the frontend dev. Because the frontend renders `suggestions` as cards and `follow_up` as quick-reply buttons, keep each tip short and self-contained.

## Done when
Chat returns a sensible reply with tips for every emotion.

## Implementation notes (suggestions, not from the guide)
- Reply templates: a table keyed by (emotion, risk level) with a few variants each so replies don't repeat verbatim; pick deterministically or randomly but keep it testable (allow a seed).
- Crisis takes priority: if `crisis.is_crisis`, the reply should point to help in a calm way and not carry on as normal chatter. The banner itself is the frontend's job; the message text comes from `CrisisResult.message`.
- Tips: short, practical, safe (breathing, 5-4-3-2-1 grounding, journaling prompts, taking a break, talking to someone trusted). **No medical or diagnostic claims, no medication advice.**
- Follow-up logic: use recent history (the interim store from Sprint 3) to decide whether to ask a question, suggest a check-in, or stay quiet (`""`).
- Tone tests: a deny-list of phrases (diagnoses like "you have depression", harmful or dismissive wording) run over every template and tip; failing tests block merge.
- Coverage test: iterate all labels × all risk levels and assert a non-empty reply.
- `process_message`: handle text only, audio only, and both; empty input → `ServiceError`; order of steps as in the contract; the crisis check always runs on the text.
- Rule-based first. Do not add an LLM dependency unless you both decide to (it would be a new decision, a privacy question, and a contract-neutral change but a big one).

## Out of scope
Database persistence (Sprint 5), UI.

## Integration day
Run every emotion and risk level through the frontend; read replies and tips for tone with your partner. Update the `MOCK_CHATBOT` default; tag `v0.4`.

## Status
- [ ] BE-022 · [ ] BE-023 · [ ] BE-024 · [ ] Tone tests pass · [ ] Coverage test passes · [ ] Integration checklist (`process_message`, `get_reply`) ticked · [ ] `v0.4` tagged · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/backend/sprints/sprint-4.md` and `docs/shared/contract.md`. Implement `src/chatbot/response_generator.py` and `suggestions.py` (rule-based, templates by emotion × risk level, tips grouped by emotion) and make `services.process_message` run the full pipeline. Add pytest tests: every label × risk level has a reply, and no template contains diagnostic or harmful wording."
