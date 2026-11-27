"""Find the speech datasets on disk, map their labels onto the project labels, split by speaker (BE-011).

Supported: RAVDESS (speech part), TESS and CREMA-D. The audio itself is never committed: it
lives in ``data/speech/`` (git-ignored). This module only reads file *names*, so it needs no
audio library. No Streamlit code here.

Expected folders (any depth below them is searched)::

    data/speech/ravdess/    e.g. Actor_01/03-01-06-01-02-01-12.wav
    data/speech/tess/       e.g. OAF_angry/OAF_back_angry.wav
    data/speech/crema_d/    e.g. AudioWAV/1001_DFA_ANG_XX.wav
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.schemas import EMOTION_LABELS

DATASETS: tuple[str, ...] = ("ravdess", "tess", "crema_d")
MANIFEST_COLUMNS = ["path", "label", "speaker", "dataset", "split", "original_label"]
SPLITS: tuple[str, ...] = ("train", "validation", "test")
AUDIO_SUFFIXES = {".wav"}

# --- RAVDESS: file name = modality-channel-emotion-intensity-statement-repetition-actor ---
RAVDESS_EMOTIONS: dict[str, str] = {
    "01": "neutral",
    "02": "calm",
    "03": "happy",
    "04": "sad",
    "05": "angry",
    "06": "fearful",
    "07": "disgust",
    "08": "surprised",
}
# --- CREMA-D: file name = actor_sentence_emotion_level, e.g. 1001_DFA_ANG_XX ---
CREMA_EMOTIONS: dict[str, str] = {
    "ANG": "anger",
    "DIS": "disgust",
    "FEA": "fear",
    "HAP": "happy",
    "NEU": "neutral",
    "SAD": "sad",
}
# --- TESS: file name = speaker_word_emotion, e.g. OAF_back_angry (speakers OAF and YAF) ---
TESS_EMOTIONS: dict[str, str] = {
    "angry": "anger",
    "disgust": "disgust",
    "fear": "fear",
    "happy": "happy",
    "neutral": "neutral",
    "sad": "sad",
    "ps": "pleasant_surprise",
    "pleasant_surprise": "pleasant_surprise",
}

# Dataset label -> project label. Same idea as the text mapping (disgust with anger, fear with
# stressed). Labels that are not listed are dropped and counted in the report.
SPEECH_TO_PROJECT: dict[str, str] = {
    "neutral": "neutral",
    "calm": "neutral",
    "happy": "happy",
    "sad": "sad",
    "anger": "angry",
    "angry": "angry",
    "disgust": "angry",
    "fear": "stressed",
    "fearful": "stressed",
}
# surprised and pleasant_surprise are dropped (the text mapping drops surprise too).


@dataclass
class SpeechMappingReport:
    """What happened to the files of one dataset while mapping (kept for the results log)."""

    dataset: str
    total: int = 0
    kept: int = 0
    skipped_unparsed: int = 0  # file name did not follow the dataset's pattern
    dropped_labels: dict = field(default_factory=dict)  # original label -> count dropped

    def as_dict(self) -> dict:
        return {
            "dataset": self.dataset,
            "total": self.total,
            "kept": self.kept,
            "skipped_unparsed": self.skipped_unparsed,
            "dropped_labels": dict(sorted(self.dropped_labels.items())),
        }


def map_speech_label(original: str) -> str | None:
    """Project label for a dataset label, or ``None`` if that label is dropped."""
    return SPEECH_TO_PROJECT.get(original.strip().lower())


# --- file name parsers: each returns (original_label, speaker) or None -------------------
def parse_ravdess(name: str) -> tuple[str, str] | None:
    """RAVDESS speech file (audio-only, speech channel); songs and video files give ``None``."""
    parts = Path(name).stem.split("-")
    if len(parts) != 7 or not all(p.isdigit() and len(p) == 2 for p in parts):
        return None
    modality, channel, emotion, _intensity, _statement, _repetition, actor = parts
    if modality != "03" or channel != "01" or emotion not in RAVDESS_EMOTIONS:
        return None
    return RAVDESS_EMOTIONS[emotion], f"ravdess_{actor}"


def parse_crema(name: str) -> tuple[str, str] | None:
    parts = Path(name).stem.split("_")
    if len(parts) != 4 or not re.fullmatch(r"\d{4}", parts[0]) or parts[2] not in CREMA_EMOTIONS:
        return None
    return CREMA_EMOTIONS[parts[2]], f"crema_{parts[0]}"


def parse_tess(name: str) -> tuple[str, str] | None:
    stem = Path(name).stem.lower()
    match = re.fullmatch(r"(oaf|yaf)_[a-z']+_(angry|disgust|fear|happy|neutral|sad|ps|pleasant_surprise)", stem)
    if not match:
        return None
    return TESS_EMOTIONS[match.group(2)], f"tess_{match.group(1).upper()}"


PARSERS = {"ravdess": parse_ravdess, "tess": parse_tess, "crema_d": parse_crema}


def scan_dataset(dataset: str, root: str | Path) -> tuple[list[dict], SpeechMappingReport]:
    """Rows (path, label, speaker, dataset, original_label) for every usable file below ``root``."""
    if dataset not in PARSERS:
        raise ValueError(f"Unknown speech dataset: {dataset!r}")
    parse = PARSERS[dataset]
    report = SpeechMappingReport(dataset)
    rows: list[dict] = []
    root = Path(root)
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in AUDIO_SUFFIXES):
        report.total += 1
        parsed = parse(path.name)
        if parsed is None:
            report.skipped_unparsed += 1
            continue
        original, speaker = parsed
        label = map_speech_label(original)
        if label is None:
            report.dropped_labels[original] = report.dropped_labels.get(original, 0) + 1
            continue
        report.kept += 1
        rows.append(
            {
                "path": str(path),
                "label": label,
                "speaker": speaker,
                "dataset": dataset,
                "original_label": original,
            }
        )
    return rows, report


def assign_speaker_splits(
    speakers, seed: int = 42, fractions: tuple[float, float, float] = (0.70, 0.15, 0.15)
) -> dict[str, str]:
    """Give every speaker to exactly one split, so no voice is in both training and test.

    Deterministic for the same speakers and seed. With at least three speakers every split gets one.
    """
    unique = sorted(set(speakers))
    random.Random(seed).shuffle(unique)
    n = len(unique)
    if n == 0:
        return {}
    if n < 3:  # too few voices to separate: everything is training data
        return dict.fromkeys(unique, "train")
    n_val = max(1, round(n * fractions[1]))
    n_test = max(1, round(n * fractions[2]))
    n_train = n - n_val - n_test
    names = ["train"] * n_train + ["validation"] * n_val + ["test"] * n_test
    return dict(zip(unique, names))


def build_manifest(
    roots: dict[str, str | Path], seed: int = 42
) -> tuple[pd.DataFrame, list[SpeechMappingReport]]:
    """Scan the given datasets (``{"ravdess": folder, ...}``) and add the speaker-based split."""
    rows: list[dict] = []
    reports: list[SpeechMappingReport] = []
    for dataset, root in roots.items():
        found, report = scan_dataset(dataset, root)
        rows.extend(found)
        reports.append(report)
    frame = pd.DataFrame(rows, columns=[c for c in MANIFEST_COLUMNS if c != "split"])
    split_of = assign_speaker_splits(frame["speaker"], seed=seed)
    frame["split"] = frame["speaker"].map(split_of)
    return frame[MANIFEST_COLUMNS], reports


def class_counts(manifest: pd.DataFrame) -> dict[str, int]:
    """Number of files per project label (every label is listed, also with 0)."""
    counts = manifest["label"].value_counts().to_dict() if len(manifest) else {}
    return {label: int(counts.get(label, 0)) for label in EMOTION_LABELS}
