"""Tests for src/speech_emotion/dataset.py (BE-011). Only empty dummy files with dataset-style names."""

import pytest

from src.schemas import EMOTION_LABELS
from src.speech_emotion import dataset as ds


def touch(root, *names):
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")


def test_every_mapped_label_is_a_project_label():
    assert set(ds.SPEECH_TO_PROJECT.values()) <= set(EMOTION_LABELS)


@pytest.mark.parametrize(
    "original, label",
    [("calm", "neutral"), ("disgust", "angry"), ("fear", "stressed"), ("fearful", "stressed"), ("happy", "happy")],
)
def test_label_mapping(original, label):
    assert ds.map_speech_label(original) == label


@pytest.mark.parametrize("original", ["surprised", "pleasant_surprise", "boredom", ""])
def test_unmapped_labels_are_dropped(original):
    assert ds.map_speech_label(original) is None


def test_parse_ravdess():
    assert ds.parse_ravdess("03-01-06-01-02-01-12.wav") == ("fearful", "ravdess_12")
    assert ds.parse_ravdess("03-01-01-01-01-01-03.wav") == ("neutral", "ravdess_03")
    assert ds.parse_ravdess("03-02-06-01-02-01-12.wav") is None  # song channel
    assert ds.parse_ravdess("02-01-06-01-02-01-12.wav") is None  # video modality
    assert ds.parse_ravdess("03-01-09-01-02-01-12.wav") is None  # unknown emotion
    assert ds.parse_ravdess("clip.wav") is None


def test_parse_crema():
    assert ds.parse_crema("1001_DFA_ANG_XX.wav") == ("anger", "crema_1001")
    assert ds.parse_crema("1091_WSI_NEU_XX.wav") == ("neutral", "crema_1091")
    assert ds.parse_crema("1001_DFA_XXX_XX.wav") is None
    assert ds.parse_crema("clip.wav") is None


def test_parse_tess():
    assert ds.parse_tess("OAF_back_angry.wav") == ("anger", "tess_OAF")
    assert ds.parse_tess("YAF_dog_sad.wav") == ("sad", "tess_YAF")
    assert ds.parse_tess("OAF_bar_ps.wav") == ("pleasant_surprise", "tess_OAF")
    assert ds.parse_tess("XYZ_dog_sad.wav") is None


def test_scan_counts_kept_dropped_and_unparsed(tmp_path):
    touch(
        tmp_path,
        "Actor_01/03-01-03-01-01-01-01.wav",  # happy
        "Actor_01/03-01-08-01-01-01-01.wav",  # surprised -> dropped
        "Actor_01/03-02-03-01-01-01-01.wav",  # song -> unparsed
        "Actor_01/readme.txt",  # not audio, ignored
    )
    rows, report = ds.scan_dataset("ravdess", tmp_path)
    assert [r["label"] for r in rows] == ["happy"]
    assert (report.total, report.kept, report.skipped_unparsed) == (3, 1, 1)
    assert report.dropped_labels == {"surprised": 1}
    assert report.as_dict()["dataset"] == "ravdess"


def test_scan_unknown_dataset_raises(tmp_path):
    with pytest.raises(ValueError):
        ds.scan_dataset("nope", tmp_path)


def test_speaker_split_never_shares_a_speaker_and_is_deterministic():
    speakers = [f"s{i:02d}" for i in range(40)] * 3
    first = ds.assign_speaker_splits(speakers)
    assert first == ds.assign_speaker_splits(speakers)
    assert set(first.values()) == set(ds.SPLITS)
    assert len(first) == 40  # one split per speaker
    assert first != ds.assign_speaker_splits(speakers, seed=7)


def test_split_with_very_few_speakers():
    assert ds.assign_speaker_splits([]) == {}
    assert set(ds.assign_speaker_splits(["a", "b"]).values()) == {"train"}
    assert set(ds.assign_speaker_splits(["a", "b", "c"]).values()) == set(ds.SPLITS)


def test_build_manifest_combines_datasets_and_splits_by_speaker(tmp_path):
    names = []
    for actor in range(1, 13):
        for emotion in ("01", "03", "04", "05"):
            names.append(f"Actor_{actor:02d}/03-01-{emotion}-01-01-01-{actor:02d}.wav")
    touch(tmp_path / "ravdess", *names)
    touch(tmp_path / "tess", "OAF_back_angry.wav", "YAF_back_sad.wav", "OAF_bar_ps.wav")
    touch(tmp_path / "crema_d", "AudioWAV/1001_DFA_FEA_XX.wav", "AudioWAV/1002_DFA_HAP_XX.wav")

    manifest, reports = ds.build_manifest(
        {name: tmp_path / name for name in ("ravdess", "tess", "crema_d")}
    )
    assert list(manifest.columns) == ds.MANIFEST_COLUMNS
    assert len(manifest) == 48 + 2 + 2
    assert {r.dataset: r.dropped_labels for r in reports}["tess"] == {"pleasant_surprise": 1}
    assert set(manifest["split"]) <= set(ds.SPLITS)
    assert manifest.groupby("speaker")["split"].nunique().max() == 1  # a voice is in one split only
    counts = ds.class_counts(manifest)
    assert set(counts) == set(EMOTION_LABELS) and counts["stressed"] == 1


def test_class_counts_of_an_empty_manifest():
    import pandas as pd

    assert ds.class_counts(pd.DataFrame(columns=ds.MANIFEST_COLUMNS)) == dict.fromkeys(EMOTION_LABELS, 0)
