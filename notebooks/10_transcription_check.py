# %% [markdown]
# # Sprint 7 · Transcription check (backend)
#
# Try speech-to-text on a real recording on YOUR computer, and see what the app would do with it:
# what was heard, how long it took, whether the crisis check fired, and the emotion before and
# after combining the speech model with the text model.
#
# One-time setup:  pip install faster-whisper
# The first run downloads the Whisper model (`WHISPER_MODEL`, default `base`, about 150 MB) and
# needs the internet that one time; later runs are offline. To avoid the download, put the model
# folder in `models/whisper/<name>`.
#
#     python notebooks/10_transcription_check.py path/to/recording.wav
#
# Use your own voice or a clip you have the right to use. The transcript is printed here, on
# your screen only: nothing is stored or sent anywhere, and the recording is not deleted
# (files outside `data/user_audio` are never touched). Do not paste transcripts of real people
# into the report or the chat.
# The script forces `MOCK_TRANSCRIBE=false`, `MOCK_DB=true` (nothing is saved) and the speech
# model to mock (no TensorFlow needed); the text, risk and chatbot switches follow your `.env`.

# %%
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))


def check(services, transcribe, path: str) -> dict:
    """Transcribe ``path`` twice (first call loads the model) and run the voice pipeline once."""
    started = time.perf_counter()
    transcript = transcribe.transcribe_audio(path)
    first = time.perf_counter() - started
    started = time.perf_counter()
    transcribe.transcribe_audio(path)
    second = time.perf_counter() - started
    turn = services.process_message("transcription-check", audio_path=path)
    speech_only = services.analyze_audio(path)
    return {
        "transcript": transcript,
        "first_seconds": first,
        "second_seconds": second,
        "words": len(transcript.split()),
        "crisis": turn.crisis.is_crisis,
        "speech_only": speech_only.emotion,
        "combined": turn.emotion.emotion,
        "risk_level": turn.risk.level,
    }


def main(argv: list[str]) -> int:
    from config import settings
    from src import services
    from src.schemas import ServiceError
    from src.speech_emotion import transcribe

    if len(argv) != 2:
        print("Usage: python notebooks/10_transcription_check.py path/to/recording.wav")
        return 2
    forced = {"MOCK_TRANSCRIBE": False, "MOCK_DB": True, "MOCK_SPEECH": True}
    saved = {name: getattr(settings, name) for name in forced}
    try:
        for name, value in forced.items():
            setattr(settings, name, value)
        print(f"model: {settings.WHISPER_MODEL} ({transcribe.whisper_source()})  MOCK_TEXT={settings.MOCK_TEXT}")
        try:
            result = check(services, transcribe, argv[1])
        except ServiceError as exc:
            print(f"FAIL  {exc}")
            if exc.__cause__ is not None:
                print(f"      reason: {type(exc.__cause__).__name__}: {exc.__cause__}")
            print("Is faster-whisper installed (pip install faster-whisper) and the file a wav or mp3?")
            return 1
    finally:
        for name, value in saved.items():
            setattr(settings, name, value)
    print(f"heard ({result['words']} words): {result['transcript'] or '(nothing)'}")
    print(f"first call (loads the model): {result['first_seconds']:.2f} s;  second call: {result['second_seconds']:.2f} s")
    print(f"crisis phrase found: {result['crisis']};  risk level: {result['risk_level']}")
    print(f"emotion, speech model only: {result['speech_only']};  combined with the words: {result['combined']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
