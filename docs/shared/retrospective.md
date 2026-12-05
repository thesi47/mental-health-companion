# Project retrospectives

> One file for the whole project (Part C4 of the Team Workflow Guide). One section per sprint, newest at the bottom: what was delivered, the numbers, what went well, what did not, and **one** thing to change per row. Written together after each sprint review (about 15 minutes). The last section is for the whole-project retrospective, to be written after Sprint 6.
> A section marked **Draft** is still to be edited together before it counts as final.

| Sprint | Theme | Tag | Retrospective |
|--------|-------|-----|---------------|
| 0 | Foundation and contract | `v0.0` | Draft |
| 1 | Text emotion | `v0.1` | Not written yet (facts collected) |
| 2 | Speech emotion | `v0.2` | Written (backend) |
| 3 | Risk and safety | `v0.3` | Draft (backend) |
| 4 | Supportive chatbot | `v0.4` | Draft (backend) |
| 5 | Storage and dashboard | `v0.5` | Not started |
| 6 | Integration and polish | `v1.0` | Not started |
| All | Whole project | | To write after Sprint 6 |

---

## Sprint 0: Foundation and contract (`v0.0`)

**Draft: edit this together before treating it as final.**

| Sprint | What went well | What did not go well | One thing we will change |
|--------|----------------|----------------------|--------------------------|
| 0 | **The contract came first.** `schemas.py` and the mock services were merged early, so the frontend built the skeleton against real function names and never waited for the backend. The frontend's contract review (audio limits, the audio hand-off, a note for audio-only messages) found real gaps before any feature depended on them. <br>**Tests from day one.** 142 backend tests and the frontend boot tests check the golden rules automatically: no Streamlit in `src/`, no heavy imports in `services.py`, frontend imports only `src.services` and `src.schemas`. <br>**A risky assumption was caught early.** Checking the datasets before training showed that none has a `depressed` class, so the label was dropped now instead of after weeks of training. <br>**The review flow worked.** Nine pull requests were reviewed and merged, and `v0.0` is tagged. Both of us ran the app on our own laptops. | **The starter files and the docs disagreed.** `decisions.md` was missing from the repo, and the docs used folder names (`storage`, `risk`) that differ from the scaffold (`database`, `risk_scoring`), so the first patch failed and some code was reworked. <br>**The GitHub workflow was new and cost time.** Branches, patches, the CLI install and rebasing a stack of four pull requests took far longer than the code they carried. <br>**Decisions stayed "Proposed" until the end.** Nothing was marked Agreed until the last day; the `ERR_*` message wording and sprint length (row 13) were never settled; the wireframes are a text version only. <br>**Loose ends remain:** `CODEOWNERS` and the README team table still have placeholders, the theme loads a font from Google's servers (a privacy question for a local-only app), and the frontend trackers lagged behind the code. | **Settle decisions and fill placeholders on day 1 of each sprint, not on the last day.** At sprint planning, go through the open rows of `decisions.md` together, set each to Agreed, and fix the placeholders in the same session. |

### Carry-over into Sprint 1

- [ ] Fill in sprint length and review day (`decisions.md` row 13) and the real sprint dates.
- [ ] Replace the placeholders in `.github/CODEOWNERS` and the README team table.
- [ ] Agree the wording of the `ERR_*` messages.
- [ ] Decide whether to keep the Google Fonts import in `assets/style.css` (frontend).
- [ ] Confirm the GoEmotions license (`decisions.md`, "Dataset checks") before training.
- [ ] Wireframes: add photos or a Figma export, or accept the text version.

---

## Sprint 1: Text emotion (`v0.1`)

**Not written at the time. The facts below come from `docs/shared/decisions.md`; the review table needs the two of you.**

### What we delivered

| ID | Result |
|----|--------|
| BE-005 | GoEmotions mapped to the five project labels (single-label examples only): 30,115 examples. Class sizes: neutral 16,021, happy 7,352, angry 3,709, sad 2,375, stressed 658 (imbalance 24.3 to 1). |
| BE-006 | Text preprocessing shared by training and prediction. |
| BE-007 | Baseline: TF-IDF (1-2 grams) with a class-weighted Logistic Regression. |
| BE-008 | DistilBERT (`distilbert-base-uncased`, 3 epochs, class-weighted loss) trained on Colab (T4); shared as `distilbert.zip` on Google Drive. |
| BE-009 | Evaluation on the same 3,037-example test split; results and confusion matrices in `docs/results/`. |
| BE-010 | Real `analyze_text` through `src.services` (baseline model). |

### Numbers

