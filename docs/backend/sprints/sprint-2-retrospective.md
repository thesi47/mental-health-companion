# Sprint 2 retrospective · Speech emotion (backend)

Written on 2026-11-27 at the end of the backend work. The release steps with the frontend developer (integration day, `MOCK_SPEECH` default, `v0.2` tag) are still open; they are listed at the end.

## What we delivered

| ID | Result |
|----|--------|
| BE-011 | Three speech datasets (RAVDESS, TESS, CREMA-D) mapped to the five project labels, 11,090 clips from 117 speakers, split by speaker. |
| BE-012 | One feature function (40 MFCC, pitch, energy; 126 x 42 per clip) used in training and in prediction, with plots for the defense. |
| BE-013 | A small 1D CNN (about 130k weights), trained on Colab in two rounds; shared as a Drive folder. |
| BE-014 | Results in `docs/results/`: `speech_models.csv` (two rows), confusion matrices and per-class tables. |
| BE-015 | Real `analyze_audio` returning an `EmotionResult` with `source="speech"`. |
| BE-016 | Temporary audio is always deleted, also when the file is rejected or the analysis fails, also in mock mode. |
| BE-017 | `get_audio_preview_data` returns up to 1,000 points for the waveform plot. |

## Numbers

| Model | Accuracy | Macro-F1 | Note |
|-------|----------|----------|------|
| `speech_cnn` (round 1) | 0.478 | 0.465 | Overfitted after about 15 epochs; `angry` recall 0.44. |
| `speech_cnn_augmented` (round 2, shared) | **0.538** | **0.512** | Augmentation, softer class weights, learning rate 5e-4. Per-class F1: angry 0.68, neutral 0.52, happy 0.47, sad 0.45, stressed 0.44. |

- Guessing among five labels would give about 0.20, and always answering `angry` (the biggest class) about a third, so the model learned something, but it is modest.
- Both scores are **speaker-independent on acted speech**. Quote them with that caveat. Real microphone audio is noisier and less exaggerated, so expect lower accuracy in the app.
- Tests: 322 passed on the backend developer's Windows machine (Python 3.12) before the close-out patch, which adds a few more for the integration-day script.

## Review

| What went well | What did not go well | One thing to change |
|----------------|----------------------|---------------------|
| The contract held: no signature in `schemas.py` or `services.py` changed, and mock mode and real mode give the same errors. | The first `pip install` failed: TensorFlow has no build for Python 3.15, and one failed package stops the whole install. | Python 3.12 is now written in the backend README. Check the setup on a clean machine at the start of each sprint. |
| Safe deletion of temporary audio covers every path (success, rejected file, failed analysis, text used instead). | A script worked in the sandbox but failed on the real machine (`No module named 'src'`) because it had not been run the way the developer runs it. | Run every script from the project root exactly as the README says before handing it over. |
| The dataset mapping was checked on the real files: the CREMA-D codes were right; the only surprise was one misnamed TESS file. | Downloading TESS file by file was slow; a helper script came only after the problem was reported. | Write "how to get the data" (links, folder names, expected file counts) into the sprint file at the start. |
| Round 2 raised accuracy from 0.478 to 0.538 and macro-F1 from 0.465 to 0.512 with augmentation and softer class weights; both runs are kept in the results table. | Round 1 overfitted quickly and `angry` was under-predicted; the final score is still modest. | Read the per-class table after the first run, not only the overall accuracy. |
| One data hand-off rule (the frontend saves a fresh file per analysis, the backend deletes it) is written once in `docs/shared/contract.md`. | Files for the model and the results moved by hand between Colab, Drive and the laptop, and the zip extracted with an extra folder. | After a Colab run, list the exact files to copy and where they go (done in the hand-off note). |

## Decisions that carry into Sprint 3

- Speech is a weak signal (about 54 % accuracy, 5 labels). When it feeds the risk score (BE-018 and BE-021), give it a lower weight than text and use the confidence value, not only the label.
- `stressed` (fear in the datasets) is the weakest class (F1 0.44); do not let one speech result alone raise the risk level.
- The risk score needs the interim history store (`src/database/interim_history.py`, decisions 11 and 12) until the database arrives in Sprint 5.
- The crisis check works on text only; an audio-only turn has nothing to scan (decision on `process_message`).

## Still open (joint steps, not backend code)

- [ ] Integration day with the frontend developer. Run `python notebooks/06_audio_integration_check.py` first (see [the hand-off note](../handoff-sprint-2-to-frontend.md)), then test the microphone in the app.
- [ ] After that: set the `MOCK_SPEECH` default in `config/settings.py` (tiny PR), merge, tag `v0.2`.
- [ ] Ask the supervisor about the TESS no-derivatives license term (CC BY-NC-ND 4.0) before the defense.
- [ ] Put the speech numbers and the acted-speech caveat into the report and the defense slides.
- [ ] Verify the helplines together before Defense 2 (`config/helplines.json` is still empty; never invent numbers).
