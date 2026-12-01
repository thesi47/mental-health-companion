# Backend · Sprint 3 — Risk and safety

> **Context file for AI assistants and the backend developer (Shawon Islam).**
> Source: Team Workflow Guide §6, A2, A4, A5. Read `docs/shared/contract.md` too. Previous: [sprint-2.md](sprint-2.md) · Next: [sprint-4.md](sprint-4.md).

| | |
|---|---|
| **Release tag** | `v0.3` — **Defense 2** |
| **Frontend focus this sprint** | Risk badge, crisis banner, Resources page, "why this score" panel, demo mode |
| **Mock switch** | `MOCK_RISK` |
| **Delivered to frontend** | Real `calculate_risk` and `check_crisis`; verified `config/helplines.json` |

## Carried over from Sprint 2 (prepared 2026-11-27)
Sprint 2 is finished on the backend ([retrospective](sprint-2-retrospective.md), [hand-off note](../handoff-sprint-2-to-frontend.md)). Three joint steps are still open and do **not** block this sprint; do them when the frontend developer is ready, in this order: integration day for audio (`python notebooks/06_audio_integration_check.py`, then the microphone), the `MOCK_SPEECH` default in a tiny PR, the `v0.2` tag after the merge.

What already exists for this sprint:
- `services.calculate_risk` and `services.check_crisis` have mock versions; the real ones plug in at the same place, with the same signatures (lazy import, as for text and speech). In mock mode a crisis flag raises the risk to at least the high threshold and adds a reason (decision of 2026-11-02); keep that behaviour in the real version.
- The interim history store `src/database/interim_history.py` (decisions 11 and 12) already keeps per user the emotion, confidence, risk score and level, source and time (never the text or audio). The real scorer reads its recent records; Sprint 5 swaps it for MySQL without changing `calculate_risk`.
- Thresholds are placeholders in `config/settings.py` (`RISK_MODERATE_THRESHOLD=0.40`, `RISK_HIGH_THRESHOLD=0.70`); tune them on example sequences and write the values in the decision log.
- The five labels are `happy, sad, stressed, angry, neutral`. Speech results come with `source="speech"` and are only about 54 % accurate (acted speech), so give them a lower weight than text and use the confidence, not only the label. `stressed` is the weakest speech class (F1 0.44).

To decide with your partner before coding (write the answers in `docs/shared/decisions.md`):
1. Which country or region the helplines are for, who checks each number, and the exact crisis message wording. `config/helplines.json` stays empty until both of you have verified every entry; never invent a number.
2. Whether to do BE-021 (text and speech fusion). It is a Could: skip it if time is short and say so in the report.

The speech material for the report is ready in `docs/results/` (`speech_models.csv`, confusion matrices, per-class tables, waveform and MFCC plots). Quote the scores as speaker-independent on acted speech.

## Goal
A sequence of sad messages raises the risk score; crisis phrases trigger the crisis flag with the helpline message.

## Always (applies to every sprint)
- No Streamlit code in `src/`. Edit only your own folders (`config/helplines.json` is shared: change it together).
- Raise `ServiceError` instead of crashing. Keep names/fields stable; announce contract changes.
- Dummy data only in tests and demos. Never commit secrets, datasets, models.
- **Safety wording:** no diagnostic or harmful language anywhere in outputs. This is a support tool, not a diagnosis.
- Git: branch `backend/BE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
calculate_risk(user_id, latest: EmotionResult) -> RiskResult
# RiskResult(score 0-1, level "low"|"moderate"|"high", trend "rising"|"steady"|"falling", reasons: list[str])
check_crisis(text: str) -> CrisisResult
# CrisisResult(is_crisis: bool, matched: list[str], message: str)
```
`process_message` must fill `risk` and `crisis` from these when `MOCK_RISK` is off.