| Model | Accuracy | Macro-F1 | Per-class F1 |
|-------|----------|----------|--------------|
| `tfidf_logreg` (baseline) | 0.748 | 0.671 | happy 0.83, neutral 0.80, stressed 0.60, angry 0.57, sad 0.56 |
| `distilbert` | **0.783** | **0.731** | happy 0.86, neutral 0.82, stressed 0.70, sad 0.65, angry 0.64 |

- `stressed` is the weak class because it has few examples (Dreaddit was not added).
- English only (decision 5): other languages and emoji-only text come out as `neutral` with moderate confidence.
- As of 2026-12-04, `predict.py` still loads only the baseline, so the running app does not use DistilBERT yet, and `MOCK_TEXT` is still `true` by default.

### Review

| What went well | What did not go well | One thing to change |
|----------------|----------------------|---------------------|
| _To fill in together._ | _To fill in together._ | _To fill in together._ |

---

## Sprint 2: Speech emotion (`v0.2`, backend)

Written on 2026-11-27 at the end of the backend work. The pull request is merged into `main`. The release steps with the frontend developer (integration day, `MOCK_SPEECH` default, `v0.2` tag) are still open; they are listed at the end.

### What we delivered

| ID | Result |
|----|--------|
| BE-011 | Three speech datasets (RAVDESS, TESS, CREMA-D) mapped to the five project labels, 11,090 clips from 117 speakers, split by speaker. |
| BE-012 | One feature function (40 MFCC, pitch, energy; 126 x 42 per clip) used in training and in prediction, with plots for the defense. |
| BE-013 | A small 1D CNN (about 130k weights), trained on Colab in two rounds; shared as a Drive folder. |
| BE-014 | Results in `docs/results/`: `speech_models.csv` (two rows), confusion matrices and per-class tables. |
| BE-015 | Real `analyze_audio` returning an `EmotionResult` with `source="speech"`. |
| BE-016 | Temporary audio is always deleted, also when the file is rejected or the analysis fails, also in mock mode. |
| BE-017 | `get_audio_preview_data` returns up to 1,000 points for the waveform plot. |

### Numbers

| Model | Accuracy | Macro-F1 | Note |
|-------|----------|----------|------|
| `speech_cnn` (round 1) | 0.478 | 0.465 | Overfitted after about 15 epochs; `angry` recall 0.44. |
| `speech_cnn_augmented` (round 2, shared) | **0.538** | **0.512** | Augmentation, softer class weights, learning rate 5e-4. Per-class F1: angry 0.68, neutral 0.52, happy 0.47, sad 0.45, stressed 0.44. |

- Guessing among five labels would give about 0.20, and always answering `angry` (the biggest class) about a third, so the model learned something, but it is modest.
- Both scores are **speaker-independent on acted speech**. Quote them with that caveat. Real microphone audio is noisier and less exaggerated, so expect lower accuracy in the app.
- Tests: 322 passed on the backend developer's Windows machine (Python 3.12) before the close-out patch, which adds a few more for the integration-day script.

### Review

| What went well | What did not go well | One thing to change |
|----------------|----------------------|---------------------|
| The contract held: no signature in `schemas.py` or `services.py` changed, and mock mode and real mode give the same errors. | The first `pip install` failed: TensorFlow has no build for Python 3.15, and one failed package stops the whole install. | Python 3.12 is now written in the backend README. Check the setup on a clean machine at the start of each sprint. |
| Safe deletion of temporary audio covers every path (success, rejected file, failed analysis, text used instead). | A script worked in the sandbox but failed on the real machine (`No module named 'src'`) because it had not been run the way the developer runs it. | Run every script from the project root exactly as the README says before handing it over. |
| The dataset mapping was checked on the real files: the CREMA-D codes were right; the only surprise was one misnamed TESS file. | Downloading TESS file by file was slow; a helper script came only after the problem was reported. | Write "how to get the data" (links, folder names, expected file counts) into the sprint file at the start. |
| Round 2 raised accuracy from 0.478 to 0.538 and macro-F1 from 0.465 to 0.512 with augmentation and softer class weights; both runs are kept in the results table. | Round 1 overfitted quickly and `angry` was under-predicted; the final score is still modest. | Read the per-class table after the first run, not only the overall accuracy. |
| One data hand-off rule (the frontend saves a fresh file per analysis, the backend deletes it) is written once in `docs/shared/contract.md`. | Files for the model and the results moved by hand between Colab, Drive and the laptop, and the zip extracted with an extra folder. | After a Colab run, list the exact files to copy and where they go (done in the hand-off note). |

