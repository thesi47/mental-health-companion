"""Tests for src/chatbot (BE-022, BE-023, BE-024) and the real get_reply / process_message wiring.

Dummy data only: nicknames like "test-user", fixed seeds, no real messages.
"""

import random
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from config import settings
from src import services
from src.chatbot import response_generator as rg
from src.chatbot import suggestions as sg
from src.database import interim_history
from src.schemas import EMOTION_LABELS, RISK_LEVELS, RISK_TRENDS, BotReply, EmotionResult, HistoryRecord, RiskResult

REPO_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 4, 12, 0, 0)

# Wording that must never appear in any reply, tip or question.
DENY = [
    r"diagnos", r"disorder", r"depress", r"anxiety", r"illness", r"patient", r"symptom", r"therap", r"psychiat",
    r"medicat", r"medicine", r"\bdose\b", r"\bpills?\b", r"\bcure\b", r"treatment",
    r"suicid", r"kill", r"\bdie\b", r"\bdead\b", r"self-harm", r"hurt yourself",
    r"calm down", r"cheer up", r"get over it", r"snap out", r"stop being", r"overreact", r"\bat least\b",
    r"not a big deal", r"just relax", r"look on the bright side", r"everything happens for a reason",
    r"you should", r"you must", r"you have to", r"you need to", r"you always", r"you never",
    r"worthless", r"hopeless", r"give up", r"your fault", r"weak",
]
DENY_RE = re.compile("|".join(DENY), re.IGNORECASE)


@pytest.fixture(autouse=True)
def clean_history():
    interim_history.reset_all()
    yield
    interim_history.reset_all()


def emo(label="sad", conf=0.8, source="text"):
    return EmotionResult(label, conf, {label: conf}, source)


def risk(level="moderate", trend="steady"):
    return RiskResult({"low": 0.2, "moderate": 0.5, "high": 0.8}[level], level, trend, [])


def add(user, label, hours_ago=1.0):
    interim_history.add(
        user, HistoryRecord(NOW - timedelta(hours=hours_ago), label, 0.8, 0.0, "low", "text")
    )


def full_text(reply):
    return " ".join([reply.message, reply.follow_up, *reply.suggestions])


# --- tone: every template, tip and question -------------------------------------------------
@pytest.mark.parametrize("text", rg.all_texts() + sg.all_tips())
def test_no_template_or_tip_has_forbidden_wording(text):
    assert not DENY_RE.search(text), text


@pytest.mark.parametrize("text", rg.all_texts() + sg.all_tips())
def test_no_template_or_tip_has_a_phone_number(text):
    assert not re.search(r"\d{3,}", text), text
    assert "+" not in text


def test_tips_are_short_and_self_contained():
    for tip in sg.all_tips():
        assert 10 <= len(tip) <= 120, tip
        assert tip[0].isupper() and tip.endswith("."), tip


def test_messages_and_questions_have_sensible_sizes():
    for level_map in rg.MESSAGES.values():
        for variants in level_map.values():
            assert len(variants) >= 3
            assert len(set(variants)) == len(variants)
            assert all(20 <= len(m) <= 220 for m in variants)
    for text in [q for qs in rg.FOLLOW_UPS.values() for q in qs] + [
        rg.FOLLOW_UP_TRUSTED, rg.FOLLOW_UP_CHECK_IN, rg.FOLLOW_UP_FALLING, rg.FOLLOW_UP_CRISIS,
    ]:
        assert text.endswith("?") and len(text) <= 80, text


# --- coverage: every emotion x every risk level ------------------------------------------------
@pytest.mark.parametrize("label", EMOTION_LABELS)
@pytest.mark.parametrize("level", RISK_LEVELS)
@pytest.mark.parametrize("trend", RISK_TRENDS)
@pytest.mark.parametrize("source", ["text", "speech"])
def test_every_combination_has_a_complete_reply(label, level, trend, source):
    for seed in range(4):
        reply = rg.build_reply(emo(label, 0.8, source), risk(level, trend), [], turn_number=seed, seed=seed)
        assert isinstance(reply, BotReply)
        assert reply.message.strip()
        assert len(reply.suggestions) == (4 if level == "high" else 3)
        assert len(set(reply.suggestions)) == len(reply.suggestions)
        assert isinstance(reply.follow_up, str)
        assert not DENY_RE.search(full_text(reply)), full_text(reply)


def test_every_tip_set_uses_different_kinds():
    kind_of = {tip: kind for items in sg.TIPS.values() for kind, tip in items}
    for label in EMOTION_LABELS:
        for seed in range(30):
            tips = sg.pick_suggestions(label, "low", random.Random(seed))
            assert len({kind_of[t] for t in tips}) == 3


def test_every_emotion_has_enough_tips():
    assert set(sg.TIPS) == set(EMOTION_LABELS)
    for label in EMOTION_LABELS:
        assert len(sg.TIPS[label]) >= 5


