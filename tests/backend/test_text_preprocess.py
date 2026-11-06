"""Tests for src/text_emotion/preprocess.py (BE-006). Dummy sentences only."""

import pickle

import pytest

from src.schemas import ERR_EMPTY_TEXT, ServiceError
from src.text_emotion.preprocess import MAX_INPUT_CHARS, clean_text, prepare_input, tokenize


def test_clean_text_collapses_whitespace_and_keeps_case_punctuation():
    assert clean_text("  I   feel\tSAD...\n\nreally! ") == "I feel SAD... really!"


def test_clean_text_handles_none_and_non_strings():
    assert clean_text(None) == ""
    assert clean_text("") == ""
    assert clean_text(42) == "42"


def test_clean_text_removes_urls_mentions_and_placeholders():
    text = "Look at https://example.com/page and www.example.org, @someone said [NAME] left [RELIGION]"
    assert clean_text(text) == "Look at and said left"


def test_clean_text_keeps_emoji_and_normalises_apostrophes():
    assert clean_text("I can’t \U0001F622") == "I can't \U0001F622"


def test_clean_text_removes_control_characters():
    assert clean_text("hel\x00lo\x07 world") == "hello world"


def test_clean_text_truncates_long_input():
    cleaned = clean_text("word " * 5000)
    assert len(cleaned) <= MAX_INPUT_CHARS
    assert not cleaned.endswith(" ")


def test_tokenize_lowercases_and_keeps_contractions():
    assert tokenize("I DON'T feel okay, 100%!") == ["i", "don't", "feel", "okay", "100"]


def test_tokenize_emoji_only_and_blank_give_no_tokens():
    assert tokenize("\U0001F622\U0001F622") == []
    assert tokenize("   ") == []
    assert tokenize(None) == []


def test_tokenize_is_picklable_for_saved_models():
    assert pickle.loads(pickle.dumps(tokenize)) is tokenize


@pytest.mark.parametrize("blank", [None, "", "   \n\t", "https://example.com", "@someone"])
def test_prepare_input_rejects_nothing_to_analyse(blank):
    with pytest.raises(ServiceError) as error:
        prepare_input(blank)
    assert str(error.value) == ERR_EMPTY_TEXT


def test_prepare_input_returns_cleaned_text_and_accepts_emoji_only():
    assert prepare_input("  I am fine  ") == "I am fine"
    assert prepare_input("\U0001F622") == "\U0001F622"
