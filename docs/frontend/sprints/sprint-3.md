# Frontend · Sprint 3 — Risk and safety

> **Context file for AI assistants and the frontend developer (Tanvir Hasan Akash).**
> Source: Team Workflow Guide §6, B2, B4. Read `docs/shared/contract.md` too. Previous: [sprint-2.md](sprint-2.md) · Next: [sprint-4.md](sprint-4.md).

| | |
|---|---|
| **Release tag** | `v0.3` — **Defense 2** |
| **Backend focus this sprint** | Risk formula v1, crisis detector with helpline message, unit tests, optional text+speech fusion |
| **Mock switch in play** | `MOCK_RISK` |
| **Depends on** | Sprint 1–2 done; `config/helplines.json` verified |

## Goal
Show risk clearly (badge + "why") and make the crisis banner impossible to miss. Give the user verified helplines. Have a demo mode so the defense can show a rising-risk sequence quickly.

## Always (applies to every sprint)
- Import **only** from `src.services` and `src.schemas`.
- Edit only your own folders. Catch `ServiceError`. Disclaimer on every page.
- **Risk = text and color, never color alone.** Calm, supportive wording. Crisis banner impossible to miss. Test large fonts and a narrow window.
- Git: branch `frontend/FE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
calculate_risk(user_id, latest: EmotionResult) -> RiskResult
#   score 0-1, level "low"|"moderate"|"high", trend "rising"|"steady"|"falling", reasons [str]
check_crisis(text) -> CrisisResult
#   is_crisis bool, matched [str], message str (the text to show)
# Both are already inside ChatTurn from process_message: turn.risk and turn.crisis
```

## Files you create or touch
| File | Purpose |
|------|---------|
| `ui/components.py` | `risk_badge(risk)`, `crisis_banner(crisis)`, `why_panel(risk)` |
| `pages/1_Chat.py` | Show badge, banner, expander |
| `pages/3_Resources.py` | Helplines + coping guides + disclaimer |
| `config/helplines.json` | **Shared**; read it, don't edit it alone |
| demo mode | e.g. sidebar buttons that send sample messages (put sample texts in `ui/`, dummy data only) |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| FE-012 | Risk badge | Low, moderate or high indicator with color and text | Must | S |
| FE-013 | Crisis alert banner | Prominent banner with helplines when `CrisisResult.is_crisis` is true | Must | M |
| FE-014 | Resources page | Verified helplines, coping guides and disclaimer | Must | M |
| FE-015 | Why this score panel | Expander that lists `RiskResult.reasons` | Should | S |
| FE-016 | Defense demo mode | Buttons that load sample messages for quick demos | Should | S |

## Needs from backend
Real `calculate_risk` and `check_crisis` (BE-018, BE-019), and verified `config/helplines.json`.

## Done when
A sequence of messages visibly changes the badge; crisis text triggers the banner.

## Implementation notes (suggestions, not from the guide)
- Badge: emoji/icon + the word ("Low", "Moderate", "High") + color, with a trend arrow or word (rising / steady / falling). Check contrast with the WebAIM contrast checker.
- Crisis banner: use `CrisisResult.message` as the main text (the wording is agreed by both and stored with the helplines). Render it above the chat, with `st.error` or a custom styled block; never hide it behind an expander.
- Helplines: read `config/helplines.json` with `json` directly (it is data, not backend code). **Do not hard-code numbers in the UI and never invent any.** Verify numbers together with the backend before the defense.
- Resources page: helplines, short coping guides (breathing, grounding, journaling — wording must be calm and non-diagnostic), and the disclaimer.
- Do not frame the output as a diagnosis: "Your recent messages suggest higher stress" rather than "You are depressed".
- Demo mode: dummy sample messages only (a sad sequence, a happy one, a crisis phrase). No real user data in the repo.
- If risk is `high` but `is_crisis` is false (or vice versa) show both independently; they are separate signals.

## Out of scope
Coping tip cards from the chatbot (Sprint 4), history, dashboard.

## Integration day
Set `MOCK_RISK=false`. Test: a sequence of sad messages (badge rises, "why" panel lists reasons); a neutral/happy sequence (falls); a crisis phrase (banner appears with the right helplines). Check on a narrow window and large font. Issues labelled `integration`.

## Learning resources
Accessible colors (webaim.org/resources/contrastchecker) · Basic UX principles (lawsofux.com).

## Status
- [ ] FE-012 · [ ] FE-013 · [ ] FE-014 · [ ] FE-015 · [ ] FE-016 · [ ] Helplines verified with backend · [ ] Integration checklist (`calculate_risk`, `check_crisis`) ticked · [ ] Sprint review done · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/frontend/sprints/sprint-3.md` and `docs/shared/contract.md`. Add `risk_badge`, `crisis_banner` and a 'Why this score' expander to the Chat page using `turn.risk` and `turn.crisis`, and build `pages/3_Resources.py` that reads `config/helplines.json`. Show risk with text and color. Never hard-code helpline numbers."