### Decisions that carry into Sprint 3

- Speech is a weak signal (about 54 % accuracy, 5 labels). When it feeds the risk score (BE-018 and BE-021), give it a lower weight than text and use the confidence value, not only the label.
- `stressed` (fear in the datasets) is the weakest class (F1 0.44); do not let one speech result alone raise the risk level.
- The risk score needs the interim history store (`src/database/interim_history.py`, decisions 11 and 12) until the database arrives in Sprint 5.
- The crisis check works on text only; an audio-only turn has nothing to scan (decision on `process_message`).

### Still open (joint steps, not backend code)

- [ ] Integration day with the frontend developer. Run `python notebooks/06_audio_integration_check.py` first (see [the hand-off note](../backend/handoff-sprint-2-to-frontend.md)), then test the microphone in the app.
- [ ] After that: set the `MOCK_SPEECH` default in `config/settings.py` (tiny PR), merge, tag `v0.2`.
- [ ] Ask the supervisor about the TESS no-derivatives license term (CC BY-NC-ND 4.0).
- [ ] Put the speech numbers and the acted-speech caveat into the report.
- [ ] Verify the helplines together during Sprint 3 (`config/helplines.json` is still empty; never invent numbers).

---

## Sprint 3: Risk and safety (`v0.3`, backend)

**Draft: edit this together before treating it as final.** Written on 2026-12-01 at the end of the backend work. The three pull requests (BE-018, BE-019, BE-020) are pushed as stacked branches and not merged yet. The joint release steps are listed at the end.

