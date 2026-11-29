"""Voice input for the Chat page (FE-009 upload/record, FE-010 waveform, FE-011 validation).

Frontend only: no Librosa, TensorFlow or database code here. The checks in this
file are the FIRST check (cheap, instant feedback). The backend repeats a safety
check and raises ServiceError, which we show as a friendly message.

File rules (decisions 8 and 12, docs/backend/handoff-sprint-2-to-frontend.md):
1. Save the clip to data/user_audio/<random>.<ext>, a NEW random name every time.
2. Ask for the waveform first (it never deletes the file).
3. Call process_message(..., audio_path=...) last: it deletes the file, also on errors.
4. We delete the file ourselves too, in case the backend did not (safe if it is gone).
"""
from __future__ import annotations

import io
import logging
import uuid
import wave
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

log = logging.getLogger(__name__)

# --- Limits: one place to change them (decision 4). Keep in step with config/settings.py. ---
ALLOWED_AUDIO_FORMATS = ("wav", "mp3")
MAX_AUDIO_SECONDS = 30
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB

# Temporary hand-off folder (git-ignored). The backend deletes the file after analysis.
AUDIO_DIR = Path(__file__).resolve().parent.parent / "data" / "user_audio"

_MIME = {"wav": "audio/wav", "mp3": "audio/mpeg"}

VOICE_NOTICE = (
    "Voice messages are analysed for the emotion in your tone only. The crisis "
    "phrase check reads typed text, so it does not cover what you say out loud. "
    "If you feel unsafe, type it in the chat box or open the Resources page."
)
SPEECH_HINT = "Voice results are a rough hint based on your tone, not a statement about you."
ERR_UNEXPECTED = "Something unexpected went wrong. Please try again in a moment."


@dataclass
class VoiceSelection:
    """A clip the user picked (uploaded or recorded), held in memory."""
    name: str
    data: bytes

    @property
    def extension(self) -> str:
        return Path(self.name).suffix.lower().lstrip(".")


@dataclass
class VoiceResult:
    """Outcome of sending a voice message: either a turn or a friendly error text."""
    turn: object = None          # ChatTurn from src.schemas
    waveform: object = None      # pandas DataFrame or None (FE-010)
    error: str | None = None


# ----------------------------------------------------------------- validation (FE-011)
def validate_audio(filename: str, data: bytes) -> str | None:
    """Return a friendly error message, or None if the clip looks fine.

    Wording rule: say what went wrong and how to fix it. No apology, no blame.
    """
    formats = " or ".join(f".{f}" for f in ALLOWED_AUDIO_FORMATS)
    ext = Path(filename or "").suffix.lower().lstrip(".")

    if ext not in ALLOWED_AUDIO_FORMATS:
        return f"This file type is not supported. Choose a {formats} file."
    if not data:
        return "The audio file is empty. Choose a recording that has sound in it."
    if len(data) > MAX_AUDIO_BYTES:
        mb = MAX_AUDIO_BYTES // (1024 * 1024)
        return f"The file is larger than {mb} MB. Choose a shorter clip (up to {MAX_AUDIO_SECONDS} seconds)."

    if ext == "wav":
        try:
            with wave.open(io.BytesIO(data), "rb") as wav:
                rate = wav.getframerate()
                frames = wav.getnframes()
        except (wave.Error, EOFError):
            return "This WAV file could not be read. Export it again as a standard .wav or .mp3 file."
        if rate <= 0 or frames <= 0:
            return "The audio file has no sound in it. Choose a recording that has sound in it."
        if frames / rate > MAX_AUDIO_SECONDS:
            return f"The clip is longer than {MAX_AUDIO_SECONDS} seconds. Choose a shorter clip."
    else:  # mp3: no duration check without extra libraries; check the header only
        looks_like_mp3 = data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0)
        if not looks_like_mp3:
            return "This MP3 file could not be read. Export it again as a standard .mp3 or .wav file."
    return None


