"""Chart drawing helpers. Sprint 2 adds the waveform; Sprint 5 adds the mood charts."""
from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from ui.cards import DEFAULT_EMOJI, EMOTION_VIEW
from ui.components import EMOTION_STYLE, RISK_STYLE


def waveform_chart(frame) -> None:
    """Draw the audio waveform. Does nothing if there is no preview data."""
    if frame is None or getattr(frame, "empty", True):
        return
    st.caption("Waveform of your recording")
    st.line_chart(frame, height=140)


# --- Mood trend (FE-021) ---------------------------------------------------------------
# The backend sends one average risk score (0-1) per day. We only DRAW it; the averages are never
# recomputed here. To write the level next to a score we need the band edges: these mirror the
# default RISK_MODERATE_THRESHOLD / RISK_HIGH_THRESHOLD in config/settings.py (keep in step, like
# the audio limits in ui/audio_input.py). They are labels for the picture only.
RISK_BANDS = (("low", 0.0), ("moderate", 0.40), ("high", 0.70))
# Level colors are never the only signal: every point also has its own shape and the level word.
_LEVEL_COLOR = {"Low": "#2F7D4F", "Moderate": "#B7791F", "High": "#C0392B"}
_LEVEL_SHAPE = {"Low": "circle", "Moderate": "diamond", "High": "square"}
_FRAME_COLUMNS = ["date", "score", "level"]
_GUIDE_GREY = "#8A94A6"  # the line and the dashed band edges: visible on a light and on a dark background


def risk_level_for(score: float) -> str:
    """The level word (Low / Moderate / High) for a 0-1 score, using RISK_BANDS."""
    level = RISK_BANDS[0][0]
    for name, start in RISK_BANDS:
        if score >= start:
            level = name
    return RISK_STYLE[level]["label"]


def summary_frame(summary) -> pd.DataFrame:
    """MoodSummary -> DataFrame(date, score, level), oldest first. Bad rows are skipped, never raised."""
    dates = list(getattr(summary, "dates", None) or [])
    risks = list(getattr(summary, "avg_risk", None) or [])
    rows = []
    for raw_date, raw_score in zip(dates, risks):  # zip: a length mismatch just drops the extras
        day = pd.to_datetime(raw_date, format="%Y-%m-%d", errors="coerce")
        score = pd.to_numeric(raw_score, errors="coerce")
        if pd.isna(day) or pd.isna(score):
            continue
        score = min(1.0, max(0.0, float(score)))
        rows.append({"date": day, "score": score, "level": risk_level_for(score)})
    frame = pd.DataFrame(rows, columns=_FRAME_COLUMNS)
    return frame.sort_values("date").reset_index(drop=True)


def latest_level_text(summary):
    """One plain sentence about the newest day (level word plus score), or None without data."""
    frame = summary_frame(summary)
    if frame.empty:
        return None
    last = frame.iloc[-1]
    return f"Latest day ({last['date']:%d %b %Y}): {last['level']} (average score {last['score']:.2f})."


def mood_trend_chart(summary) -> bool:
    """Draw the daily average risk as a line with one marker per day. Returns False if nothing to draw."""
    frame = summary_frame(summary)
    if frame.empty:
        return False
    levels = list(_LEVEL_COLOR)
    y = alt.Y("score:Q", title="Average risk (0 to 1)", scale=alt.Scale(domain=[0, 1]))
    x = alt.X("date:T", title="Date", axis=alt.Axis(format="%d %b", labelOverlap=True, tickCount=min(len(frame), 8)))

    line = alt.Chart(frame).mark_line(color=_GUIDE_GREY, strokeWidth=2).encode(x=x, y=y)
    points = alt.Chart(frame).mark_point(filled=True, size=90, opacity=1).encode(
        x=x,
        y=y,
        color=alt.Color(
            "level:N", title="Risk level",
            scale=alt.Scale(domain=levels, range=[_LEVEL_COLOR[n] for n in levels]),
        ),
        shape=alt.Shape("level:N", title="Risk level", scale=alt.Scale(domain=levels, range=[_LEVEL_SHAPE[n] for n in levels])),
        tooltip=[
            alt.Tooltip("date:T", title="Date", format="%d %b %Y"),
            alt.Tooltip("level:N", title="Risk level"),
            alt.Tooltip("score:Q", title="Average score", format=".2f"),
        ],
    )
    edges = pd.DataFrame({"value": [start for _, start in RISK_BANDS[1:]]})
    rules = alt.Chart(edges).mark_rule(color=_GUIDE_GREY, strokeDash=[5, 4], strokeWidth=1.5).encode(
        y=alt.Y("value:Q", scale=alt.Scale(domain=[0, 1]))
    )
    chart = alt.layer(rules, line, points).properties(height=260).configure_legend(orient="bottom")
    description = (
        f"Line chart of the average risk per day from {frame['date'].iloc[0]:%d %b %Y} "
        f"to {frame['date'].iloc[-1]:%d %b %Y}. " + (latest_level_text(summary) or "")
    )
    st.altair_chart(chart, width="stretch", alt=description)
    edge_words = " and ".join(f"{RISK_STYLE[name]['label']} ({start:.2f})" for name, start in RISK_BANDS[1:])
    st.caption(f"Dashed lines show where {edge_words} start.")
    return True


