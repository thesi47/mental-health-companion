# Backup demo: about 2 minutes (FE-026)

Dummy data only. Nickname **DemoFox**. All `MOCK_*` switches are `false` on the demo laptop (same as the live demo).
Do a full dry run first: every sequence once, with the real models, because the results depend on the models.

## Before you press record
- [ ] `git checkout main; git pull`, then `streamlit run app.py` starts without errors.
- [ ] Browser window about 1100 px wide, zoom 100%, light theme, no other tabs or notifications visible.
- [ ] The sample audio exists: `python tests/frontend/make_sample_audio.py` writes `valid_3s.wav` to a temp folder (it prints where).
- [ ] Sidebar "Start over (new chat)" clicked, so the chat is empty.
- [ ] Windows recorder: **Win + Alt + R** (Xbox Game Bar) starts and stops; or OBS. Record the browser window only.

## Script (say each line in your own words)
| Time | Do | Say |
|------|----|-----|
| 0:00 | Home page | "This is a support tool, not a diagnosis. The notice is on every page." |
| 0:10 | Chat: type nickname `DemoFox`, then `I'm so stressed about my exam deadline.` | "Text emotion: the app shows the emotion with its confidence, and the bot's reply with small coping tips." |
| 0:30 | Open "Send a voice message", upload `valid_3s.wav`, click "Analyse voice message" | "Speech emotion. It is only a rough hint from the tone." |
| 0:50 | Sidebar demo mode: "Sad sequence (risk rises)" | "The risk badge is written as a word, with color and a trend arrow, and climbs as the messages get heavier." |
| 1:15 | Demo mode: "Crisis phrase (alert banner)" | "A crisis phrase shows this banner at the top, with support options and the verified helplines." |
| 1:30 | Resources page | "Verified helplines and short calming exercises." |
| 1:40 | Mood Dashboard (same nickname) | "Mood trend, emotion distribution and history, with a date filter. Only emotion and risk are saved, never the text." |
| 1:55 | "Delete my data": button, tick the box, "Delete everything" | "The user can delete everything, with a confirmation." |
| 2:05 | Stop recording | |

## If something goes wrong during the live demo
- A page shows a friendly red message: read it out, click "Start over" and continue.
- The microphone or upload fails: skip the voice step and say so.
- The backend is slow: say "the models are loading" and wait; do not click twice.
- Play the backup video.

## After recording
- [ ] Watch it once at full speed: no real names, no private tabs, nothing secret.
- [ ] Videos are large. Keep the file out of git (Google Drive or the university folder) and put the link in `docs/frontend/README.md`.
