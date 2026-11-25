"""Tests for src/speech_emotion/feature_extraction.py (BE-012). Synthetic tones only, no real voices."""

import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("librosa")

from src.schemas import EMOTION_LABELS, ERR_AUDIO_UNREADABLE, ERR_EMPTY_AUDIO, ServiceError
from src.speech_emotion import feature_extraction as fe

REPO_ROOT = Path(__file__).resolve().parents[2]


def write_wav(path: Path, samples: np.ndarray, rate: int = fe.SAMPLE_RATE) -> Path:
    data = (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(rate)
        clip.writeframes(data)
    return path


def tone(seconds: float, hz: float = 220.0, rate: int = fe.SAMPLE_RATE, amplitude: float = 0.5) -> np.ndarray:
    t = np.arange(int(seconds * rate)) / rate
    wobble = 1 + 0.3 * np.sin(2 * np.pi * 3 * t)
    return amplitude * wobble * np.sin(2 * np.pi * hz * t)


def test_constants_are_consistent():
    assert fe.N_FRAMES == 126 and fe.N_FEATURES == 42 and fe.N_SAMPLES == 64000


@pytest.mark.parametrize("seconds", [0.5, 2.0, 4.0, 10.0])
def test_shape_is_fixed_whatever_the_clip_length(tmp_path, seconds):
    features = fe.extract_features(write_wav(tmp_path / "clip.wav", tone(seconds)))
    assert features.shape == (fe.N_FRAMES, fe.N_FEATURES)
    assert features.dtype == np.float32
    assert np.isfinite(features).all()


def test_features_are_deterministic(tmp_path):
    path = write_wav(tmp_path / "clip.wav", tone(2.0))
    assert np.array_equal(fe.extract_features(path), fe.extract_features(path))


def test_columns_are_standardised_inside_the_clip(tmp_path):
    features = fe.extract_features(write_wav(tmp_path / "clip.wav", tone(3.0)))
    assert np.abs(features.mean(axis=0)).max() < 1e-3


def test_volume_changes_do_not_change_the_features_much(tmp_path):
    quiet = fe.extract_features(write_wav(tmp_path / "quiet.wav", tone(3.0, amplitude=0.1)))
    loud = fe.extract_features(write_wav(tmp_path / "loud.wav", tone(3.0, amplitude=0.6)))
    assert np.abs(quiet - loud).mean() < 0.3


def test_different_sounds_give_different_features(tmp_path):
    low = fe.extract_features(write_wav(tmp_path / "low.wav", tone(3.0, hz=150)))
    high = fe.extract_features(write_wav(tmp_path / "high.wav", tone(3.0, hz=350)))
    assert np.abs(low - high).mean() > 0.05


def test_other_sample_rates_are_resampled(tmp_path):
    features = fe.extract_features(write_wav(tmp_path / "clip.wav", tone(2.0, rate=8000), rate=8000))
    assert features.shape == (fe.N_FRAMES, fe.N_FEATURES)


def test_silence_is_rejected(tmp_path):
    with pytest.raises(ServiceError, match=ERR_EMPTY_AUDIO):
        fe.extract_features(write_wav(tmp_path / "silent.wav", np.zeros(16000)))


def test_garbage_bytes_are_rejected(tmp_path):
    path = tmp_path / "broken.wav"
    path.write_bytes(b"this is not audio at all" * 20)
    with pytest.raises(ServiceError, match=ERR_AUDIO_UNREADABLE):
        fe.extract_features(path)


def test_build_feature_arrays_saves_npy_files_and_skips_bad_files(tmp_path):
    good = [write_wav(tmp_path / f"g{i}.wav", tone(1.0, hz=200 + 40 * i)) for i in range(3)]
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"nope" * 50)
    manifest = pd.DataFrame(
        {
            "path": [str(p) for p in [*good, bad]],
            "label": ["happy", "sad", "angry", "neutral"],
            "speaker": ["a", "b", "c", "d"],
            "split": ["train", "train", "test", "test"],
        }
    )
    summary = fe.build_feature_arrays(manifest, tmp_path / "out", EMOTION_LABELS)
    assert summary["saved"] == {"test": 1, "train": 2} and summary["skipped"] == 1
    x = np.load(tmp_path / "out" / "X_train.npy")
    y = np.load(tmp_path / "out" / "y_train.npy")
    assert x.shape == (2, fe.N_FRAMES, fe.N_FEATURES)
    assert list(y) == [EMOTION_LABELS.index("happy"), EMOTION_LABELS.index("sad")]


def test_importing_the_module_does_not_load_librosa():
    code = "import sys; import src.speech_emotion.feature_extraction; print('librosa' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"
