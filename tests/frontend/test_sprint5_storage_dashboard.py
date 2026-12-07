"""Sprint 5 frontend tests, plus the Sprint 4 catch-up (FE-018 tip cards, FE-019 quick replies).

Runs the real pages with Streamlit's AppTest. The backend is the mock layer (MOCK_* = true) or a
patched function with dummy data only. No real user data, ever.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

import src.services as services  # noqa: E402
from src.schemas import (  # noqa: E402
    BotReply,
    ChatTurn,
    CrisisResult,
    EmotionResult,
    RiskResult,
    ServiceError,
)

CHAT = str(ROOT / "pages" / "1_Chat.py")


# ----------------------------------------------------------------------------- helpers
def chat_page() -> AppTest:
    return AppTest.from_file(CHAT, default_timeout=30).run()


def send(at: AppTest, text: str) -> AppTest:
    at.chat_input[0].set_value(text).run()
    return at


def messages(at: AppTest) -> list:
    return at.session_state["messages"]


def md(at: AppTest) -> str:
    return "\n".join(str(m.value) for m in at.markdown)


def fake_turn(message="Dummy reply.", suggestions=None, follow_up="", crisis=False) -> ChatTurn:
    return ChatTurn(
        emotion=EmotionResult("sad", 0.8, {"sad": 0.8, "neutral": 0.2}, "text"),
        risk=RiskResult(0.5, "moderate", "steady", ["Dummy reason."]),
        crisis=CrisisResult(crisis, ["dummy"] if crisis else [], "Dummy crisis text." if crisis else ""),
        reply=BotReply(message, [] if suggestions is None else suggestions, follow_up),
        timestamp=datetime(2026, 1, 1, 12, 0, 0),
    )


@pytest.fixture
def patch_backend(monkeypatch):
    """Make process_message return a chosen ChatTurn (or raise a chosen error)."""

    def install(result):
        def fake(user_id, text=None, audio_path=None):
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr(services, "process_message", fake)

    return install


# ------------------------------------------------------------------ FE-018 tip cards
def test_tips_of_the_latest_reply_are_shown_as_cards(patch_backend):
    patch_backend(fake_turn(suggestions=["Take a short walk.", "Drink some water."]))
    at = send(chat_page(), "hello")
    assert not at.exception
    text = md(at)
    assert "💡 Take a short walk." in text and "💡 Drink some water." in text
    assert any("Small things you could try" in c.value for c in at.caption)


def test_reply_without_tips_shows_no_tip_area(patch_backend):
    patch_backend(fake_turn(suggestions=[]))
    at = send(chat_page(), "hello")
    assert not at.exception
    assert "💡" not in md(at)
    assert not any("Small things you could try" in c.value for c in at.caption)


def test_older_replies_keep_their_tips_in_an_expander(patch_backend):
    patch_backend(fake_turn(suggestions=["Tip one."]))
    at = send(chat_page(), "first")
    send(at, "second")
    assert not at.exception
    assert [e.label for e in at.expander].count("Tips from this reply") == 1
    assert sum("Small things you could try" in c.value for c in at.caption) == 1


def test_unusable_tips_are_skipped_and_the_list_is_capped(patch_backend):
    many = ["", "   ", None, "Tip A", "Tip B", "Tip C", "Tip D", "Tip E", "Tip F"]
    patch_backend(fake_turn(suggestions=many))
    at = send(chat_page(), "hello")
    assert not at.exception
    text = md(at)
    assert "💡 Tip A" in text and "💡 Tip E" in text and "Tip F" not in text


def test_dollar_signs_in_tips_are_not_read_as_formulas(patch_backend):
    patch_backend(fake_turn(suggestions=["Save $5 and $10 for something kind."]))
    at = send(chat_page(), "hello")
    assert not at.exception
    assert "\\$5" in md(at)


def test_tips_work_with_the_mock_backend():
    at = send(chat_page(), "I'm so stressed about my exam deadline.")
    assert not at.exception
    assert "💡" in md(at)  # the mock reply always carries tips


# ------------------------------------------------------------ FE-019 follow-up and quick replies
from ui.components import QUICK_REPLIES  # noqa: E402


def quick_buttons(at: AppTest) -> list:
    return [b for b in at.button if str(b.key).startswith("quick_reply_")]


def test_follow_up_question_is_shown_under_the_newest_reply(patch_backend):
    patch_backend(fake_turn(follow_up="What feels most urgent right now?"))
    at = send(chat_page(), "hello")
    assert not at.exception
    assert "**What feels most urgent right now?**" in md(at)


def test_only_the_newest_follow_up_is_shown(patch_backend):
    patch_backend(fake_turn(follow_up="Question for every turn?"))
    at = send(chat_page(), "first")
    send(at, "second")
    assert md(at).count("Question for every turn?") == 1


def test_quick_replies_appear_with_a_follow_up(patch_backend):
    patch_backend(fake_turn(follow_up="How has your day been?"))
    at = send(chat_page(), "hello")
    assert [b.label for b in quick_buttons(at)] == list(QUICK_REPLIES)


def test_no_quick_replies_without_a_follow_up_or_without_messages(patch_backend):
    assert quick_buttons(chat_page()) == []
    patch_backend(fake_turn(follow_up=""))
    at = send(chat_page(), "hello")
    assert quick_buttons(at) == []


def test_no_quick_replies_after_a_crisis_flag(patch_backend):
    patch_backend(fake_turn(follow_up="Are you safe right now?", crisis=True))
    at = send(chat_page(), "a dummy crisis phrase")
    assert not at.exception
    assert quick_buttons(at) == []
    assert "**Are you safe right now?**" in md(at)  # the question itself still shows


def test_tapping_a_quick_reply_sends_it_once_and_gets_an_answer():
    at = send(chat_page(), "I feel sad and lonely tonight.")
    before = len(messages(at))
    quick_buttons(at)[0].click().run()
    assert not at.exception
    after = messages(at)
    assert len(after) == before + 2
    assert after[-2]["role"] == "user" and after[-2]["text"] == QUICK_REPLIES[0]
    assert after[-1]["role"] == "bot"
    at.run()  # an ordinary rerun must not send it again
    assert len(messages(at)) == before + 2


def test_a_failing_quick_reply_shows_a_friendly_message(monkeypatch):
    calls = {"n": 0}

    def flaky(user_id, text=None, audio_path=None):
        calls["n"] += 1
        if calls["n"] == 1:
            return fake_turn(follow_up="Tell me more?")
        raise ServiceError("Please try again in a moment.")

    monkeypatch.setattr(services, "process_message", flaky)
    at = send(chat_page(), "hello")
    quick_buttons(at)[1].click().run()
    assert not at.exception
    assert any("Please try again in a moment." in e.value for e in at.error)
    assert quick_buttons(at) == []  # the newest message is now the user's, so no quick replies


def test_an_unknown_parked_reply_is_ignored(patch_backend):
    patch_backend(RuntimeError("must not be called"))
    at = chat_page()
    at.session_state["pending_quick"] = "something that is not a quick reply"
    at.run()
    assert not at.exception
    assert not at.error
    assert "pending_quick" not in at.session_state


# ------------------------------------------------------------------ FE-020 user identity
import ui.session as session_module  # noqa: E402
from ui.session import MAX_NICKNAME_LENGTH, clean_nickname  # noqa: E402

DASHBOARD = str(ROOT / "pages" / "2_Mood_Dashboard.py")


def dashboard_page() -> AppTest:
    return AppTest.from_file(DASHBOARD, default_timeout=30).run()


def pick_nickname(at: AppTest, name: str) -> AppTest:
    at.text_input(key="nickname_input").set_value(name).run()
    return at


def nick_error(at: AppTest) -> str:
    return " ".join(e.value for e in at.error)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Sam", "Sam"),
        ("  Blue   Fox  ", "Blue Fox"),
        ("fox_2.0-x", "fox_2.0-x"),
        ("A" * MAX_NICKNAME_LENGTH, "A" * MAX_NICKNAME_LENGTH),
    ],
)
def test_clean_nickname_accepts_good_names(raw, expected):
    assert clean_nickname(raw) == (expected, None)


@pytest.mark.parametrize(
    "raw",
    [None, "", "   ", "A" * (MAX_NICKNAME_LENGTH + 1), "x" * 10_000, "me@example.com", "<b>hi</b>", "a/b", "name; drop", "01234567", "call 0123 4567"],
)
def test_clean_nickname_rejects_bad_names_with_a_message(raw):
    nickname, error = clean_nickname(raw)
    assert nickname == "" and error


def test_chat_page_shows_the_nickname_box_and_still_lets_you_chat():
    at = chat_page()
    assert not at.exception
    assert at.text_input(key="nickname_input") is not None
    assert {b.key for b in at.button} >= {"nickname_save", "use_anonymous"}
    assert len(at.chat_input) == 1
    assert not at.error


def test_a_nickname_becomes_the_user_id_in_lower_case(monkeypatch):
    seen = []

    def spy(user_id, text=None, audio_path=None):
        seen.append(user_id)
        return fake_turn()

    monkeypatch.setattr(services, "process_message", spy)
    at = pick_nickname(chat_page(), "Blue Fox")
    assert not at.exception
    assert at.session_state["nickname"] == "Blue Fox" and at.session_state["user_id"] == "blue fox"
    assert any("Blue Fox" in c.value for c in at.caption)
    send(at, "hello")
    assert seen == ["blue fox"]


def test_same_nickname_in_another_case_is_the_same_person():
    first = pick_nickname(chat_page(), "Sam")
    second = pick_nickname(chat_page(), "SAM")
    assert first.session_state["user_id"] == second.session_state["user_id"]


@pytest.mark.parametrize("bad", ["   ", "x" * 5000, "me@example.com", "0123456789"])
def test_bad_nickname_shows_a_friendly_error_and_changes_nothing(bad):
    at = pick_nickname(chat_page(), bad)
    assert not at.exception
    assert nick_error(at)
    assert "user_id" not in at.session_state and "nickname" not in at.session_state
    assert len(at.chat_input) == 1  # the chat still works


def test_very_long_nickname_error_names_the_limit():
    at = pick_nickname(chat_page(), "y" * 400)
    assert str(MAX_NICKNAME_LENGTH) in nick_error(at)


def test_continue_anonymously_makes_an_anon_id():
    at = chat_page()
    at.button(key="use_anonymous").click().run()
    assert not at.exception
    assert at.session_state["user_id"].startswith("anon-") and "nickname" not in at.session_state
    assert any("anonymous" in i.value.lower() for i in at.info)


def test_a_message_without_a_choice_gets_an_anonymous_id_and_the_box_updates():
    at = send(chat_page(), "hello")
    assert at.session_state["user_id"].startswith("anon-")
    assert any("temporary anonymous ID" in i.value for i in at.info)  # shown in the same run


def test_switching_nickname_clears_the_chat_but_the_same_one_keeps_it():
    at = pick_nickname(chat_page(), "Sam")
    send(at, "I feel sad and lonely tonight.")
    assert len(messages(at)) == 2
    pick_nickname(at, "sam")  # same person, other spelling of case
    assert len(messages(at)) == 2
    pick_nickname(at, "Alex")
    assert "messages" not in at.session_state or messages(at) == []


def test_switching_nickname_removes_the_crisis_banner():
    at = pick_nickname(chat_page(), "Sam")
    send(at, "I feel hopeless and I want to end it all.")
    assert 'class="crisis-banner"' in md(at)
    pick_nickname(at, "Alex")
    assert 'class="crisis-banner"' not in md(at)


def test_start_over_keeps_the_nickname_and_clears_the_chat():
    at = pick_nickname(chat_page(), "Sam")
    send(at, "I feel sad and lonely tonight.")
    next(b for b in at.button if b.key == "demo_reset").click().run()
    assert not at.exception
    assert at.session_state["nickname"] == "Sam" and at.session_state["user_id"] == "sam"
    assert "messages" not in at.session_state or messages(at) == []


def test_start_over_without_a_nickname_still_gives_a_new_anonymous_id():
    at = send(chat_page(), "hello")
    old = at.session_state["user_id"]
    next(b for b in at.button if b.key == "demo_reset").click().run()
    assert "user_id" not in at.session_state or at.session_state["user_id"] != old


def test_required_identity_hides_the_chat_until_one_is_chosen(monkeypatch):
    monkeypatch.setattr(session_module, "IDENTITY_REQUIRED", True)
    at = chat_page()
    assert not at.exception
    assert len(at.chat_input) == 0 and at.text_input(key="nickname_input") is not None
    pick_nickname(at, "Sam")
    assert len(at.chat_input) == 1


def test_dashboard_asks_for_an_identity_first():
    at = dashboard_page()
    assert not at.exception
    assert any("Support tool, not a diagnosis" in str(m.value) for m in at.markdown)
    assert at.text_input(key="nickname_input") is not None
    assert any("Choose a nickname" in i.value for i in at.info)


def test_dashboard_and_chat_share_the_same_identity():
    at = dashboard_page()
    pick_nickname(at, "Sam")
    assert not at.exception
    assert at.session_state["user_id"] == "sam"
    assert any("Nickname: **Sam**" in c.value for c in at.caption)


def test_typing_then_pressing_the_button_gives_no_error():
    at = pick_nickname(chat_page(), "Sam")  # Enter / leaving the box saves it
    at.button(key="nickname_save").click().run()  # a browser may then also deliver the button press
    assert not at.exception
    assert not at.error
    assert at.session_state["user_id"] == "sam"


# ------------------------------------------------------------------ FE-021 mood trend chart
from datetime import date, timedelta  # noqa: E402

from src.database import interim_history  # noqa: E402
from src.schemas import MoodSummary  # noqa: E402
from ui.charts import latest_level_text, mood_trend_chart, risk_level_for, summary_frame  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_mock_history():
    """The mock history lives in memory for the whole test run; start every test from nothing."""
    interim_history.reset_all()
    yield
    interim_history.reset_all()


def days_back(n: int) -> list:
    today = date.today()
    return [(today - timedelta(days=n - 1 - i)).isoformat() for i in range(n)]


def make_summary(n: int, score: float = 0.5, counts=None) -> MoodSummary:
    return MoodSummary(days_back(n), [score] * n, {"sad": 2, "happy": 1} if counts is None else counts)


def charts(at: AppTest) -> list:
    return at.get("vega_lite_chart")


def trend_charts(at: AppTest) -> list:
    return [c for c in charts(at) if "Average risk" in c.proto.spec]


def patch_summary(monkeypatch, result):
    def fake(user_id, days=30):
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(services, "get_mood_summary", fake)


def patch_history(monkeypatch, result):
    def fake(user_id, days=30):
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(services, "get_history", fake)


def open_dashboard(name: str = "Sam") -> AppTest:
    return pick_nickname(dashboard_page(), name)


@pytest.mark.parametrize("score, word", [(0.0, "Low"), (0.39, "Low"), (0.40, "Moderate"), (0.69, "Moderate"), (0.70, "High"), (1.0, "High")])
def test_risk_level_words_follow_the_bands(score, word):
    assert risk_level_for(score) == word


def test_summary_frame_handles_empty_and_odd_input():
    assert summary_frame(None).empty
    assert summary_frame(MoodSummary([], [], {})).empty
    assert summary_frame(MoodSummary(["not a date", None], ["x", 0.2], {})).empty
    assert list(summary_frame(MoodSummary([], [], {})).columns) == ["date", "score", "level"]


def test_summary_frame_sorts_clamps_and_drops_extras():
    summary = MoodSummary(["2026-01-03", "2026-01-01", "2026-01-02", "2026-01-04"], [1.7, -0.5, 0.45], {})
    frame = summary_frame(summary)  # the 4th date has no score
    assert [d.day for d in frame["date"]] == [1, 2, 3]
    assert list(frame["score"]) == [0.0, 0.45, 1.0]
    assert list(frame["level"]) == ["Low", "Moderate", "High"]


def test_latest_level_text_names_the_level_and_score():
    text = latest_level_text(MoodSummary(["2026-01-01", "2026-01-02"], [0.1, 0.52], {}))
    assert text == "Latest day (02 Jan 2026): Moderate (average score 0.52)."
    assert latest_level_text(MoodSummary([], [], {})) is None


def test_mood_trend_chart_returns_false_without_data():
    assert mood_trend_chart(MoodSummary([], [], {})) is False


def test_dashboard_draws_the_trend_with_the_mock_backend():
    at = open_dashboard()
    assert not at.exception and not at.error
    assert len(trend_charts(at)) == 1
    assert any("Latest day" in c.value for c in at.caption)


def test_dashboard_asks_the_backend_for_this_user_and_30_days(monkeypatch):
    calls = []

    def spy(user_id, days=30):
        calls.append((user_id, days))
        return make_summary(3)

    monkeypatch.setattr(services, "get_mood_summary", spy)
    open_dashboard("Blue Fox")
    assert calls and calls[-1] == ("blue fox", 30)


def test_dashboard_with_one_record_still_draws(monkeypatch):
    patch_summary(monkeypatch, make_summary(1, 0.55))
    at = open_dashboard()
    assert not at.exception and len(trend_charts(at)) == 1
    assert any("Moderate" in c.value for c in at.caption)


def test_dashboard_with_thirty_days_draws(monkeypatch):
    patch_summary(monkeypatch, MoodSummary(days_back(30), [round(i / 30, 3) for i in range(30)], {"sad": 30}))
    at = open_dashboard()
    assert not at.exception and len(trend_charts(at)) == 1


def test_dashboard_empty_history_shows_a_friendly_message_not_a_chart(monkeypatch):
    patch_summary(monkeypatch, MoodSummary([], [], {}))
    patch_history(monkeypatch, [])
    at = open_dashboard()
    assert not at.exception and not at.error
    assert charts(at) == []
    assert any("No data yet" in i.value for i in at.info)


def test_dashboard_service_error_is_a_friendly_message(monkeypatch):
    patch_summary(monkeypatch, ServiceError("Your history is not available right now. Please try again later."))
    at = open_dashboard()
    assert not at.exception
    assert charts(at) == []
    assert any("not available right now" in e.value for e in at.error)


def test_dashboard_unexpected_error_does_not_crash(monkeypatch):
    patch_summary(monkeypatch, RuntimeError("boom"))
    at = open_dashboard()
    assert not at.exception
    assert any("Something unexpected went wrong" in e.value for e in at.error)


def test_dashboard_survives_a_malformed_summary(monkeypatch):
    patch_summary(monkeypatch, MoodSummary(["bad", "2026-01-01"], [None, "nope"], {}))
    patch_history(monkeypatch, [])
    at = open_dashboard()
    assert not at.exception
    assert charts(at) == [] and any("No data yet" in i.value for i in at.info)


def test_trend_markers_use_shape_as_well_as_color(monkeypatch):
    patch_summary(monkeypatch, make_summary(5, 0.8))
    spec = trend_charts(open_dashboard())[0].proto.spec
    assert '"shape"' in spec and '"color"' in spec and "Risk level" in spec


# ------------------------------------------------------------------ FE-022 emotion distribution chart
from ui.charts import distribution_text, emotion_distribution_chart, emotion_frame  # noqa: E402


def emotion_charts(at: AppTest) -> list:
    return [c for c in charts(at) if "Check-ins" in c.proto.spec]


def test_emotion_frame_sorts_by_count_and_labels_each_bar():
    frame = emotion_frame(MoodSummary([], [], {"happy": 2, "sad": 5, "angry": 2}))
    assert list(frame["emotion"]) == ["sad", "angry", "happy"]  # most common first, ties by name
    assert list(frame["count"]) == [5, 2, 2]
    assert frame["share"].sum() == pytest.approx(1.0)
    assert list(frame["label"].str.split(" ", n=1).str[1]) == ["Sad (5)", "Angry (2)", "Happy (2)"]


@pytest.mark.parametrize(
    "counts",
    [None, {}, [], "text", {"sad": 0}, {"sad": -3}, {"sad": "many"}, {"sad": None}, {"sad": True}, {"": 4}],
)
def test_emotion_frame_skips_unusable_counts(counts):
    assert emotion_frame(MoodSummary([], [], counts)).empty


def test_unknown_emotion_still_gets_a_bar():
    frame = emotion_frame(MoodSummary([], [], {"Surprised": 3.0, "sad": "2"}))
    assert set(frame["emotion"]) == {"surprised", "sad"}
    assert frame.set_index("emotion").loc["surprised", "count"] == 3


def test_distribution_text_names_total_and_top_emotion():
    assert distribution_text(MoodSummary([], [], {"sad": 4, "happy": 2})) == "6 check-ins in this period. Most common: Sad (4)."
    assert distribution_text(MoodSummary([], [], {"happy": 1})) == "1 check-in in this period. Most common: Happy (1)."
    assert distribution_text(MoodSummary([], [], {})) is None


def test_emotion_chart_returns_false_without_data():
    assert emotion_distribution_chart(MoodSummary([], [], {})) is False


def test_dashboard_draws_both_charts_with_the_mock_backend():
    at = open_dashboard()
    assert not at.exception and not at.error
    assert len(trend_charts(at)) == 1 and len(emotion_charts(at)) == 1
    assert any("Most common" in c.value for c in at.caption)


def test_dashboard_with_one_emotion_and_one_record(monkeypatch):
    patch_summary(monkeypatch, MoodSummary(days_back(1), [0.2], {"happy": 1}))
    at = open_dashboard()
    assert not at.exception
    assert len(trend_charts(at)) == 1 and len(emotion_charts(at)) == 1


def test_dashboard_with_all_five_emotions_over_30_days(monkeypatch):
    counts = {"happy": 9, "sad": 8, "stressed": 7, "angry": 3, "neutral": 11}
    patch_summary(monkeypatch, MoodSummary(days_back(30), [0.3] * 30, counts))
    at = open_dashboard()
    assert not at.exception and len(emotion_charts(at)) == 1
    assert any("38 check-ins" in c.value for c in at.caption)


def test_dashboard_without_emotion_counts_still_shows_the_trend(monkeypatch):
    patch_summary(monkeypatch, MoodSummary(days_back(3), [0.2, 0.3, 0.4], {}))
    at = open_dashboard()
    assert not at.exception
    assert len(trend_charts(at)) == 1 and emotion_charts(at) == []
    assert any("No emotions recorded" in i.value for i in at.info)


def test_dashboard_without_daily_scores_still_shows_the_emotions(monkeypatch):
    patch_summary(monkeypatch, MoodSummary([], [], {"sad": 2}))
    at = open_dashboard()
    assert not at.exception
    assert trend_charts(at) == [] and len(emotion_charts(at)) == 1
    assert any("No daily scores" in i.value for i in at.info)


def test_emotion_bars_are_labelled_so_color_is_not_the_only_signal(monkeypatch):
    patch_summary(monkeypatch, MoodSummary(days_back(2), [0.2, 0.3], {"sad": 4, "happy": 2}))
    spec = emotion_charts(open_dashboard())[0].proto.spec
    assert "Sad (4)" in spec and "Happy (2)" in spec  # name and number sit on the axis, in any theme


# ------------------------------------------------------------------ FE-023 history table and filter
from src.schemas import HistoryRecord  # noqa: E402
from ui.dashboard import DAY_CHOICES, HISTORY_COLUMNS, MAX_TABLE_ROWS, history_frame  # noqa: E402


def record(day_offset=0, hour=12, emotion="sad", level="moderate", source="text", score=0.5, confidence=0.8):
    when = datetime.combine(date.today() - timedelta(days=day_offset), datetime.min.time()).replace(hour=hour)
    return HistoryRecord(when, emotion, confidence, score, level, source)


def table(at: AppTest):
    return at.dataframe[0].value


def test_history_frame_is_empty_for_nothing_and_for_junk():
    assert history_frame(None).empty and history_frame([]).empty
    assert list(history_frame([]).columns) == HISTORY_COLUMNS
    assert history_frame([HistoryRecord(None, "sad", 0.5, 0.5, "low", "text"), object()]).empty


def test_history_frame_newest_first_with_words_not_only_colors():
    frame = history_frame([record(2, emotion="happy", level="low", source="speech"), record(0, emotion="sad", level="high")])
    assert list(frame["Emotion"]) == ["😢 Sad", "😊 Happy"]
    assert list(frame["Risk level"]) == ["🔴 High", "🟢 Low"]
    assert list(frame["Input"]) == ["Text", "Voice"]


def test_history_frame_uses_safe_fallbacks_for_unknown_values():
    frame = history_frame([record(emotion="Surprised", level="odd", source="fax", confidence="x", score=7)])
    row = frame.iloc[0]
    assert row["Emotion"].endswith("Surprised") and row["Risk level"].endswith("Not available")
    assert row["Input"] == "Fax" and pd_isna(row["Confidence"]) and row["Risk score"] == 1.0


def pd_isna(value) -> bool:
    import pandas as pd

    return bool(pd.isna(value))


def test_dashboard_shows_the_history_table_with_the_mock_backend():
    at = open_dashboard()
    assert not at.exception and not at.error
    frame = table(at)
    assert list(frame.columns) == HISTORY_COLUMNS and len(frame) >= 20
    assert any("newest first" in c.value for c in at.caption)
    assert any("not stored" in c.value for c in at.caption)


def test_date_filter_offers_7_30_and_90_days_and_defaults_to_30():
    at = open_dashboard()
    box = at.selectbox(key="dashboard_days")
    assert list(box.options) == [f"{d} days" for d in DAY_CHOICES]
    assert box.value == 30


@pytest.mark.parametrize("choice", [7, 90])
def test_date_filter_is_passed_to_both_backend_calls(monkeypatch, choice):
    calls = []

    def spy_history(user_id, days=30):
        calls.append(("history", user_id, days))
        return [record(0)]

    def spy_summary(user_id, days=30):
        calls.append(("summary", user_id, days))
        return make_summary(1)

    monkeypatch.setattr(services, "get_history", spy_history)
    monkeypatch.setattr(services, "get_mood_summary", spy_summary)
    at = open_dashboard("Sam")
    calls.clear()
    at.selectbox(key="dashboard_days").select(choice).run()
    assert not at.exception
    assert sorted(calls) == [("history", "sam", choice), ("summary", "sam", choice)]


def test_shorter_filter_shows_fewer_rows_with_the_mock_backend():
    at = open_dashboard()
    long_rows = len(table(at))
    at.selectbox(key="dashboard_days").select(7).run()
    assert 0 < len(table(at)) < long_rows


def test_history_with_one_record(monkeypatch):
    patch_history(monkeypatch, [record(0)])
    at = open_dashboard()
    assert not at.exception and len(table(at)) == 1
    assert any("1 message in the last 30 days" in c.value for c in at.caption)


def test_history_with_thirty_days(monkeypatch):
    patch_history(monkeypatch, [record(i) for i in range(30)])
    at = open_dashboard()
    assert not at.exception and len(table(at)) == 30
    assert table(at)["When"].is_monotonic_decreasing


def test_very_long_history_is_capped(monkeypatch):
    patch_history(monkeypatch, [record(i % 60, hour=i % 24) for i in range(MAX_TABLE_ROWS + 50)])
    at = open_dashboard()
    assert not at.exception and len(table(at)) == MAX_TABLE_ROWS
    assert any(f"newest {MAX_TABLE_ROWS} of {MAX_TABLE_ROWS + 50}" in c.value for c in at.caption)


def test_empty_history_message_keeps_the_filter(monkeypatch):
    patch_history(monkeypatch, [])
    patch_summary(monkeypatch, MoodSummary(days_back(2), [0.2, 0.3], {"sad": 2}))
    at = open_dashboard()
    assert not at.exception and not at.error
    assert any("No messages in the last 30 days" in i.value for i in at.info)
    assert at.selectbox(key="dashboard_days") is not None and len(at.dataframe) == 0


def test_history_error_is_friendly_and_the_charts_still_show(monkeypatch):
    patch_history(monkeypatch, ServiceError("Your history is not available right now. Please try again later."))
    patch_summary(monkeypatch, make_summary(3))
    at = open_dashboard()
    assert not at.exception
    assert any("not available right now" in e.value for e in at.error)
    assert len(trend_charts(at)) == 1 and len(at.dataframe) == 0


def test_the_same_error_from_both_calls_is_shown_once(monkeypatch):
    message = "Your history is not available right now. Please try again later."
    patch_history(monkeypatch, ServiceError(message))
    patch_summary(monkeypatch, ServiceError(message))
    at = open_dashboard()
    assert not at.exception
    assert [e.value for e in at.error] == [message]
    assert charts(at) == [] and len(at.dataframe) == 0


def test_unexpected_history_error_does_not_crash(monkeypatch):
    patch_history(monkeypatch, RuntimeError("boom"))
    at = open_dashboard()
    assert not at.exception
    assert any("Something unexpected went wrong" in e.value for e in at.error)


# ------------------------------------------------------------------ FE-024 delete my data
from ui.dashboard import DELETE_DONE_TEXT, DELETE_FAILED_TEXT  # noqa: E402


def watch_delete(monkeypatch, result=True):
    """Replace delete_user_data with a spy. `result` may be a value or an exception to raise."""
    calls = []

    def fake(user_id):
        calls.append(user_id)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(services, "delete_user_data", fake)
    return calls


def start_delete(at: AppTest) -> AppTest:
    at.button(key="delete_start").click().run()
    return at


def confirm_delete(at: AppTest) -> AppTest:
    at.checkbox(key="delete_confirm_check").check().run()
    at.button(key="delete_confirm").click().run()
    return at


def test_the_delete_button_is_there_and_nothing_is_deleted_yet(monkeypatch):
    calls = watch_delete(monkeypatch)
    at = open_dashboard()
    assert not at.exception
    assert at.button(key="delete_start") is not None
    assert [b.key for b in at.button if str(b.key).startswith("delete_confirm")] == []
    assert calls == []


def test_the_first_click_only_asks_for_confirmation(monkeypatch):
    calls = watch_delete(monkeypatch)
    at = start_delete(open_dashboard())
    assert not at.exception
    assert at.checkbox(key="delete_confirm_check").value is False
    assert at.button(key="delete_confirm").disabled is True
    assert calls == []
    assert any("cannot be undone" in m.value for m in at.markdown)


def test_cancel_closes_the_confirmation_without_deleting(monkeypatch):
    calls = watch_delete(monkeypatch)
    at = start_delete(open_dashboard())
    at.button(key="delete_cancel").click().run()
    assert not at.exception
    assert [b.key for b in at.button if str(b.key).startswith("delete_confirm")] == []
    assert at.session_state["user_id"] == "sam" and calls == []


def test_ticking_the_box_enables_the_second_button(monkeypatch):
    watch_delete(monkeypatch)
    at = start_delete(open_dashboard())
    at.checkbox(key="delete_confirm_check").check().run()
    assert at.button(key="delete_confirm").disabled is False


def test_confirmed_delete_calls_the_backend_once_and_clears_everything_local(monkeypatch):
    calls = watch_delete(monkeypatch, True)
    at = open_dashboard("Blue Fox")
    at.session_state["messages"] = [{"role": "user", "text": "hi", "emotion": None}]
    at.session_state["crisis_alert"] = CrisisResult(True, [], "Dummy crisis text.")
    confirm_delete(start_delete(at))
    assert not at.exception and not at.error
    assert calls == ["blue fox"]
    for key in ("user_id", "nickname", "messages", "crisis_alert", "confirm_delete", "delete_confirm_check"):
        assert key not in at.session_state
    assert any(DELETE_DONE_TEXT in s.value for s in at.success)
    assert at.text_input(key="nickname_input").value == ""  # asks who you are again
    assert any("Choose a nickname" in i.value for i in at.info)
    at.run()
    assert calls == ["blue fox"] and not at.success  # a plain rerun neither deletes again nor repeats the notice


@pytest.mark.parametrize("result", [False, None, "yes", 1])
def test_anything_but_true_is_never_reported_as_deleted(monkeypatch, result):
    calls = watch_delete(monkeypatch, result)
    at = open_dashboard()
    at.session_state["messages"] = [{"role": "user", "text": "hi", "emotion": None}]
    confirm_delete(start_delete(at))
    assert not at.exception and calls == ["sam"]
    assert not at.success
    assert any(DELETE_FAILED_TEXT in e.value for e in at.error)
    assert "deleted" not in " ".join(e.value for e in at.error).replace("could not be deleted", "")
    assert at.session_state["user_id"] == "sam" and len(at.session_state["messages"]) == 1  # nothing was cleared


def test_a_service_error_is_shown_and_nothing_is_cleared(monkeypatch):
    watch_delete(monkeypatch, ServiceError("Your history is not available right now. Please try again later."))
    at = confirm_delete(start_delete(open_dashboard()))
    assert not at.exception and not at.success
    assert any("not available right now" in e.value for e in at.error)
    assert at.session_state["user_id"] == "sam"


def test_an_unexpected_error_does_not_crash_and_clears_nothing(monkeypatch):
    watch_delete(monkeypatch, RuntimeError("boom"))
    at = confirm_delete(start_delete(open_dashboard()))
    assert not at.exception and not at.success
    assert any("Something unexpected went wrong" in e.value for e in at.error)
    assert at.session_state["user_id"] == "sam"


def test_after_a_real_delete_the_same_nickname_starts_empty():
    at = open_dashboard("Sam")
    assert len(table(at)) > 0 and len(emotion_charts(at)) == 1  # the mock gave this nickname demo history
    confirm_delete(start_delete(at))
    assert not at.exception and any(DELETE_DONE_TEXT in s.value for s in at.success)
    pick_nickname(at, "Sam")
    assert not at.exception
    assert any("No data yet" in i.value for i in at.info)
    assert len(at.dataframe) == 0 and charts(at) == []


def test_an_anonymous_user_can_delete_too(monkeypatch):
    calls = watch_delete(monkeypatch, True)
    at = dashboard_page()
    at.button(key="use_anonymous").click().run()
    anon_id = at.session_state["user_id"]
    confirm_delete(start_delete(at))
    assert not at.exception and calls == [anon_id]
    assert "user_id" not in at.session_state


def test_delete_panel_is_there_even_without_data(monkeypatch):
    patch_summary(monkeypatch, MoodSummary([], [], {}))
    patch_history(monkeypatch, [])
    at = open_dashboard()
    assert any("No data yet" in i.value for i in at.info)
    assert at.button(key="delete_start") is not None


def test_delete_panel_is_there_when_loading_fails(monkeypatch):
    patch_summary(monkeypatch, ServiceError("Your history is not available right now. Please try again later."))
    patch_history(monkeypatch, ServiceError("Your history is not available right now. Please try again later."))
    assert open_dashboard().button(key="delete_start") is not None


def test_a_confirm_click_without_the_ticked_box_does_nothing(monkeypatch):
    calls = watch_delete(monkeypatch, True)
    at = start_delete(open_dashboard())
    try:
        at.button(key="delete_confirm").click().run()  # the button is disabled, so a real browser cannot do this
    except Exception:
        pass
    assert calls == [] and at.session_state["user_id"] == "sam"
