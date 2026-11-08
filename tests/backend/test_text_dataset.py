"""Tests for the text label mapping and dataset preparation (BE-005). Dummy sentences only."""

import pandas as pd
import pytest

from src.schemas import EMOTION_LABELS
from src.text_emotion import labels
from src.text_emotion.dataset import (
    class_distribution,
    imbalance_ratio,
    prepare_dair,
    prepare_goemotions,
    read_goemotions_tsv,
)


def test_goemotions_label_list_matches_official_order():
    assert len(labels.GOEMOTIONS_LABELS) == 28
    assert labels.GOEMOTIONS_LABELS[0] == "admiration"
    assert labels.GOEMOTIONS_LABELS[27] == "neutral"
    assert labels.GOEMOTIONS_LABELS.index("joy") == 17
    assert labels.GOEMOTIONS_LABELS.index("sadness") == 25


def test_mapping_matches_decisions_table():
    expected = {
        "happy": {"joy", "amusement", "excitement", "gratitude", "pride", "relief", "optimism"},
        "sad": {"sadness", "grief", "disappointment", "remorse"},
        "angry": {"anger", "annoyance", "disgust"},
        "stressed": {"nervousness", "fear"},
        "neutral": {"neutral"},
    }
    for project, names in expected.items():
        assert {k for k, v in labels.GOEMOTIONS_TO_PROJECT.items() if v == project} == names
    dropped = set(labels.GOEMOTIONS_LABELS) - set(labels.GOEMOTIONS_TO_PROJECT)
    assert dropped == {
        "admiration", "approval", "caring", "confusion", "curiosity", "desire",
        "disapproval", "embarrassment", "love", "realization", "surprise",
    }  # fmt: skip
    assert set(labels.GOEMOTIONS_TO_PROJECT.values()) == set(EMOTION_LABELS)


def test_map_goemotions_single_label_only():
    assert labels.map_goemotions(["sadness"]) == "sad"
    assert labels.map_goemotions(["joy", "amusement"]) is None  # multi-label is dropped
    assert labels.map_goemotions(["curiosity"]) is None  # dropped class
    assert labels.map_goemotions([]) is None


def test_goemotions_names_rejects_unknown_id():
    assert labels.goemotions_names([27]) == ["neutral"]
    with pytest.raises(ValueError):
        labels.goemotions_names([28])


def test_dair_mapping():
    assert labels.map_dair(0) == "sad"
    assert labels.map_dair("joy") == "happy"
    assert labels.map_dair(2) == "happy"  # love
    assert labels.map_dair(4) == "stressed"  # fear
    assert labels.map_dair(5) is None  # surprise
    with pytest.raises(ValueError):
        labels.map_dair(6)


def _goemotions_frame():
    return pd.DataFrame(
        {
            "text": ["a", "b", "c", "d", "e"],
            "label_ids": ["25", "17,1", "6", "27", "14"],  # sad, multi, confusion, neutral, fear
        }
    )


def test_prepare_goemotions_keeps_and_counts():
    df, report = prepare_goemotions(_goemotions_frame(), "train")
    assert list(df["label"]) == ["sad", "neutral", "stressed"]
    assert set(df["split"]) == {"train"} and set(df["source"]) == {"goemotions"}
    assert report.total == 5 and report.kept == 3
    assert report.dropped_multi_label == 1 and report.dropped_unmapped == 1
    assert report.dropped_labels == {"confusion": 1}
    assert report.total == report.kept + report.dropped_multi_label + report.dropped_unmapped


def test_prepare_dair_accepts_ids_and_names():
    df, report = prepare_dair(pd.DataFrame({"text": ["a", "b", "c"], "label": [0, "joy", 5]}), "test")
    assert list(df["label"]) == ["sad", "happy"]
    assert report.dropped_unmapped == 1 and report.dropped_labels == {"5": 1}


def test_class_distribution_lists_every_label_and_imbalance():
    counts = class_distribution(pd.DataFrame({"label": ["sad", "sad", "happy", "happy", "happy", "happy"]}))
    assert list(counts.index) == list(EMOTION_LABELS)
    assert counts["stressed"] == 0 and counts["happy"] == 4
    assert imbalance_ratio(counts) == 2.0
    assert imbalance_ratio(class_distribution(pd.DataFrame({"label": []}))) == 1.0


def test_read_goemotions_tsv_handles_quotes_and_commas(tmp_path):
    path = tmp_path / "train.tsv"
    path.write_text('He said "wow", really\t17\tid1\nsecond one\t3,4\tid2\n', encoding="utf-8")
    df = read_goemotions_tsv(path)
    assert list(df["text"]) == ['He said "wow", really', "second one"]
    assert list(df["label_ids"]) == ["17", "3,4"]
