# Sprint 2 retrospective (DRAFT for the backend developer)

> Written by the AI assistant from what happened in the sessions. Read it, change what is not true, add what is missing, and agree on it with your partner. Then tick "Retrospective written" in `sprint-2.md`.

| What went well | What did not go well | One thing to change |
|----------------|----------------------|---------------------|
| The contract held: no signature in `schemas.py` or `services.py` changed, and mock mode and real mode give the same errors. | The first `pip install` failed: TensorFlow has no build for Python 3.15, and one failed package stops the whole install. | Say in the backend README which Python version to use (done: Python 3.12) and check the setup on a clean machine at the start of each sprint. |
| Safe deletion of temporary audio covers every path (success, rejected file, failed analysis, text used instead). | A script worked in the sandbox but failed on your machine (`No module named 'src'`) because it was never run the way you run it. | Before handing over a script, run it from the project root exactly as the README says. |
| The dataset mapping was checked on the real files: CREMA-D codes were right, the only surprise was one misnamed TESS file. | Downloading TESS file by file was slow; a helper script solved it only after the problem was reported. | Write the "how to get the data" steps (links, folder names, expected counts) into the sprint file at the start. |
| Round 2 raised the score from 0.478 to 0.538 accuracy (0.465 to 0.512 macro-F1) with augmentation and softer class weights. | Round 1 overfitted quickly and `angry` was under-predicted; the score is still modest. | Look at the per-class table after the first run, not only at the overall accuracy. |

## Numbers

- Tests: 317 pass on the sandbox and 309 passed on your Windows machine before round 2.
- Real data: 11,090 clips, 117 speakers; speaker-based split; model test accuracy 0.538, macro-F1 0.512 (acted speech, speaker-independent).

## Carry-over checklist for Sprint 3

- [ ] Integration day with the frontend developer for audio (valid wav/mp3, wrong type, empty file, too-long clip, microphone recording, temp file gone after each call).
- [ ] After that: set the `MOCK_SPEECH` default, merge, tag `v0.2`.
- [ ] Verify the helpline numbers together before Defense 2 (`config/helplines.json` is still empty; never invent numbers).
- [ ] Decide how the speech result enters the risk score (and whether to do fusion, BE-021).
- [ ] Put the speech numbers and the caveat (acted speech, speaker-independent) into the report and the defense slides.
- [ ] Ask the supervisor about the TESS no-derivatives license term.