> **Update on 2026-12-04 (the text below is left as written on 2026-12-01).** Since then the pull requests were merged (#26 to #29), the helplines were confirmed by both developers on 2026-12-02 and set to `"verified": true`, and `v0.3` was tagged. Still open from the list at the end: the `MOCK_RISK` default, the supervisor's review of the phrase list and the message wording, and the transcription plan.

### What we delivered

| ID | Result |
|----|--------|
| BE-018 | Risk scorer v1 (`src/risk_scoring/scorer.py`): a weighted, time-decayed score over the user's recent check-ins, with level, trend and short reasons. |
| BE-019 | Crisis detector (`src/risk_scoring/crisis_detector.py`): 35 phrases matched as whole words on normalised text, independent of the emotion model. The message comes from `config/helplines.json`, or from a calm built-in text while that file is empty. |
| BE-020 | Tests and a script for the integration day: the rising, falling and crisis sequences run through `process_message` (`notebooks/07_risk_integration_check.py`, tested in `tests/backend/test_risk_integration_check.py`). |
| Helplines | `config/helplines.json` now holds two researched candidates for Bangladesh (Kaan Pete Roi and the 999 emergency service) and the draft crisis message. Both entries are marked `"verified": false`, so the app does not show them until both developers check each number. |
| BE-021 | **Not done.** It is a Could; text and speech fusion was left out of this sprint. The transcription idea (see "Decisions that carry forward") would replace it. |

No signature in `schemas.py` or `services.py` changed; the real functions plug in at the places that were prepared in Sprint 0.

### Numbers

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

### Review

| What went well | What did not go well | One thing to change |
|----------------|----------------------|---------------------|
| The contract held again: the real scorer and detector replaced the mocks without changing a signature or a frontend file. | The helplines were left to the end again. The country (Bangladesh) was only assumed, the numbers came from public web pages and could not be checked against the organisations' own sites from the assistant's workspace, and the message wording is still a draft. | Decide the helplines questions on day 1 of the next sprint with Akash and write the answers down (same lesson as Sprint 0: settle open decisions early). |
| The crisis check does not depend on any model, so it works with `MOCK_TEXT` on and when the emotion model is wrong. | The phrase list is my own starting point. No mental-health professional has reviewed it, and it has known false alarms (figures of speech) and misses (indirect wording). | Ask the supervisor to review the phrase list and the message wording before the defense, and say in the report that it is a safety net, not a detector of all risk. |
| Tuning on example sequences gave numbers that can be explained in the report: heaviness per emotion, a 24-hour half-life, a bonus for sustained heaviness, speech at half weight. | One of my own tests asserted too much (that the trend still says "falling" on the last recovery step). The scorer was right, the test was wrong, and it was fixed. | Write tests from the sprint's "Done when", not from the exact numbers a first run printed. |
| The integration script (`07`) lets the two of you check the demo sequences in one command, in mock and real mode. | Two old tests in `test_services.py` expected "feature not ready" for the risk functions and had to be removed when the real code arrived. | When a mock switch gets a real implementation, search the older tests for its "not ready" case in the same change. |
| Frontend work for risk and safety (FE-012 to FE-016) was already merged, so integration needs no new frontend code. | The stop hook kept reporting "unpushed commits" for branches that were already on the remote. The clone was shallow and single-branch, so git could not link the local branch to the remote one. | If the hook warns again, compare `git rev-parse HEAD` with `git ls-remote origin <branch>` before pushing again. |

### Decisions that carry forward

- Speech stays a weak signal (about 54 % accurate, acted speech). It counts half as much as text in the risk score and never raises the level alone. Accuracy work on the speech model stops here.
- **Transcription plan (replaces BE-021, not built yet):** for a voice message, run speech-to-text in parallel with the speech model, then pass the transcript through `analyze_text` and `check_crisis`, and combine the two emotion results with text weighted higher. The transcript lives in memory for one turn and is never stored (decision 12). It also closes the gap that voice-only messages are not scanned for crisis phrases. Showing the transcript in the chat needs one new optional field on `ChatTurn`: a contract change that both developers must agree. The speech-to-text model and its download have not been tested yet, and the plan covers English only.
- The risk score reads the interim in-memory history until Sprint 5; the database replaces it without changing `calculate_risk`.
- Thresholds stay at 0.40 and 0.70; they can be tuned again when real demo data exists.

### Still open (joint steps, not backend code)

- [ ] Verify the helplines together: `config/helplines.json` holds Kaan Pete Roi (09612119911, 3pm-3am according to one source) and 999, both `"verified": false`. Call or open each organisation's own site, then set `"verified": true` per entry, confirm Bangladesh is the right region, and agree the final crisis message wording. Never add a number that is not checked.
- [ ] Integration day with the frontend developer: run `python notebooks/07_risk_integration_check.py` (mock, then with `MOCK_RISK=false`), then try the three demo sequences in the app.
- [ ] After that: set the `MOCK_RISK` default in `config/settings.py` (tiny PR), merge, tag `v0.3`. Not done, and nothing was ticked for it.
- [ ] Carried over from Sprint 2, still open: integration day for audio, the `MOCK_SPEECH` default and the `v0.2` tag.
- [ ] Ask the supervisor to review the crisis phrase list, and about the TESS no-derivatives license.
- [ ] Put the scoring formula, the weights and the "design choice, not validated" caveat into the report.
- [ ] Decide whether the transcription work is Sprint 4 or later, and agree the `ChatTurn` field with Akash if the transcript should be shown.

---

## Sprint 4: Supportive chatbot (`v0.4`, backend)

**Draft: edit this together before treating it as final.** Written on 2026-12-04 at the end of the backend work. The pull request (#30) is merged into `main`. The frontend side (tip cards, quick replies), the integration day, the `MOCK_CHATBOT` default and the `v0.4` tag are still open; they are listed at the end.

### What we delivered

| ID | Result |
|----|--------|
| BE-022 | Reply generator (`src/chatbot/response_generator.py`): three message variants for every emotion and risk level, picked from a seed (user id and number of earlier check-ins) so a conversation does not repeat itself and tests stay predictable. The reply admits it may be wrong when the confidence is low or the result comes from the voice. |
| BE-023 | Coping tip bank (`src/chatbot/suggestions.py`): 39 short tips grouped by kind (breathing, grounding, journaling, break, movement, connect and others). A reply never gives three tips of one kind; heavy emotions at moderate or high risk always get a "connect" tip; high risk adds "talk to someone you trust or a professional". |
| BE-024 | Follow-up logic: asks about reaching out to someone you trust at high risk, suggests a pause and a later check-in after three heavy check-ins in a row, asks what helped when the score is falling, stays quiet on every third calm check-in, otherwise asks one question for the emotion. Uses only the emotion labels of the last two days. |
| Crisis | `process_message` uses a calm crisis reply (short message, four safe tips, no numbers, one gentle question) whenever a crisis is flagged and the chatbot is real. Only the body of `process_message` changed, no signature. |

### Numbers

- 62 messages, hedges and questions, and 39 tips, all checked by the tone tests.
- Tests: 688 passed and 15 skipped on the assistant's workspace (Python 3.13, no TensorFlow or Librosa). On the backend developer's Windows machine (Python 3.12): 744 passed, 1 skipped (a symlink test Windows cannot run), 0 failed, out of 745. `tests/backend/test_chatbot.py` alone runs 325 cases: every emotion × risk level × trend × source has a complete reply.
- The tone tests use a deny-list of about 40 patterns (diagnostic words, medication, dismissive phrases such as "calm down", pressure such as "you should", harmful wording) and also reject phone numbers and over-long tips. The deny-list was checked against known-bad sentences to prove it can fail.
- The replies depend only on emotion label, confidence, source, risk level and trend. The message text is never used.

### Review

| What went well | What did not go well | One thing to change |
|----------------|----------------------|---------------------|
| The contract held a third time: replies, tips, follow-ups and the crisis reply fit the existing signatures, and the frontend needs no new function. | An old test that expected "feature not ready" for `get_reply` failed again once the real code arrived. The same thing happened in Sprint 3, so the lesson written there was not applied. | Make it a line in the Definition of Done: when a mock switch gets a real implementation, search the older tests for its "not ready" case in the same change. |
| Tone is tested, not hoped for: every template, tip and question runs through the deny-list, and the coverage test covers every combination. | Replies are rule-based with three variants per case, so they will start to repeat in a long conversation. Only the developers have read them; no real user and no professional has. | Read every emotion and risk level aloud together on the integration day, and ask the supervisor to look at the tips and the crisis reply before the defense. |
| The reply never sees the message, and it says so when it is unsure ("I may be misreading this") or when it only has the voice. This fits the known accuracy limits. | As of 2026-12-04 the frontend does not show `suggestions` or `follow_up` yet, so the chatbot cannot be seen end to end. | Agree the shapes with Akash in writing: `suggestions` is a list of short, self-contained strings, `follow_up` is one question or `""` (no button). |
| The three features went into one branch and one pull request, and no documentation was edited in it. | In Sprint 3 the stacked branches, each with its own doc edits, caused many merge conflicts. That packaging was the assistant's advice. | If branches must be stacked, merge the first one, rebase the next on `main`, and only then open its pull request. |

### Decisions that carry forward

- Rule-based only: no LLM was added (it would be a new, joint decision about privacy and dependencies).
- **Sprint 5 note:** `get_reply` reads recent emotions from `src/database/interim_history.py`, the same store as the risk scorer. When the database arrives, both must switch to it together.
- The risk score and the crisis phrase list are still design choices tested on dummy sequences, not clinically validated.
- Transcription (voice message to text, then text emotion and crisis check) is still planned but not built; it would also close the gap that voice-only messages are not scanned for crisis phrases.

### Still open (joint steps, not backend code)

- [ ] Frontend: tip cards, quick replies and chat history (Akash's Sprint 4 work).
- [ ] Integration day: run every emotion and risk level through the app and read the replies and tips for tone together.
- [ ] After that: set the `MOCK_CHATBOT` default in `config/settings.py` (tiny PR), merge, tag `v0.4`.
- [ ] Carried over: the `v0.2` tag does not exist yet, and the `MOCK_TEXT`, `MOCK_SPEECH` and `MOCK_RISK` defaults are still `true`.
- [ ] Ask the supervisor to review the tips and the crisis reply, and the phrase list and message wording from Sprint 3.
- [ ] Decide when the transcription work happens.

---

## Sprint 5: Storage and dashboard (`v0.5`)

_Not started._

## Sprint 6: Integration and polish (`v1.0`)

_Not started._

---

## Whole-project retrospective

_To write after Sprint 6, instead of a separate retrospective per sprint. Suggested outline:_

1. **What we set out to build and what exists now.** The goal (text and voice emotion, risk trend, crisis safety net, supportive replies, privacy) against what was delivered and what was left out (for example Bangla, the transcription step, fusion of text and speech).
2. **The final numbers.** Text: DistilBERT 0.783 accuracy and 0.731 macro-F1 on the GoEmotions test split. Speech: 0.538 and 0.512, speaker-independent on acted speech, with real microphone audio expected to score lower. Risk score and crisis phrases: design choices tested on dummy data, not clinically validated.
3. **What worked.** From the sprint tables so far: the contract and mock switches, tests that check the golden rules, mock and real mode giving the same errors, safe handling of audio and privacy by design.
4. **What kept going wrong.** From the sprint tables so far: decisions and placeholders left to the last day (Sprint 0, Sprint 3), docs and trackers falling behind the code, old "not ready" tests breaking when a real feature arrived (Sprint 3, Sprint 4), setup problems on a clean machine (Sprint 2), and stacked pull requests causing merge conflicts (Sprint 0, Sprint 3).
5. **Safety and ethics.** What the tool does and does not do, the limits of the crisis check, why the app never diagnoses, how the helplines were verified.
6. **If we started again.** The three things we would change first.
7. **What comes next.** Open items for a future version.