def test_heavy_emotion_at_moderate_or_high_risk_always_gets_a_connect_tip():
    kind_of = {tip: kind for items in sg.TIPS.values() for kind, tip in items}
    for label in sg.HEAVY_EMOTIONS:
        for level in ("moderate", "high"):
            for seed in range(30):
                tips = sg.pick_suggestions(label, level, random.Random(seed))
                assert any(kind_of.get(t) == "connect" for t in tips)


def test_high_risk_points_to_a_trusted_person_or_a_professional():
    for label in EMOTION_LABELS:
        reply = rg.build_reply(emo(label), risk("high"), [], seed=1)
        assert sg.TRUSTED_PERSON_TIP in reply.suggestions
        assert reply.suggestions[-1] == sg.TRUSTED_PERSON_TIP
        assert "professional" in sg.TRUSTED_PERSON_TIP
        assert reply.follow_up == rg.FOLLOW_UP_TRUSTED


def test_low_risk_has_no_trusted_person_tip():
    assert sg.TRUSTED_PERSON_TIP not in rg.build_reply(emo("sad"), risk("low"), [], seed=1).suggestions


# --- robustness ----------------------------------------------------------------------------
def test_unknown_label_level_trend_and_confidence_do_not_crash():
    weird = EmotionResult("confused", float("nan"), {}, "somewhere")
    reply = rg.build_reply(weird, RiskResult(0.5, "extreme", "sideways", []), [], seed=3)
    assert reply.message and len(reply.suggestions) >= 3
    reply = rg.build_reply(EmotionResult("sad", "oops", {}, "text"), risk("low"), None, seed=3)
    assert reply.message


def test_low_confidence_admits_it_may_be_wrong():
    sure = rg.build_reply(emo("sad", 0.9), risk(), [], seed=2)
    unsure = rg.build_reply(emo("sad", 0.3), risk(), [], seed=2)
    assert rg.HEDGE_LOW_CONFIDENCE not in sure.message
    assert unsure.message.startswith(rg.HEDGE_LOW_CONFIDENCE)


def test_speech_results_say_it_is_only_a_rough_sense():
    reply = rg.build_reply(emo("sad", 0.95, "speech"), risk(), [], seed=2)
    assert reply.message.startswith(rg.HEDGE_SPEECH)


# --- determinism and variety -------------------------------------------------------------------
def test_same_seed_gives_the_same_reply_and_seeds_give_variety():
    a = rg.build_reply(emo("sad"), risk(), [], seed=7)
    b = rg.build_reply(emo("sad"), risk(), [], seed=7)
    assert a == b
    messages = {rg.build_reply(emo("sad"), risk(), [], seed=s).message for s in range(40)}
    assert len(messages) == 3
    tip_sets = {tuple(rg.build_reply(emo("sad"), risk(), [], seed=s).suggestions) for s in range(40)}
    assert len(tip_sets) > 5


def test_get_reply_changes_between_turns_but_not_for_the_same_state():
    first = rg.get_reply("test-user", emo("sad"), risk())
    assert rg.get_reply("test-user", emo("sad"), risk()) == first  # nothing saved in between
    seen = {first.message}
    for _ in range(6):
        add("test-user", "sad", hours_ago=0.1)
        seen.add(rg.get_reply("test-user", emo("sad"), risk()).message)
    assert len(seen) > 1


def test_users_get_independent_replies():
    add("one", "sad")
    assert rg.get_reply("two", emo("happy"), risk("low")).message


# --- follow-up logic (BE-024) --------------------------------------------------------------------
def follow(label="sad", level="moderate", trend="steady", recent=(), turn=0, seed=0):
    return rg.choose_follow_up(label, level, trend, list(recent), turn, random.Random(seed))


def test_high_risk_asks_about_reaching_out_to_someone():
    assert follow(level="high") == rg.FOLLOW_UP_TRUSTED


def test_heavy_streak_suggests_a_pause_and_a_later_check_in():
    assert follow("sad", recent=["sad", "sad"]) == rg.FOLLOW_UP_CHECK_IN
    assert follow("stressed", recent=["angry", "sad"]) == rg.FOLLOW_UP_CHECK_IN
    assert follow("sad", recent=["happy", "sad", "sad"]) == rg.FOLLOW_UP_CHECK_IN


def test_no_streak_asks_a_question_for_the_emotion():
    assert follow("sad", recent=["sad", "happy"]) in rg.FOLLOW_UPS["sad"]
    assert follow("sad", recent=["happy", "happy", "sad"]) in rg.FOLLOW_UPS["sad"]
    assert follow("sad", recent=[]) in rg.FOLLOW_UPS["sad"]


def test_falling_trend_asks_what_helped():
    assert follow("happy", level="low", trend="falling") == rg.FOLLOW_UP_FALLING


def test_calm_moments_stay_quiet_every_third_check_in():
    quiet = [follow("neutral", level="low", turn=t) for t in range(6)]
    assert quiet == [q for q in quiet[:2]] + [""] + quiet[3:5] + [""]
    assert quiet[2] == quiet[5] == ""
    assert all(q in rg.FOLLOW_UPS["neutral"] for q in (quiet[0], quiet[1], quiet[3], quiet[4]))
    assert follow("happy", level="low", turn=2) == ""
    assert follow("sad", level="low", turn=2) != ""  # heavy feelings are never ignored


