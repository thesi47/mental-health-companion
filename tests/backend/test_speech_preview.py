"""Tests for src/speech_emotion/preview.py (BE-017) and the real branch of get_audio_preview_data."""

import json
import wave

import numpy as np
import pytest

pytest.importorskip("librosa")

from config import settings
from src import mock_data, services
from src.schemas import ServiceError
from src.speech_emotion import preview


def write_wav(path, samples, rate=16000):
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return path


def tone(seconds, hz=220.0, rate=16000, amplitude=0.5):
    t = np.arange(int(seconds * rate)) / rate
    return amplitude * np.sin(2 * np.pi * hz * t)


@pytest.fixture(autouse=True)
def limits(monkeypatch):
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 30)
    monkeypatch.setattr(settings, "ALLOWED_AUDIO_FORMATS", ("wav", "mp3"))


def test_same_keys_and_types_as_the_mock(tmp_path):
    real = preview.get_audio_preview_data(str(write_wav(tmp_path / "a.wav", tone(3))))
    fake = mock_data.preview_for(str(tmp_path / "a.wav"))
    assert set(real) == set(fake)
    assert real["sample_rate"] == 16000 and real["duration_seconds"] == pytest.approx(3.0, abs=0.01)
    assert len(real["times"]) == len(real["amplitudes"]) <= preview.MAX_POINTS
    assert all(isinstance(v, float) for v in real["times"] + real["amplitudes"])


def test_json_serialisable(tmp_path):
    json.dumps(preview.get_audio_preview_data(str(write_wav(tmp_path / "a.wav", tone(1)))))


def test_times_start_at_zero_and_end_at_the_duration(tmp_path):
    data = preview.get_audio_preview_data(str(write_wav(tmp_path / "a.wav", tone(2))))
    assert data["times"][0] == 0.0
    assert data["times"][-1] == pytest.approx(data["duration_seconds"], abs=0.01)
    assert data["times"] == sorted(data["times"])


def test_amplitudes_stay_between_minus_one_and_one(tmp_path):
    data = preview.get_audio_preview_data(str(write_wav(tmp_path / "a.wav", tone(2, amplitude=1.5))))
    assert max(map(abs, data["amplitudes"])) <= 1.0


def test_short_clip_keeps_every_sample():
    samples = np.array([0.1, -0.2, 0.3], dtype=np.float32)
    assert list(preview.downsample_peaks(samples, 10)) == pytest.approx(list(samples))


def test_downsampling_keeps_the_peaks_with_their_sign():
    samples = np.zeros(10_000, dtype=np.float32)
    samples[1234] = -0.9
    samples[8000] = 0.7
    peaks = preview.downsample_peaks(samples, 100)
    assert len(peaks) == 100 and peaks.min() == pytest.approx(-0.9) and peaks.max() == pytest.approx(0.7)


def test_a_loud_part_shows_up_louder_than_a_quiet_part(tmp_path):
    clip = np.concatenate([tone(1, amplitude=0.05), tone(1, amplitude=0.8)])
    data = preview.get_audio_preview_data(str(write_wav(tmp_path / "a.wav", clip)))
    half = len(data["amplitudes"]) // 2
    assert max(map(abs, data["amplitudes"][half:])) > 5 * max(map(abs, data["amplitudes"][:half]))


def test_silent_clip_can_be_previewed(tmp_path):
    data = preview.get_audio_preview_data(str(write_wav(tmp_path / "s.wav", np.zeros(8000)), ))
    assert set(data["amplitudes"]) == {0.0}


@pytest.mark.parametrize("name, content", [("e.wav", b""), ("t.txt", b"hi"), ("b.wav", b"x" * 80)])
def test_bad_files_raise_service_errors(tmp_path, name, content):
    (tmp_path / name).write_bytes(content)
    with pytest.raises(ServiceError):
        preview.get_audio_preview_data(str(tmp_path / name))


def test_too_long_uses_the_configured_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MAX_AUDIO_SECONDS", 1)
    with pytest.raises(ServiceError):
        preview.get_audio_preview_data(str(write_wav(tmp_path / "long.wav", tone(3))))


def test_preview_never_deletes_the_file(tmp_path, monkeypatch):
    uploads = tmp_path / "user_audio"
    uploads.mkdir()
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", uploads)
    clip = write_wav(uploads / "keep.wav", tone(1))
    preview.get_audio_preview_data(str(clip))
    assert clip.exists()


def test_services_uses_the_real_preview_when_the_switch_is_off(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_SPEECH", False)
    data = services.get_audio_preview_data(str(write_wav(tmp_path / "a.wav", tone(2))))
    assert data["duration_seconds"] == pytest.approx(2.0, abs=0.01)
