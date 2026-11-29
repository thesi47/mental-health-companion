import io
import wave

import pytest

from ui import audio_input as ai


def make_wav(seconds: float, rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x01" * int(seconds * rate))
    return buf.getvalue()


def test_valid_wav_passes():
    assert ai.validate_audio("clip.wav", make_wav(3)) is None


def test_wav_exactly_at_limit_passes():
    assert ai.validate_audio("clip.wav", make_wav(ai.MAX_AUDIO_SECONDS)) is None


def test_wav_too_long_is_rejected():
    msg = ai.validate_audio("clip.wav", make_wav(ai.MAX_AUDIO_SECONDS + 2))
    assert msg and "longer than" in msg


def test_wrong_type_is_rejected():
    msg = ai.validate_audio("notes.txt", b"hello")
    assert msg and ".wav" in msg and ".mp3" in msg


def test_empty_file_is_rejected():
    assert "empty" in ai.validate_audio("clip.wav", b"")


def test_text_renamed_to_wav_is_rejected():
    msg = ai.validate_audio("fake.wav", b"this is not audio at all")
    assert msg and "could not be read" in msg


def test_wav_with_no_frames_is_rejected():
    assert "no sound" in ai.validate_audio("clip.wav", make_wav(0))


def test_mp3_headers():
    assert ai.validate_audio("clip.mp3", b"ID3" + b"\x00" * 50) is None
    assert ai.validate_audio("clip.mp3", b"\xff\xfb" + b"\x00" * 50) is None
    assert "could not be read" in ai.validate_audio("clip.mp3", b"plain text, not mp3")


def test_file_too_big_is_rejected(monkeypatch):
    monkeypatch.setattr(ai, "MAX_AUDIO_BYTES", 100)
    assert "larger than" in ai.validate_audio("clip.mp3", b"ID3" + b"\x00" * 500)


def test_extension_is_case_insensitive():
    assert ai.validate_audio("CLIP.WAV", make_wav(1)) is None


def test_save_and_discard_temp_audio(monkeypatch, tmp_path):
    monkeypatch.setattr(ai, "AUDIO_DIR", tmp_path / "user_audio")
    path = ai.save_temp_audio(b"abc", "wav")
    assert path.exists() and path.suffix == ".wav" and path.parent == tmp_path / "user_audio"
    ai.discard_temp_audio(path)
    assert not path.exists()
    ai.discard_temp_audio(path)  # already gone: must not raise
    ai.discard_temp_audio(None)  # nothing to delete: must not raise


# ---- send_voice_message: save -> waveform -> process_message -> clean up ----
class _FakeError(Exception):
    pass


def _patch_services(monkeypatch, tmp_path, process):
    import src.schemas
    import src.services

    monkeypatch.setattr(ai, "AUDIO_DIR", tmp_path / "user_audio")
    monkeypatch.setattr(src.services, "process_message", process)
    monkeypatch.setattr(
        src.services,
        "get_audio_preview_data",
        lambda path: {"times": [0.0, 1.0], "amplitudes": [0.1, -0.1]},
    )
    return src.schemas.ServiceError


def test_send_voice_message_success_cleans_up(monkeypatch, tmp_path):
    seen = {}

    def process(user_id, text=None, audio_path=None):
        seen["existed"] = ai.Path(audio_path).exists()  # the file must exist during the call
        seen["path"] = audio_path
        return "TURN"

    _patch_services(monkeypatch, tmp_path, process)
    result = ai.send_voice_message("anon-1", ai.VoiceSelection("clip.wav", make_wav(1)))
    assert result.error is None and result.turn == "TURN"
    assert result.waveform is not None and len(result.waveform) == 2
    assert seen["existed"] is True
    assert not ai.Path(seen["path"]).exists()  # nothing left behind


def test_send_voice_message_service_error_is_friendly(monkeypatch, tmp_path):
    holder = {}

    def process(user_id, text=None, audio_path=None):
        holder["path"] = audio_path
        raise holder["error_class"]("The audio is too long. Please keep it under 30 seconds.")

    holder["error_class"] = _patch_services(monkeypatch, tmp_path, process)
    result = ai.send_voice_message("anon-1", ai.VoiceSelection("clip.wav", make_wav(1)))
    assert result.turn is None and "too long" in result.error
    assert not ai.Path(holder["path"]).exists()


def test_send_voice_message_unexpected_error_never_crashes(monkeypatch, tmp_path):
    def process(user_id, text=None, audio_path=None):
        raise RuntimeError("boom")

    _patch_services(monkeypatch, tmp_path, process)
    result = ai.send_voice_message("anon-1", ai.VoiceSelection("clip.wav", make_wav(1)))
    assert result.error == ai.ERR_UNEXPECTED


def test_send_voice_message_unique_file_names(monkeypatch, tmp_path):
    names = []

    def process(user_id, text=None, audio_path=None):
        names.append(ai.Path(audio_path).name)
        return "TURN"

    _patch_services(monkeypatch, tmp_path, process)
    sel = ai.VoiceSelection("clip.wav", make_wav(1))
    ai.send_voice_message("anon-1", sel)
    ai.send_voice_message("anon-1", sel)
    assert len(set(names)) == 2