# ----------------------------------------------------------------- temp file hand-off
def save_temp_audio(data: bytes, extension: str) -> Path:
    """Write the clip to data/user_audio/<random>.<ext> and return the path."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    path = AUDIO_DIR / f"{uuid.uuid4().hex}.{extension}"
    path.write_bytes(data)
    return path


def discard_temp_audio(path: Path | None) -> None:
    """Delete the temp file if it is still there (the backend normally deletes it first)."""
    if path is None:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass


def _service_error():
    # decision 7: ServiceError lives in src.schemas (re-exported by src.services).
    try:
        from src.schemas import ServiceError
    except ImportError:  # pragma: no cover
        from src.services import ServiceError
    return ServiceError


# ----------------------------------------------------------------- waveform (FE-010)
_WAVE_KEYS = ("amplitudes", "waveform", "samples")  # backend sends "amplitudes"
_TIME_KEYS = ("times", "time")
_MAX_POINTS = 2000


def waveform_to_dataframe(data):
    """Turn the dict from get_audio_preview_data into a small DataFrame, or None.

    Backend shape: {"sample_rate", "duration_seconds", "times", "amplitudes"}.
    """
    import pandas as pd

    if not isinstance(data, dict):
        return None
    y_key = next((k for k in _WAVE_KEYS if k in data), None)
    if y_key is None:
        return None
    y = list(data[y_key])
    if not y:
        return None
    t_key = next((k for k in _TIME_KEYS if k in data and len(data[k]) == len(y)), None)
    x = list(data[t_key]) if t_key else list(range(len(y)))
    step = max(1, len(y) // _MAX_POINTS)  # keep the chart light
    frame = pd.DataFrame({"time": x[::step], "amplitude": y[::step]})
    return frame.set_index("time")


def load_waveform(audio_path):
    """Ask the backend for preview data. Optional: any problem just means no plot."""
    try:
        from src.services import get_audio_preview_data

        return waveform_to_dataframe(get_audio_preview_data(str(audio_path)))
    except Exception:  # preview is a nice-to-have, never block the message
        return None


# ----------------------------------------------------------------- widgets (FE-009)
def render_voice_input(key: str = "voice") -> VoiceSelection | None:
    """Show the upload / record widget. Return a valid selection, else None.

    One input at a time: either an uploaded file or a recording.
    """
    formats = ", ".join(f".{f}" for f in ALLOWED_AUDIO_FORMATS)
    can_record = hasattr(st, "audio_input")  # newer Streamlit versions only
    options = ["Upload a file", "Record"] if can_record else ["Upload a file"]
    mode = st.radio("Voice input", options, horizontal=True, key=f"{key}_mode", label_visibility="collapsed")

    selection = None
    if mode == "Upload a file":
        uploaded = st.file_uploader(
            f"Upload a voice clip ({formats}, up to {MAX_AUDIO_SECONDS} seconds)",
            type=list(ALLOWED_AUDIO_FORMATS),
            key=f"{key}_upload",
        )
        if uploaded is not None:
            selection = VoiceSelection(uploaded.name, uploaded.getvalue())
    else:
        recorded = st.audio_input("Record a voice message", key=f"{key}_record")
        if recorded is not None:
            selection = VoiceSelection(getattr(recorded, "name", None) or "recording.wav", recorded.getvalue())

    st.caption(VOICE_NOTICE)
    if selection is None:
        return None

    error = validate_audio(selection.name, selection.data)
    if error:
        st.error(error)
        return None

    st.audio(selection.data, format=_MIME[selection.extension])
    return selection


def send_voice_message(user_id: str, selection: VoiceSelection) -> VoiceResult:
    """Save the clip, get the waveform, call process_message, clean up.

    Never raises: failures come back as VoiceResult(error="friendly text").
    """
    from src.services import process_message

    ServiceError = _service_error()
    path = None
    try:
        with st.spinner("Listening to your recording…"):
            path = save_temp_audio(selection.data, selection.extension)
            waveform = load_waveform(path)  # before analysis: the backend deletes the file
            turn = process_message(user_id, audio_path=str(path))
        return VoiceResult(turn=turn, waveform=waveform)
    except ServiceError as exc:
        return VoiceResult(error=str(exc))
    except OSError:
        return VoiceResult(error="The recording could not be prepared. Try again, or upload a file instead.")
    except Exception:  # the app must never crash
        log.exception("Unexpected error while sending a voice message")
        return VoiceResult(error=ERR_UNEXPECTED)
    finally:
        discard_temp_audio(path)
