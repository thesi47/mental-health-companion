"""Tests for src/utils/audio_utils.py and the deletion rules in services.py (BE-016)."""

import os
import wave
from pathlib import Path

import pytest

from config import settings
from src import services
from src.schemas import ServiceError
from src.utils import audio_utils


def make_wav(path: Path, seconds: float = 1.0, rate: int = 8000) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes(b"\x00\x01" * int(seconds * rate))
    return path


@pytest.fixture
def temp_dir(tmp_path, monkeypatch):
    """A fake USER_AUDIO_DIR, with all mock switches on and default audio limits."""
    folder = tmp_path / "user_audio"
    folder.mkdir()
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", folder)
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB"):
        monkeypatch.setattr(settings, name, True)
    monkeypatch.setattr(settings, "ALLOWED_AUDIO_FORMATS", ("wav", "mp3"))
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 30)
    return folder


# --- the deleter itself ----------------------------------------------------------------
def test_deletes_a_file_in_the_temp_folder(temp_dir):
    clip = make_wav(temp_dir / "abc123.wav")
    assert audio_utils.delete_temp_audio(str(clip)) is True
    assert not clip.exists()


def test_second_delete_is_harmless(temp_dir):
    clip = make_wav(temp_dir / "abc123.wav")
    assert audio_utils.delete_temp_audio(clip) is True
    assert audio_utils.delete_temp_audio(clip) is False


@pytest.mark.parametrize("bad", [None, "", "   ", "no/such/file.wav"])
def test_bad_input_returns_false_without_raising(temp_dir, bad):
    assert audio_utils.delete_temp_audio(bad) is False


def test_never_deletes_outside_the_temp_folder(temp_dir, tmp_path):
    outside = make_wav(tmp_path / "recording.wav")
    assert audio_utils.delete_temp_audio(outside) is False
    assert outside.exists()


def test_never_follows_dot_dot_out_of_the_folder(temp_dir, tmp_path):
    outside = make_wav(tmp_path / "recording.wav")
    sneaky = temp_dir / ".." / "recording.wav"
    assert audio_utils.delete_temp_audio(sneaky) is False
    assert outside.exists()


def test_never_deletes_files_in_subfolders(temp_dir):
    nested = make_wav(temp_dir / "sub" / "clip.wav")
    assert audio_utils.delete_temp_audio(nested) is False
    assert nested.exists()


def test_never_deletes_the_folder_itself(temp_dir):
    assert audio_utils.delete_temp_audio(temp_dir) is False
    assert temp_dir.is_dir()


def test_never_deletes_hidden_files(temp_dir):
    keep = temp_dir / ".gitkeep"
    keep.write_text("")
    assert audio_utils.delete_temp_audio(keep) is False
    assert keep.exists()


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="symlinks not available")
def test_symlink_to_a_file_outside_is_not_followed(temp_dir, tmp_path):
    target = make_wav(tmp_path / "precious.wav")
    link = temp_dir / "link.wav"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("cannot create symlinks here")
    assert audio_utils.delete_temp_audio(link) is False
    assert target.exists()


def test_explicit_folder_argument(tmp_path):
    folder = tmp_path / "elsewhere"
    clip = make_wav(folder / "x.wav")
    assert audio_utils.delete_temp_audio(clip, folder) is True


# --- the rule applied by the services (mock mode keeps the same behaviour) --------------
def test_analyze_audio_deletes_the_file_after_success(temp_dir):
    clip = make_wav(temp_dir / "ok.wav")
    assert services.analyze_audio(str(clip)).source == "speech"
    assert not clip.exists()


@pytest.mark.parametrize(
    "name, write",
    [
        ("notes.txt", lambda p: p.write_text("hello")),  # wrong type
        ("empty.wav", lambda p: p.write_bytes(b"")),  # empty
        ("broken.wav", lambda p: p.write_bytes(b"not a wav" * 10)),  # unreadable
    ],
)
def test_analyze_audio_deletes_rejected_files_too(temp_dir, name, write):
    clip = temp_dir / name
    write(clip)
    with pytest.raises(ServiceError):
        services.analyze_audio(str(clip))
    assert not clip.exists()


def test_analyze_audio_deletes_a_too_long_file(temp_dir, monkeypatch):
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 1)
    clip = make_wav(temp_dir / "long.wav", seconds=3)
    with pytest.raises(ServiceError):
        services.analyze_audio(str(clip))
    assert not clip.exists()


def test_analyze_audio_deletes_the_file_when_the_real_analysis_fails(temp_dir, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_SPEECH", False)

    def boom(_path):
        raise RuntimeError("model exploded")

    monkeypatch.setattr(services, "_real", lambda module, name: boom)
    clip = make_wav(temp_dir / "fails.wav")
    with pytest.raises(RuntimeError):
        services.analyze_audio(str(clip))
    assert not clip.exists()


def test_files_outside_the_temp_folder_are_left_alone(temp_dir, tmp_path):
    clip = make_wav(tmp_path / "mine.wav")
    services.analyze_audio(str(clip))
    assert clip.exists()


def test_preview_does_not_delete_the_file(temp_dir):
    clip = make_wav(temp_dir / "preview.wav")
    assert services.get_audio_preview_data(str(clip))["duration_seconds"] > 0
    assert clip.exists()
    services.analyze_audio(str(clip))
    assert not clip.exists()


def test_process_message_with_audio_deletes_it(temp_dir):
    clip = make_wav(temp_dir / "turn.wav")
    assert services.process_message("nick", audio_path=str(clip)).emotion.source == "speech"
    assert not clip.exists()


def test_process_message_deletes_audio_even_when_text_is_used(temp_dir):
    clip = make_wav(temp_dir / "unused.wav")
    turn = services.process_message("nick", text="I feel fine today", audio_path=str(clip))
    assert turn.emotion.source == "text"
    assert not clip.exists()


def test_process_message_deletes_audio_when_the_user_id_is_invalid(temp_dir):
    clip = make_wav(temp_dir / "orphan.wav")
    with pytest.raises(ServiceError):
        services.process_message("   ", audio_path=str(clip))
    assert not clip.exists()
