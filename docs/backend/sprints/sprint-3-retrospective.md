# Sprint 3 retrospective · Risk and safety (backend)

**Draft: edit this together before treating it as final.** Written on 2026-12-01 at the end of the backend work. The three pull requests (BE-018, BE-019, BE-020) are pushed as stacked branches and not merged yet. The joint release steps are listed at the end.

## What we delivered

| ID | Result |
|----|--------|
| BE-018 | Risk scorer v1 (`src/risk_scoring/scorer.py`): a weighted, time-decayed score over the user's recent check-ins, with level, trend and short reasons. |
| BE-019 | Crisis detector (`src/risk_scoring/crisis_detector.py`): 35 phrases matched as whole words on normalised text, independent of the emotion model. The message comes from `config/helplines.json`, or from a calm built-in text while that file is empty. |
| BE-020 | Tests and a script for the integration day: the rising, falling and crisis sequences run through `process_message` (`notebooks/07_risk_integration_check.py`, tested in `tests/backend/test_risk_integration_check.py`). |
| Helplines | `config/helplines.json` now holds two researched candidates for Bangladesh (Kaan Pete Roi and the 999 emergency service) and the draft crisis message, on branch `shared/helplines-candidates`. Both entries are marked `"verified": false`, so the app does not show them until both developers check each number. |
| BE-021 | **Not done.** It is a Could; text and speech fusion was left out of this sprint. The transcription idea (see "Decisions that carry forward") would replace it. |

No signature in `schemas.py` or `services.py` changed; the real functions plug in at the places that were prepared in Sprint 0.

## Numbers

These come from dummy sequences, not from real users, and the weights are a design choice, not a clinically validated model.

| Sequence | Result |
|----------|--------|
| One sad message (confidence 0.8) | score 0.51, moderate |
| Five sad messages in a row | score rises to 0.76 by the fourth message, level high |
| Four sad, then five happy messages | falls from 0.76 to 0.37, level low; trend reads "falling" on the way down |
| One speech result alone, any label | stays low (speech counts half and is pulled toward neutral) |
| Every crisis phrase in the list | flagged; a crisis flag always shows risk "high" |
| Twelve harmless sentences (such as "I'm dying to see that movie") | not flagged |

Tests: 362 passed and 15 skipped on the assistant's workspace (Python 3.13, no TensorFlow or Librosa installed). Run `pytest tests/backend` on your Python 3.12 machine as well; the skipped tests need the heavy libraries.

## Review

| What went well | What did not go well | One thing to change |
|----------------|----------------------|---------------------|
| The contract held again: the real scorer and detector replaced the mocks without changing a signature or a frontend file. | The helplines were left to the end again. The country (Bangladesh) was only assumed, the numbers came from public web pages and could not be checked against the organisations' own sites from the assistant's workspace, and the message wording is still a draft. | Decide the helplines questions on day 1 of the next sprint with Akash and write the answers down (same lesson as Sprint 0: settle open decisions early). |
| The contract held again: the real scorer and detector replaced the mocks without changing a signature or a frontend file. | `config/helplines.json` is still empty. The country, the numbers, who verifies them and the final message wording were never decided, so the crisis message is a placeholder. | Decide the helplines questions on day 1 of the next sprint with Akash and write the answers down (same lesson as Sprint 0: settle open decisions early). |
| The crisis check does not depend on any model, so it works with `MOCK_TEXT` on and when the emotion model is wrong. | The phrase list is my own starting point. No mental-health professional has reviewed it, and it has known false alarms (figures of speech) and misses (indirect wording). | Ask the supervisor to review the phrase list and the message wording before the defense, and say in the report that it is a safety net, not a detector of all risk. |
| Tuning on example sequences gave numbers that can be explained in the report: heaviness per emotion, a 24-hour half-life, a bonus for sustained heaviness, speech at half weight. | One of my own tests asserted too much (that the trend still says "falling" on the last recovery step). The scorer was right, the test was wrong, and it was fixed. | Write tests from the sprint's "Done when", not from the exact numbers a first run printed. |
| The integration script (`07`) lets the two of you check the demo sequences in one command, in mock and real mode. | Two old tests in `test_services.py` expected "feature not ready" for the risk functions and had to be removed when the real code arrived. | When a mock switch gets a real implementation, search the older tests for its "not ready" case in the same change. |
| Frontend work for risk and safety (FE-012 to FE-016) was already merged, so integration needs no new frontend code. | The stop hook kept reporting "unpushed commits" for branches that were already on the remote. The clone was shallow and single-branch, so git could not link the local branch to the remote one. | If the hook warns again, compare `git rev-parse HEAD` with `git ls-remote origin <branch>` before pushing again. |

## Decisions that carry forward

- Speech stays a weak signal (about 54 % accurate, acted speech). It counts half as much as text in the risk score and never raises the level alone. Accuracy work on the speech model stops here.
- **Transcription plan (replaces BE-021, not built yet):** for a voice message, run speech-to-text in parallel with the speech model, then pass the transcript through `analyze_text` and `check_crisis`, and combine the two emotion results with text weighted higher. The transcript lives in memory for one turn and is never stored (decision 12). It also closes the gap that voice-only messages are not scanned for crisis phrases. Showing the transcript in the chat needs one new optional field on `ChatTurn`: a contract change that both developers must agree. The speech-to-text model and its download have not been tested yet, and the plan covers English only.
- The risk score reads the interim in-memory history until Sprint 5; the database replaces it without changing `calculate_risk`.
- Thresholds stay at 0.40 and 0.70; they can be tuned again when real demo data exists.

## Still open (joint steps, not backend code)

- [ ] Verify the helplines together: `config/helplines.json` (branch `shared/helplines-candidates`) holds Kaan Pete Roi (09612119911, 3pm-3am according to one source) and 999, both `"verified": false`. Call or open each organisation's own site, then set `"verified": true` per entry, confirm Bangladesh is the right region, and agree the final crisis message wording. Never add a number that is not checked.
- [ ] Integration day with the frontend developer: run `python notebooks/07_risk_integration_check.py` (mock, then with `MOCK_RISK=false`), then try the three demo sequences in the app.
- [ ] After that: set the `MOCK_RISK` default in `config/settings.py` (tiny PR), merge, tag `v0.3`. Not done, and nothing was ticked for it.
- [ ] Carried over from Sprint 2, still open: integration day for audio, the `MOCK_SPEECH` default and the `v0.2` tag.
- [ ] Ask the supervisor to review the crisis phrase list, and about the TESS no-derivatives license.
- [ ] Put the scoring formula, the weights and the "design choice, not validated" caveat into the report.
- [ ] Decide whether the transcription work is Sprint 4 or later, and agree the `ChatTurn` field with Akash if the transcript should be shown.