## Files you create or touch
| File | Purpose |
|------|---------|
| `notebooks/` | Experiments with example message sequences to tune weights |
| `src/risk_scoring/scorer.py` | Risk formula v1 |
| `src/risk_scoring/crisis_detector.py` | Phrase/keyword crisis check |
| `config/helplines.json` | Verified helplines + crisis message wording (**shared**) |
| `config/settings.py` | Thresholds, weights, time window |
| `tests/backend/` | Unit tests for scorer and crisis detector |
| `src/services.py` | Wire the two functions (shared; tell frontend) |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| BE-018 | Risk scoring v1 | Weighted formula over recent emotions in a time window; returns `RiskResult` with reasons | Must | L |
| BE-019 | Crisis detector | Keyword and phrase check; `CrisisResult` with helpline message from `config/helplines.json` | Must | M |
| BE-020 | Risk and crisis unit tests | Example sequences prove the score rises and falls as expected | Should | M |
| BE-021 | Text and speech fusion | Combine both emotion results when a user sends both | Could | M |

## Hand-off to frontend
Merge both functions with tests → confirm the helplines file is verified (both developers) → message the frontend dev.

## Done when
A sequence of sad messages raises the score; crisis phrases trigger the flag.

## Implementation notes (suggestions, not from the guide)
- **History source before Sprint 5:** the database does not exist yet, so risk needs an interim store of recent emotions per `user_id` (e.g. an in-memory structure behind a small interface). Design it so Sprint 5 can swap it for the DB without changing `calculate_risk`'s signature. Note the choice in the decision log.
- Formula v1: assign each emotion a weight (negative emotions high, positive low), weight recent events more (time window + decay), combine with `confidence`, clamp to 0–1, map to levels with thresholds in `settings.py`. Compute `trend` from the comparison of recent vs earlier window. Fill `reasons` with short human-readable strings (the UI shows them in the "Why this score" panel; no diagnostic language).
- Document the weights and thresholds; they are a design choice and a talking point for the report.
- Crisis detector: normalize text (lowercase, punctuation), match a phrase list stored in code/config; return the matched phrases and the message from `config/helplines.json`. Prefer **recall over precision** (a false alarm is better than a miss) but test for obvious false positives. Never log or store matched crisis text beyond what the app design allows.
- **Do not invent helpline numbers.** Fill `helplines.json` only with numbers verified together; the file is currently a placeholder.
- Crisis check works independently of the emotion model: it must still trigger when `MOCK_TEXT` is on or the model is wrong.
- Tests: rising sequence → higher score; recovery sequence → lower; empty history → defined default; each crisis phrase triggers; harmless sentences don't.
- Optional fusion (BE-021): average or weight `EmotionResult`s when both text and audio exist. Skip if time is short; it is a Could.

## Out of scope
Reply generation, coping tips, database.

## Integration day
Run the demo sequences with the frontend (rising, falling, crisis). Update the `MOCK_RISK` default; tag `v0.3`; Defense 2.

## Learning resources
Testing with pytest (docs.pytest.org).

## Status
- [x] BE-018 · [x] BE-019 · [ ] BE-020 · [ ] BE-021 (optional) · [ ] `helplines.json` verified · [x] Weights/thresholds documented · [ ] Integration checklist (`calculate_risk`, `check_crisis`) ticked · [ ] Defense 2 · [ ] `v0.3` tagged · [ ] Retrospective written
- [x] BE-018 · [ ] BE-019 · [ ] BE-020 · [ ] BE-021 (optional) · [ ] `helplines.json` verified · [x] Weights/thresholds documented · [ ] Integration checklist (`calculate_risk`, `check_crisis`) ticked · [ ] Defense 2 · [ ] `v0.3` tagged · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/backend/sprints/sprint-3.md` and `docs/shared/contract.md`. Implement `src/risk_scoring/scorer.py` (weighted recent emotions over a time window, returns RiskResult with level, trend and reasons) and `crisis_detector.py` (phrase match → CrisisResult using `config/helplines.json`). Add pytest tests with example sequences. Don't invent helpline numbers."
