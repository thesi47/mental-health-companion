# %% [markdown]
# # Sprint 2 · Integration day · Audio check (backend)
#
# Runs the audio part of the Sprint 2 integration checklist through `src.services`, the same
# way the frontend calls it, and prints PASS or FAIL for each case. Run it from the project root:
#
#     python notebooks/06_audio_integration_check.py
#     python notebooks/06_audio_integration_check.py --wav my_voice.wav --mp3 my_voice.mp3
#
# It works in mock mode (the default) and in real mode: set `MOCK_SPEECH=false` in your local
# `.env` and download the model first (see `models/README.md`). The checks only use short
# generated tones and the files you pass in; nothing is kept. The microphone case cannot be
# automated: record in the app and look at `data/user_audio/` afterwards (it must be empty).

# %%
from __future__ import annotations

import argparse
import math
import shutil
import struct
import sys
import uuid
import wave
from pathlib import Path

# Make "import src" work when the script is started as `python notebooks/<name>.py`.
ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))

from config import settings
from src import schemas, services
from src.schemas import EMOTION_LABELS, ChatTurn, EmotionResult, ServiceError
from src.utils import audio_utils

USER_ID = "integration-check"  # a made-up nickname, not a real person


# %% [markdown]
# ## Helpers

# %%
def temp_path(suffix: str) -> Path:
    """A fresh path inside the temp folder (the frontend does the same with a random name)."""
    folder = Path(settings.USER_AUDIO_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"check-{uuid.uuid4().hex[:8]}{suffix}"


def write_tone(path: Path, seconds: float, rate: int = 16000) -> Path:
    """Write a mono 16-bit WAV with a soft two-tone sound (no speech, no real person)."""
    frames = int(seconds * rate)
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes(
            b"".join(
                struct.pack("<h", int(6000 * math.sin(2 * math.pi * 220 * i / rate) + 3000 * math.sin(2 * math.pi * 330 * i / rate)))
                for i in range(frames)
            )
        )
    return path


def copy_in(source: str, suffix: str) -> Path:
    """Copy a clip you pass on the command line into the temp folder (your original stays)."""
    target = temp_path(suffix)
    shutil.copyfile(source, target)
    return target


def message_of(error: ServiceError) -> str:
    return str(error.args[0]) if error.args else str(error)


def expect_error(call, expected: str, path: Path) -> tuple[bool, str]:
    """The call must raise ServiceError with ``expected`` and must have deleted ``path``."""
    try:
        call()
    except ServiceError as error:
        text = message_of(error)
        if text != expected:
            return False, f"wrong message: {text!r}"
        return (not path.exists()), "message ok" + ("" if not path.exists() else ", but the file is still there")
    except Exception as error:  # the app must never crash with a raw error
        return False, f"raw {type(error).__name__}: {error}"
    return False, "no error was raised"


def expect_emotion(result, path: Path) -> tuple[bool, str]:
    if not isinstance(result, EmotionResult) or result.source != "speech":
        return False, f"unexpected result: {result!r}"
    if set(result.all_scores) != set(EMOTION_LABELS) or result.emotion not in EMOTION_LABELS:
        return False, "labels do not match the project labels"
    if not 0.0 <= result.confidence <= 1.0 or abs(sum(result.all_scores.values()) - 1.0) > 0.01:
        return False, "confidence or scores out of range"
    return (not path.exists()), f"{result.emotion} ({result.confidence:.2f})" + ("" if not path.exists() else ", but the file is still there")


# %% [markdown]
# ## The checks

# %%
def run_checks(wav: str | None = None, mp3: str | None = None) -> list[tuple[str, bool, str]]:
    """Run every case and return ``(name, passed, detail)`` rows."""
    rows: list[tuple[str, bool, str]] = []

    def record(name: str, outcome: tuple[bool, str]) -> None:
        rows.append((name, outcome[0], outcome[1]))

    # 1. A valid WAV.
    path = write_tone(temp_path(".wav"), 3)
    record("valid wav: analyze_audio returns a speech emotion and the file is deleted", _try(lambda: expect_emotion(services.analyze_audio(str(path)), path)))

    # 2. Your own clips, if given.
    if wav:
        path = copy_in(wav, ".wav")
        record("your wav clip", _try(lambda: expect_emotion(services.analyze_audio(str(path)), path)))
    if mp3:
        path = copy_in(mp3, ".mp3")
        record("your mp3 clip", _try(lambda: expect_emotion(services.analyze_audio(str(path)), path)))
    if not mp3:
        rows.append(("valid mp3", True, "skipped: pass --mp3 <file> to test one"))

    # 3. Wrong type (a text file called .txt).
    path = temp_path(".txt")
    path.write_text("this is not audio", encoding="utf-8")
    expected = schemas.ERR_AUDIO_TYPE.format(formats=audio_utils.format_list())
    record("wrong type (.txt): friendly error, file deleted", expect_error(lambda: services.analyze_audio(str(path)), expected, path))

    # 4. Empty file.
    path = temp_path(".wav")
    path.write_bytes(b"")
    record("empty file: friendly error, file deleted", expect_error(lambda: services.analyze_audio(str(path)), schemas.ERR_EMPTY_AUDIO, path))

    # 5. Too long.
    path = write_tone(temp_path(".wav"), settings.MAX_AUDIO_SECONDS + 2, rate=8000)
    expected = schemas.ERR_AUDIO_TOO_LONG.format(max_seconds=settings.MAX_AUDIO_SECONDS)
    record("too-long clip: friendly error, file deleted", expect_error(lambda: services.analyze_audio(str(path)), expected, path))

    # 6. A path that does not exist, and the same file analysed twice.
    path = temp_path(".wav")
    record("missing file: friendly error", expect_error(lambda: services.analyze_audio(str(path)), schemas.ERR_AUDIO_NOT_FOUND, path))
    path = write_tone(temp_path(".wav"), 2)
    services.analyze_audio(str(path))
    record("same path twice: the second call says the file is gone", expect_error(lambda: services.analyze_audio(str(path)), schemas.ERR_AUDIO_NOT_FOUND, path))

    # 7. Preview first, analyse last.
    path = write_tone(temp_path(".wav"), 3)
    record("preview keeps the file, analysis then deletes it", _try(lambda: _preview_then_analyse(path)))

    # 8. The whole pipeline with only audio.
    path = write_tone(temp_path(".wav"), 3)
    record("process_message with audio_path: a full chat turn and the file is deleted", _try(lambda: _whole_turn(path)))

    # 9. Nothing left behind by this run.
    leftovers = sorted(p.name for p in Path(settings.USER_AUDIO_DIR).glob("check-*"))
    rows.append(("temp folder has no leftover check files", not leftovers, ", ".join(leftovers) or "empty"))
    return rows


def _try(call) -> tuple[bool, str]:
    try:
        return call()
    except Exception as error:  # report it as a failed case, do not stop the whole run
        return False, f"{type(error).__name__}: {error}"


def _preview_then_analyse(path: Path) -> tuple[bool, str]:
    data = services.get_audio_preview_data(str(path))
    keys = {"sample_rate", "duration_seconds", "times", "amplitudes"}
    if not keys <= set(data) or not data["times"] or len(data["times"]) != len(data["amplitudes"]):
        return False, f"preview data looks wrong: {sorted(data)}"
    if not path.exists():
        return False, "the preview deleted the file"
    ok, detail = expect_emotion(services.analyze_audio(str(path)), path)
    return ok, f"{len(data['times'])} points; {detail}"


def _whole_turn(path: Path) -> tuple[bool, str]:
    turn = services.process_message(USER_ID, audio_path=str(path))
    if not isinstance(turn, ChatTurn) or turn.emotion.source != "speech":
        return False, f"unexpected turn: {turn!r}"
    return (not path.exists()), f"emotion {turn.emotion.emotion}, risk {turn.risk.level}" + ("" if not path.exists() else ", but the file is still there")


# %% [markdown]
# ## Run

# %%
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audio integration checks for Sprint 2.")
    parser.add_argument("--wav", help="a real .wav clip to analyse (copied; your original is not touched)")
    parser.add_argument("--mp3", help="a real .mp3 clip to analyse")
    args = parser.parse_args(argv)

    mode = "MOCK (fake results)" if settings.MOCK_SPEECH else "REAL model"
    print(f"Speech mode: {mode}; temp folder: {settings.USER_AUDIO_DIR}; max length: {settings.MAX_AUDIO_SECONDS} s")
    if not settings.MOCK_SPEECH and not (Path(settings.MODELS_DIR) / "speech_emotion" / "model.keras").is_file():
        print("Real mode needs the model: download it into models/speech_emotion/ (see models/README.md).")

    rows = run_checks(args.wav, args.mp3)
    for name, passed, detail in rows:
        print(f"{'PASS' if passed else 'FAIL'}  {name}  [{detail}]")
    failed = [name for name, passed, _ in rows if not passed]
    print(f"\n{len(rows) - len(failed)} of {len(rows)} passed." + ("" if not failed else " Failed: " + "; ".join(failed)))
    print("By hand: record with the microphone in the app, analyse it, then check that data/user_audio/ is empty.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
