# Frontend · Sprint 2 — Speech emotion

> **Context file for AI assistants and the frontend developer (Tanvir Hasan Akash).**
> Source: Team Workflow Guide §6, B2, B4. Read `docs/shared/contract.md` too. Previous: [sprint-1.md](sprint-1.md) · Next: [sprint-3.md](sprint-3.md).

| | |
|---|---|
| **Release tag** | `v0.2` |
| **Backend focus this sprint** | RAVDESS/TESS/CREMA-D, Librosa features, TensorFlow model, real `analyze_audio`, audio auto-delete, optional preview data |
| **Mock switch in play** | `MOCK_SPEECH` |
| **Depends on** | Sprint 1 done |

## Goal
Upload or record a voice clip, see it validated and previewed, and get an emotion card. Bad files show a friendly error instead of a crash.

## Always (applies to every sprint)
- Import **only** from `src.services` and `src.schemas`. **Never Librosa/TensorFlow** in `pages/` or `ui/` (this sprint is where the temptation is highest).
- Edit only your own folders. Catch `ServiceError`. Disclaimer on every page.
- Calm wording; test large fonts and a narrow window.
- Git: branch `frontend/FE-0xx-short-name`; small PRs; partner reviews; squash and merge.

## Contract in play
```python
process_message(user_id, text=None, audio_path=None)   # ChatTurn; audio_path for voice input
analyze_audio(audio_path) -> EmotionResult              # source == "speech"
get_audio_preview_data(audio_path) -> dict              # optional: waveform arrays to plot
```

## Files you create or touch
| File | Purpose |
|------|---------|
| `pages/1_Chat.py` | Add file uploader + microphone input next to the text box |
| `ui/components.py` | Audio preview helper, validation messages |
| `ui/charts.py` | Waveform plot (optional) |

## Features (backlog)
| ID | Feature | Description | Priority | Size |
|----|---------|-------------|----------|------|
| FE-009 | Audio upload and record | File uploader and microphone input on the Chat page | Must | M |
| FE-010 | Audio preview and waveform | Audio player and waveform plot from preview data | Should | M |
| FE-011 | Audio input validation | Reject wrong formats and clips that are too long, with clear messages | Must | S |

## Needs from backend
Real `analyze_audio` (BE-015), auto-delete of the temporary audio (BE-016), optionally `get_audio_preview_data` (BE-017).

## Done when
Uploading a voice clip shows an emotion card; bad files show a friendly error.

## Implementation notes (suggestions, not from the guide)
- Widgets: `st.file_uploader(type=["wav", "mp3"])`, `st.audio` for the player. Microphone input: `st.audio_input` exists in recent Streamlit versions — check the docs for the version you installed.
- **The contract takes an `audio_path`, but Streamlit gives you an in-memory file.** Save the upload to a temporary file and pass that path. Suggested location: `data/user_audio/<random-name>.wav` (git-ignored). The backend deletes it after analysis (BE-016). Confirm this hand-off in the decision log before coding it.
- Validation without Librosa: the stdlib `wave` module can read the duration of `.wav` files. For `.mp3`, a duration check without extra libraries is awkward — check file size in the UI and rely on the backend's safety check (it raises `ServiceError`). Agree exact limits (formats, max seconds; the guide's example is 30 s) in Sprint 0; read them from one constant in `ui/` so they are easy to change.
- The frontend check is the *first* check; the backend check is the *safety* check. Both must exist.
- Waveform plot: only if `get_audio_preview_data` exists. Keep the plot optional so the page works without it. Turn the returned arrays into a `pandas` DataFrame and use `st.line_chart` or Altair.
- Combined input: if the user provides both text and audio, `process_message` accepts both (backend fusion is a Could, BE-021). Decide in the UI whether to allow both at once; simplest is one input at a time.

## Out of scope
Risk badge, crisis banner, coping tips, history, dashboard.

## Integration day
Set `MOCK_SPEECH=false`, download the speech model per `models/README.md`, and test: valid wav, valid mp3, wrong type (e.g. .txt renamed), empty file, too-long clip, microphone recording. Confirm the temp audio file disappears after analysis. Report bugs as Issues labelled `integration`.

## Learning resources
Streamlit docs (file uploader, audio) · Pandas/Altair for the waveform plot.

## Status
- [ ] FE-009 · [ ] FE-010 · [ ] FE-011 · [ ] Tested with real `analyze_audio` · [ ] Integration checklist (`analyze_audio`, `get_audio_preview_data`) ticked · [ ] Sprint review done · [ ] Retrospective written

## Prompt starters for your AI assistant
> "Read `docs/frontend/sprints/sprint-2.md` and `docs/shared/contract.md`. Add audio upload and microphone input to `pages/1_Chat.py`. Validate type and length with friendly messages, save the upload to a temp file, call `process_message(user_id, audio_path=...)`, and show the emotion card. Do not import librosa."
