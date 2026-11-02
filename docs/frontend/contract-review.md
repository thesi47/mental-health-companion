# Contract review (FT-006) from the frontend

Approve with the comments below.

1. **Audio limits live in `config/settings.py` (backend) but the frontend may not import it.** Ask for `ALLOWED_AUDIO_FORMATS` and `MAX_AUDIO_SECONDS` to be re-exported from `src/schemas.py` so `ui/` does not duplicate them (decision 4).
2. **Mock mode needs a real audio file** (backend validation). The Chat page must save the upload to `data/user_audio/` before calling `analyze_audio`, even in mock mode. Fine, but FE-009 must test with a real file.
3. **Text and audio together:** `process_message` uses the text only. The UI should say so, or allow one input per message.
4. **Audio-only turns skip the crisis phrase scan.** Show a note in the UI for audio messages so users are not left thinking crisis detection covered their voice.
5. **`ERR_*` wording:** frontend to review the drafts in `schemas.py`. Rule: say what went wrong and how to fix it, no apology, no blame.
6. **Risk colors (decision 2):** low = green, moderate = amber, high = red family, each with dark text on a light fill and the word always shown. Implemented in `assets/style.css` (`.risk-low/.risk-moderate/.risk-high`).
7. **Emotion labels (decision 1):** happy, sad, stressed, angry, depressed, neutral. Emoji and colors are in `ui/components.py` (`EMOTION_STYLE`). Unknown labels need a fallback.
8. **`MoodSummary`:** ISO date strings and one `avg_risk` value per date are fine for charts. The frontend will treat empty lists as an empty state (after "delete my data").
