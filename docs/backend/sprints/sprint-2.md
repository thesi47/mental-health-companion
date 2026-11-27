# Backend · Sprint 2 — Speech emotion

> **Context file for AI assistants and the backend developer (Shawon Islam).**
> Source: Team Workflow Guide §6, A2, A4, A5. Read `docs/shared/contract.md` too. Previous: [sprint-1.md](sprint-1.md) · Next: [sprint-3.md](sprint-3.md).

| | |
|---|---|
| **Release tag** | `v0.2` |
| **Frontend focus this sprint** | Audio upload and record, preview, validation |
| **Mock switch** | `MOCK_SPEECH` |
| **Delivered to frontend** | Real `analyze_audio`; optional `get_audio_preview_data` |

## Goal
Uploading a wav returns an emotion, and the audio file is deleted afterwards.

## Always (applies to every sprint)
- No Streamlit code in `src/`. Edit only your own folders.
- Raise `ServiceError` instead of crashing. Keep names/fields stable; announce contract changes.
- Never commit datasets, models, recordings, `.env`.
- Privacy: delete temporary audio right after analysis, even when analysis fails.
- Git: branch `backend/BE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
analyze_audio(audio_path: str) -> EmotionResult           # source="speech"
get_audio_preview_data(audio_path: str) -> dict           # optional: waveform arrays
```
`process_message(user_id, text=None, audio_path=None)` must route `audio_path` to `analyze_audio`.

## Files you create or touch
| File | Purpose |
|------|---------|
| `notebooks/` | Dataset exploration, feature extraction, waveform and MFCC plots, training, evaluation |
| `src/speech_emotion/feature_extraction.py` | MFCC, pitch, energy |
| `src/speech_emotion/train.py` | CNN or LSTM training |
| `src/speech_emotion/predict.py` | `predict_speech_emotion(audio_path) -> EmotionResult` |
| `src/utils/audio_utils.py` | File type/length checks, safe delete |
| `src/services.py` | Wire `analyze_audio` (+ preview), tell frontend |
| `models/speech_emotion/` | Saved model (not in Git) + link in `models/README.md` |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| BE-011 | Speech dataset download | Get RAVDESS, TESS and CREMA-D; map labels to project labels | Must | M |
| BE-012 | Audio feature extraction | Librosa MFCC, pitch, energy; save `.npy`; waveform and MFCC plots for defense | Must | M |
| BE-013 | Speech emotion model | Train CNN or LSTM in TensorFlow; save to `models/speech_emotion/` | Must | L |
| BE-014 | Speech model evaluation | Accuracy, F1, confusion matrix; add rows to the results table | Must | M |
| BE-015 | Real `analyze_audio` | `predict.py` returns `EmotionResult` for a wav file; services uses it when `MOCK_SPEECH` is off | Must | S |
| BE-016 | Audio auto-delete | Delete temporary recordings right after analysis | Must | S |
| BE-017 | Waveform preview data | `get_audio_preview_data` returns arrays for the frontend to plot | Could | S |

## Hand-off to frontend
Merge `analyze_audio` with tests, upload the model, add the link to `models/README.md`, message the frontend dev. Agree how audio reaches you (the frontend saves an upload to a temp path and passes `audio_path`) — see the contract decisions. Model download (both files into `models/speech_emotion/`): https://drive.google.com/drive/folders/1Uxzr2JS_VZBt9PkKWooWyCSLJJo2e3zz?usp=sharing — also in `models/README.md`. Full hand-off note: [handoff-sprint-2-to-frontend.md](../handoff-sprint-2-to-frontend.md).

## Done when
Uploading a wav returns an emotion; the audio file is deleted afterward.

## Implementation notes (suggestions, not from the guide)
- Datasets (RAVDESS, TESS, CREMA-D) use different label sets and file-naming schemes; build one mapping table onto the **project label list** and note labels that cannot be mapped. Use the same labels as the text model where possible so fusion (BE-021) is straightforward.
- Split by **speaker** (not randomly by file) to avoid inflated accuracy; report accuracy, F1, confusion matrix.
- Use the same feature extraction code in training and prediction (one function), otherwise predictions silently drift.
- `predict_speech_emotion`: validate file exists, type (`wav`/`mp3`), non-empty and within the agreed max length → otherwise `ServiceError`; wrap analysis in `try/finally` so the file is deleted even on failure. Only delete files in the designated temp folder, never an arbitrary path.
- Return `all_scores` for every label; `source="speech"`.
- Preview data: downsample the waveform (e.g. a few hundred to a few thousand points) so it is cheap to plot; return plain lists/arrays in a dict, no Streamlit.
- Heavy imports (`librosa`, `tensorflow`) stay lazy inside the real branch; uncomment them in `requirements.txt`.
- Colab for training; keep extracted `.npy` features out of Git (`data/`).
- Speech datasets are acted speech; expect lower accuracy on real microphone audio. Say so in the results notes.

## Out of scope
Risk, crisis, replies, database. Text/speech fusion is Sprint 3 (BE-021, Could).

## Integration day
Test with the frontend: valid wav/mp3, wrong type, empty file, too-long clip, microphone recording. Confirm the temp file is gone after each call. Update the `MOCK_SPEECH` default, tag `v0.2`.

## Learning resources
Librosa tutorial (librosa.org/doc/latest/tutorial.html) · Deep learning with Keras (kaggle.com/learn/intro-to-deep-learning).

## Status
- [x] BE-011 · [x] BE-012 · [x] BE-013 · [x] BE-014 · [x] BE-015 · [x] BE-016 · [x] BE-017 (optional) · [x] Model link in `models/README.md` · [x] Results table updated · [x] Hand-off note for the frontend ([handoff-sprint-2-to-frontend.md](../handoff-sprint-2-to-frontend.md)) · [x] Retrospective written ([sprint-2-retrospective.md](sprint-2-retrospective.md)) · [x] Pull request merged into `main` (squash and merge)

**Backend work for Sprint 2 is closed** (2026-11-27). All Must features are done and the model scores 0.538 accuracy / 0.512 macro-F1 (speaker-independent, acted speech).

## Release steps (with the frontend developer)
These need your partner or a merged pull request, so they do not block starting Sprint 3 (see "Carried over from Sprint 2" in [sprint-3.md](sprint-3.md)):
- [ ] Integration checklist (`analyze_audio`, `get_audio_preview_data`) ticked together: run `python notebooks/06_audio_integration_check.py`, then test the microphone in the app
- [ ] `MOCK_SPEECH` default changed in `config/settings.py` (tiny PR, only after the line above)
- [ ] `v0.2` tagged (after the pull request is merged)

## Prompt starters for your AI assistant
> "Read `docs/backend/sprints/sprint-2.md` and `docs/shared/contract.md`. Write `src/speech_emotion/feature_extraction.py` (MFCC, pitch, energy) and `predict.py` returning an `EmotionResult` with source 'speech'. Validate the file, delete it in a `finally` block, and raise `ServiceError` for bad input. Keep librosa/tensorflow imports lazy."