def test_get_reply_uses_the_history_for_the_follow_up(monkeypatch):
    # get_reply reads the real clock, so the records must be recent for the real "now"
    # (a fixed date would stop working once it is more than HISTORY_DAYS days old).
    monkeypatch.setitem(globals(), "NOW", datetime.now())
    for _ in range(2):
        add("test-user", "sad", hours_ago=0.2)
    assert rg.get_reply("test-user", emo("sad"), risk()).follow_up == rg.FOLLOW_UP_CHECK_IN
    add("fresh-user", "happy", hours_ago=0.2)
    assert rg.get_reply("fresh-user", emo("sad"), risk()).follow_up in rg.FOLLOW_UPS["sad"]


def test_old_history_does_not_count_for_the_streak():
    for _ in range(3):
        add("test-user", "sad", hours_ago=24 * 5)
    assert rg.get_reply("test-user", emo("sad"), risk()).follow_up in rg.FOLLOW_UPS["sad"]


# --- crisis reply ---------------------------------------------------------------------------------
def test_crisis_reply_is_calm_safe_and_has_no_numbers():
    reply = rg.get_crisis_reply()
    assert reply.message and reply.follow_up == rg.FOLLOW_UP_CRISIS
    assert list(reply.suggestions) == list(sg.CRISIS_TIPS)
    assert not DENY_RE.search(full_text(reply))
    assert not re.search(r"\d{3,}", full_text(reply))
    assert any("emergency" in tip for tip in reply.suggestions)


# --- wiring in services.py ------------------------------------------------------------------------
@pytest.fixture
def real_chatbot(monkeypatch):
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_RISK", "MOCK_DB"):
        monkeypatch.setattr(settings, name, True)
    monkeypatch.setattr(settings, "MOCK_CHATBOT", False)


def test_services_uses_the_real_generator_when_mock_chatbot_is_off(real_chatbot):
    reply = services.get_reply("test-user", emo("sad"), risk())
    assert reply.message in rg.MESSAGES["sad"]["moderate"]
    assert 3 <= len(reply.suggestions) <= 4


@pytest.mark.parametrize("label", EMOTION_LABELS)
def test_process_message_returns_a_reply_with_tips_for_every_emotion(real_chatbot, label):
    from src import mock_data

    text = mock_data.DEMO_MESSAGES.get(label) or mock_data.DEMO_MESSAGES["neutral"]
    turn = services.process_message("test-user", text=text)
    assert turn.reply.message and len(turn.reply.suggestions) >= 3
    assert not DENY_RE.search(full_text(turn.reply))


def test_process_message_gives_the_calm_crisis_reply_when_a_crisis_is_flagged(real_chatbot, monkeypatch):
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    turn = services.process_message("test-user", text="I had a great day but I want to die")
    assert turn.crisis.is_crisis and turn.risk.level == "high"
    assert turn.reply == rg.get_crisis_reply()


def test_process_message_with_audio_only_has_a_reply_and_no_crisis_scan(real_chatbot, tmp_path, monkeypatch):
    import wave

    monkeypatch.setattr(settings, "USER_AUDIO_DIR", tmp_path)
    path = tmp_path / "clip.wav"
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(b"\x01\x00" * 16000)
    turn = services.process_message("test-user", audio_path=str(path))
    assert turn.emotion.source == "speech" and not turn.crisis.is_crisis
    assert turn.reply.message.startswith(rg.HEDGE_SPEECH)
    assert not path.exists()


def test_process_message_with_text_and_audio_uses_the_text(real_chatbot, tmp_path, monkeypatch):
    import wave

    monkeypatch.setattr(settings, "USER_AUDIO_DIR", tmp_path)
    path = tmp_path / "clip2.wav"
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(b"\x01\x00" * 16000)
    turn = services.process_message("test-user", text="I feel sad and lonely tonight.", audio_path=str(path))
    assert turn.emotion.source == "text"


def test_process_message_without_input_raises_a_service_error(real_chatbot):
    from src.schemas import ServiceError

    for kwargs in ({}, {"text": "   "}, {"text": None, "audio_path": ""}):
        with pytest.raises(ServiceError):
            services.process_message("test-user", **kwargs)


def test_crisis_reply_is_not_used_in_mock_chatbot_mode(monkeypatch):
    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_DB", "MOCK_CHATBOT"):
        monkeypatch.setattr(settings, name, True)
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    turn = services.process_message("test-user", text="I want to die")
    assert turn.crisis.is_crisis and turn.reply != rg.get_crisis_reply()


# --- architecture ---------------------------------------------------------------------------------
def test_chatbot_package_has_no_streamlit_or_heavy_imports():
    code = (
        "import sys; import src.chatbot.response_generator, src.chatbot.suggestions; "
        "bad = [m for m in ('streamlit', 'tensorflow', 'torch', 'transformers', 'librosa', 'openai', 'anthropic') "
        "if m in sys.modules]; print(','.join(bad))"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""