# --- Emotion distribution (FE-022) -----------------------------------------------------
_FALLBACK_EMOTION_COLOR = "#55636B"
_EMOTION_COLUMNS = ["emotion", "label", "count", "share", "color"]


def emotion_frame(summary) -> pd.DataFrame:
    """MoodSummary.emotion_counts -> DataFrame(emotion, label, count, share, color), most common first.

    Counts that are not whole numbers above zero are skipped. Unknown emotion names still get a
    bar (grey, generic icon) so a new backend label never breaks the page.
    """
    counts = getattr(summary, "emotion_counts", None)
    if not isinstance(counts, dict):
        return pd.DataFrame(columns=_EMOTION_COLUMNS)
    rows = []
    for raw_name, raw_count in counts.items():
        number = pd.to_numeric(raw_count, errors="coerce") if not isinstance(raw_count, bool) else float("nan")
        name = str(raw_name).strip().lower()
        if not name or pd.isna(number) or number < 1:
            continue
        count = int(number)
        rows.append(
            {
                "emotion": name,
                "label": f"{EMOTION_VIEW.get(name, DEFAULT_EMOJI)} {name.capitalize()} ({count})",
                "count": count,
                "color": EMOTION_STYLE.get(name, {}).get("color", _FALLBACK_EMOTION_COLOR),
            }
        )
    frame = pd.DataFrame(rows, columns=[c for c in _EMOTION_COLUMNS if c != "share"])
    if frame.empty:
        return pd.DataFrame(columns=_EMOTION_COLUMNS)
    frame["share"] = frame["count"] / frame["count"].sum()
    frame = frame.sort_values(["count", "emotion"], ascending=[False, True]).reset_index(drop=True)
    return frame[_EMOTION_COLUMNS]


def distribution_text(summary):
    """One plain sentence under the chart (total and most common emotion), or None without data."""
    frame = emotion_frame(summary)
    if frame.empty:
        return None
    top = frame.iloc[0]
    total = int(frame["count"].sum())
    noun = "check-in" if total == 1 else "check-ins"
    return f"{total} {noun} in this period. Most common: {top['emotion'].capitalize()} ({int(top['count'])})."


def emotion_distribution_chart(summary) -> bool:
    """Draw how often each emotion was recorded as horizontal bars. Returns False if nothing to draw.

    Every bar is labelled with its icon, emotion name and number, so color is never the only signal.
    """
    frame = emotion_frame(summary)
    if frame.empty:
        return False
    order = list(frame["label"])
    top = int(frame["count"].max())
    base = alt.Chart(frame).encode(
        y=alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=180)),
        x=alt.X("count:Q", title="Check-ins", scale=alt.Scale(domain=[0, top]), axis=alt.Axis(tickMinStep=1, format="d")),
    )
    # A light outline keeps dark bars (Sad, Angry) visible on a dark page; the labels still carry the meaning.
    bars = base.mark_bar(stroke=_GUIDE_GREY, strokeWidth=1).encode(
        color=alt.Color("color:N", scale=None, legend=None),
        tooltip=[
            alt.Tooltip("label:N", title="Emotion"),
            alt.Tooltip("count:Q", title="Check-ins"),
            alt.Tooltip("share:Q", title="Share", format=".0%"),
        ],
    )
    chart = bars.properties(height=max(120, 44 * len(frame)))
    description = "Bar chart of how often each emotion was recorded. " + (distribution_text(summary) or "")
    st.altair_chart(chart, width="stretch", alt=description)
    return True


# --- Confusion matrix (Model Results page) ----------------------------------------------
def confusion_frame(cm) -> pd.DataFrame:
    """Confusion matrix (rows = true emotion, columns = predicted) -> DataFrame(true, predicted, count).

    Cells that are not numbers are skipped. Returns an empty frame for anything unusable.
    """
    columns = ["true", "predicted", "count"]
    try:
        long = cm.reset_index().rename(columns={cm.index.name or "index": "true"}).melt(
            id_vars="true", var_name="predicted", value_name="count"
        )
    except (AttributeError, KeyError, ValueError, TypeError):
        return pd.DataFrame(columns=columns)
    long["count"] = pd.to_numeric(long["count"], errors="coerce")
    return long.dropna(subset=["count"]).reset_index(drop=True)[columns]


def confusion_chart(cm):
    """A heat map with the number printed in every cell, or None when there is nothing to draw.

    The number is white on dark cells and black on light ones, so it is readable everywhere
    (the plain default printed black numbers on the darkest blue cells).
    """
    frame = confusion_frame(cm)
    if frame.empty:
        return None
    middle = float(frame["count"].max()) / 2
    base = alt.Chart(frame).encode(
        x=alt.X("predicted:N", title="Predicted"),
        y=alt.Y("true:N", title="True"),
    )
    heat = base.mark_rect().encode(
        color=alt.Color("count:Q", scale=alt.Scale(scheme="blues"), legend=None),
        tooltip=[
            alt.Tooltip("true:N", title="True"),
            alt.Tooltip("predicted:N", title="Predicted"),
            alt.Tooltip("count:Q", title="Count"),
        ],
    )
    numbers = base.mark_text().encode(
        text="count:Q",
        color=alt.condition(alt.datum.count > middle, alt.value("white"), alt.value("black")),
    )
    return heat + numbers
