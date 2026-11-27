# Hand-off to the frontend developer · Sprint 2 (speech emotion)

From the backend developer. Everything below is already in the repository; the contract did not change (`docs/shared/contract.md`, section "Audio files"). You can build against the mock now and switch to the real model on integration day.

## 1. What is ready

| Function | What it does now |
|----------|------------------|
| `analyze_audio(audio_path)` | Mock: a fake emotion from the file name. Real (`MOCK_SPEECH=false`): the trained model. Both return `EmotionResult(source="speech")` and **delete the file afterwards**. |
| `get_audio_preview_data(audio_path)` | Returns `{"sample_rate", "duration_seconds", "times", "amplitudes"}` with at most 1,000 points (plain lists). **Never deletes** the file. |
| `process_message(user_id, audio_path=...)` | Audio-only turn: emotion, risk, crisis, reply. Deletes the file as well. If you pass text and audio, the text is used. |

## 2. The file rules (the part that is easy to get wrong)

1. Save every upload or recording to `data/user_audio/<random-name>.wav` (or `.mp3`; at most 30 seconds). Use a **new random name for each analysis**.
2. Optional: call `get_audio_preview_data(path)` first (plot the waveform, show the player).
3. Call `analyze_audio(path)` or `process_message(..., audio_path=path)` **last**. The file is gone when the call returns, also when it raised an error.
4. Calling again with the same path raises `ServiceError("The audio file could not be found. Please upload it again.")`. Keep the bytes in `st.session_state` if the user may press "Analyse" twice, and write a fresh file each time.
5. If the user previews a file and then leaves without analysing, delete it yourself: only the analysis deletes it.

## 3. Errors to catch (`ServiceError`, show `str(error)` in a friendly box)

| Case | Message |
|------|---------|
| Wrong type | "This audio format is not supported. Please use WAV or MP3." |
| Empty or silent file | "The audio file is empty. Please record or upload it again." |
| Longer than 30 s | "The audio is too long. Please keep it under 30 seconds." |
| File missing or already analysed | "The audio file could not be found. Please upload it again." |
| Damaged file | "This audio file could not be read. Please try another file." |
| Model not installed (real mode) | "This feature is not ready on this computer yet." |

Mock and real mode give the same messages, so you can build FE-011 (validation) now. Check the length of WAV files yourself before calling if you want to reject earlier; MP3 length is checked only after decoding.

## 4. How to show the result

- `emotion` is one of `happy, sad, stressed, angry, neutral`; `all_scores` has all five and sums to 1.
- The model is right only about 54 % of the time on test speakers (acted speech), and less on a real microphone. Show speech results as a **hint**, with the confidence, for example a bar for every label, and not as a statement about the person. Keep the "support tool, not a diagnosis" disclaimer on the page.
- Confidences can be low (one angry test clip gave 0.37, with the right label on top). Do not hide a result because it is "not sure"; show it as it is.

## 5. Switching to the real model (integration day)

You need this only to test the real thing; the mock needs no installs.

1. Use **Python 3.12** (TensorFlow has no build for 3.15).
2. `pip install librosa soundfile tensorflow`
3. Download `model.keras` and `meta.json` from the Drive folder (https://drive.google.com/drive/folders/1Uxzr2JS_VZBt9PkKWooWyCSLJJo2e3zz?usp=sharing; same link as in `models/README.md`) into `models/speech_emotion/` (both files, same folder).
4. In your local `.env`: `MOCK_SPEECH=false`.
5. Run the backend's check from the project root. It runs every case below through `src.services`, like your app does:

```
python notebooks/06_audio_integration_check.py
python notebooks/06_audio_integration_check.py --wav my_voice.wav --mp3 my_voice.mp3
```

Expect `10 of 10 passed` (the MP3 line is skipped unless you pass `--mp3`).

## 6. Integration checklist (tick together)

- [ ] Valid WAV from the uploader
- [ ] Valid MP3 from the uploader
- [ ] Wrong type (for example a `.txt` renamed or a `.png`)
- [ ] Empty file
- [ ] Clip longer than 30 seconds
- [ ] Microphone recording in the app
- [ ] `data/user_audio/` is empty after each analysis
- [ ] Waveform preview shows (optional feature)
- [ ] An error in real mode shows a friendly message, never a traceback

When everything is ticked, the backend developer changes the `MOCK_SPEECH` default in a tiny PR and tags `v0.2` after the merge. Bugs: open an Issue labelled `integration`.

## 7. What is not in Sprint 2

Risk score and crisis check (Sprint 3), replies and tips (Sprint 4), the database (Sprint 5). Speech and text are not combined yet (BE-021 is optional).
