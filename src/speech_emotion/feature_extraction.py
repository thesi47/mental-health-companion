"""Audio features for speech emotion: MFCC, pitch and energy (BE-012).

``extract_features`` is the ONE function used both for training and for prediction, so the
two can never drift apart. Output: an array of shape ``(N_FRAMES, N_FEATURES)``:

- columns 0..39: 40 MFCCs
- column 40: log pitch (``librosa.yin``)
- column 41: log energy (RMS)

Every column is standardised inside the clip (mean 0, spread 1), which makes the result
less dependent on the microphone and the recording volume. Clips are cut or zero-padded to
``CLIP_SECONDS`` after trimming leading and trailing silence.

librosa and soundfile are imported only inside the functions, so importing this module is
cheap and the frontend laptop never needs them. No Streamlit code here.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src.schemas import ERR_AUDIO_UNREADABLE, ERR_EMPTY_AUDIO, ERR_FEATURE_UNAVAILABLE, ServiceError

SAMPLE_RATE = 16000
CLIP_SECONDS = 4.0
N_MFCC = 40
N_FFT = 1024
HOP_LENGTH = 512
N_SAMPLES = int(SAMPLE_RATE * CLIP_SECONDS)
N_FRAMES = 1 + N_SAMPLES // HOP_LENGTH  # 126
N_FEATURES = N_MFCC + 2
FEATURE_VERSION = 1  # bump when the features change; stored next to saved models and arrays
MAX_LOAD_SECONDS = 60.0  # never read more than this from one file, whatever its length
_TRIM_TOP_DB = 30
_MIN_SPEECH_SECONDS = 0.1


def _librosa():
    """Import librosa lazily; a missing library becomes the project's friendly error."""
    try:
        import librosa

        return librosa
    except ImportError as exc:
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc


def load_audio(path: str | Path) -> np.ndarray:
    """Read a wav/mp3 file as mono float samples at ``SAMPLE_RATE``."""
    librosa = _librosa()
    try:
        samples, _ = librosa.load(str(path), sr=SAMPLE_RATE, mono=True, duration=MAX_LOAD_SECONDS)
    except Exception as exc:  # corrupt file, unsupported codec, ...
        raise ServiceError(ERR_AUDIO_UNREADABLE) from exc
    return np.asarray(samples, dtype=np.float32)


def prepare_samples(samples: np.ndarray) -> np.ndarray:
    """Trim silence at both ends, then cut or zero-pad to exactly ``N_SAMPLES``."""
    librosa = _librosa()
    samples = np.asarray(samples, dtype=np.float32)
    if samples.size == 0 or not np.isfinite(samples).all() or float(np.max(np.abs(samples))) < 1e-4:
        raise ServiceError(ERR_EMPTY_AUDIO)
    trimmed, _ = librosa.effects.trim(samples, top_db=_TRIM_TOP_DB)
    if trimmed.size < int(_MIN_SPEECH_SECONDS * SAMPLE_RATE):
        raise ServiceError(ERR_EMPTY_AUDIO)
    if trimmed.size >= N_SAMPLES:
        return trimmed[:N_SAMPLES]
    return np.pad(trimmed, (0, N_SAMPLES - trimmed.size))


def _standardise(values: np.ndarray) -> np.ndarray:
    """Per-row standardisation over time (axis 1)."""
    mean = values.mean(axis=1, keepdims=True)
    spread = values.std(axis=1, keepdims=True)
    return (values - mean) / np.where(spread < 1e-6, 1.0, spread)


def features_from_samples(samples: np.ndarray) -> np.ndarray:
    """Feature array ``(N_FRAMES, N_FEATURES)`` from raw samples at ``SAMPLE_RATE``."""
    librosa = _librosa()
    clip = prepare_samples(samples)

    mfcc = librosa.feature.mfcc(y=clip, sr=SAMPLE_RATE, n_mfcc=N_MFCC, n_fft=N_FFT, hop_length=HOP_LENGTH)
    f0 = librosa.yin(clip, fmin=65, fmax=400, sr=SAMPLE_RATE, frame_length=2048, hop_length=HOP_LENGTH)
    rms = librosa.feature.rms(y=clip, frame_length=N_FFT, hop_length=HOP_LENGTH)[0]

    stacked = np.vstack([mfcc, np.log(np.maximum(f0, 1.0))[None, :], np.log(np.maximum(rms, 1e-5))[None, :]])
    stacked = _standardise(stacked)
    if stacked.shape[1] < N_FRAMES:  # defensive: keep the shape fixed whatever librosa returns
        stacked = np.pad(stacked, ((0, 0), (0, N_FRAMES - stacked.shape[1])))
    return np.ascontiguousarray(stacked[:, :N_FRAMES].T, dtype=np.float32)


def extract_features(path: str | Path) -> np.ndarray:
    """Feature array for one audio file (the single entry point for training and prediction)."""
    return features_from_samples(load_audio(path))


def build_feature_arrays(manifest, out_dir: str | Path, labels, limit: int | None = None) -> dict:
    """Extract features for a manifest (see ``dataset.build_manifest``) and save them as ``.npy``.

    Writes ``X_<split>.npy`` (float32, ``(n, N_FRAMES, N_FEATURES)``), ``y_<split>.npy`` (label
    indices into ``labels``) and ``speakers_<split>.npy``. Files that cannot be read are skipped
    and counted. Returns ``{"saved": {split: n}, "skipped": n, "labels": [...]}``.
    """
    labels = list(labels)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    skipped = 0
    saved: dict[str, int] = {}
    for split, part in manifest.groupby("split"):
        part = part.head(limit) if limit else part
        features, targets, speakers = [], [], []
        for row in part.itertuples():
            try:
                features.append(extract_features(row.path))
            except ServiceError:
                skipped += 1
                continue
            targets.append(labels.index(row.label))
            speakers.append(row.speaker)
        x = np.stack(features) if features else np.zeros((0, N_FRAMES, N_FEATURES), dtype=np.float32)
        np.save(out_dir / f"X_{split}.npy", x)
        np.save(out_dir / f"y_{split}.npy", np.asarray(targets, dtype=np.int64))
        np.save(out_dir / f"speakers_{split}.npy", np.asarray(speakers))
        saved[str(split)] = int(len(targets))
    return {"saved": saved, "skipped": skipped, "labels": labels, "feature_version": FEATURE_VERSION}
