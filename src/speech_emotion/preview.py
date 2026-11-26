"""Waveform preview data for the frontend to plot (BE-017, optional).

``get_audio_preview_data`` returns the same shape as the mock (decision of 2026-11-02)::

    {"sample_rate": 16000, "duration_seconds": 3.2, "times": [...], "amplitudes": [...]}

The waveform is reduced to at most ``MAX_POINTS`` points, so plotting is cheap: the clip is cut
into equal pieces and each piece keeps its largest peak (with its sign), which shows loud and
quiet parts the way an audio editor does. Plain lists only, no Streamlit. The file is NOT
deleted here (the frontend previews first, then calls ``analyze_audio``, which deletes it).
"""

from __future__ import annotations

import numpy as np

from config import settings
from src.schemas import ERR_AUDIO_TOO_LONG, ServiceError
from src.speech_emotion import feature_extraction as fe
from src.utils.audio_utils import validate_audio_file

MAX_POINTS = 1000


def downsample_peaks(samples: np.ndarray, max_points: int = MAX_POINTS) -> np.ndarray:
    """At most ``max_points`` values; each is the sample with the largest size in its piece."""
    samples = np.asarray(samples, dtype=np.float32)
    if samples.size <= max_points:
        return samples
    edges = np.linspace(0, samples.size, max_points + 1).astype(int)
    peaks = np.empty(max_points, dtype=np.float32)
    for i in range(max_points):
        piece = samples[edges[i] : edges[i + 1]]
        peaks[i] = piece[np.argmax(np.abs(piece))]
    return peaks


def get_audio_preview_data(audio_path: str) -> dict:
    """Preview arrays for one audio file; ``ServiceError`` for files that cannot be used."""
    path = validate_audio_file(audio_path)
    samples = fe.load_audio(path)
    duration = samples.size / fe.SAMPLE_RATE
    if duration > settings.MAX_AUDIO_SECONDS:
        raise ServiceError(ERR_AUDIO_TOO_LONG.format(max_seconds=settings.MAX_AUDIO_SECONDS))
    peaks = np.clip(downsample_peaks(samples), -1.0, 1.0)
    times = np.linspace(0.0, duration, num=len(peaks)) if len(peaks) > 1 else np.zeros(len(peaks))
    return {
        "sample_rate": fe.SAMPLE_RATE,
        "duration_seconds": round(float(duration), 3),
        "times": [round(float(t), 3) for t in times],
        "amplitudes": [round(float(a), 4) for a in peaks],
    }
