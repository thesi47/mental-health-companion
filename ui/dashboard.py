"""Helpers for the Mood Dashboard page (Sprint 5). Frontend only: calls come in from the page."""
import logging

import pandas as pd
import streamlit as st

from src.schemas import ServiceError
from ui.cards import DEFAULT_EMOJI, EMOTION_VIEW, error_box
from ui.components import RISK_STYLE, RISK_UNKNOWN
from ui.session import forget_identity

log = logging.getLogger(__name__)

DAY_CHOICES = (7, 30, 90)  # the date filter (FE-023); both backend calls get the same number
DEFAULT_DAYS = 30
MAX_TABLE_ROWS = 500  # newest rows only, so a long history never makes the page heavy
NO_DATA_TEXT = "No data yet. Send a few messages in the Chat page and your mood will appear here."
ERR_UNEXPECTED = "Something unexpected went wrong. Please try again in a moment."


def call_service(func, *args):
    """Run one backend call. Returns (result, None) or (None, friendly error text). Never raises."""
    try:
        return func(*args), None
    except ServiceError as exc:
        return None, str(exc) or ERR_UNEXPECTED
    except Exception:  # the app must never crash
        log.exception("Unexpected error on the dashboard")
        return None, ERR_UNEXPECTED


# --- History table (FE-023) ------------------------------------------------------------
_SOURCE_WORD = {"text": "Text", "speech": "Voice"}
HISTORY_COLUMNS = ["When", "Emotion", "Risk level", "Confidence", "Risk score", "Input"]
PRIVACY_NOTE = (
    "Only the emotion, confidence, risk and kind of input of each message are saved. "
    "Your messages and voice recordings are not stored."
)


def _number_or_none(value):
    number = pd.to_numeric(value, errors="coerce")
    return None if pd.isna(number) else min(1.0, max(0.0, float(number)))


def history_frame(records) -> pd.DataFrame:
    """HistoryRecords -> DataFrame for the table, newest first. Unusable records are skipped."""
    rows = []
    for record in records or []:
        when = pd.to_datetime(getattr(record, "timestamp", None), errors="coerce")
        if pd.isna(when):
            continue
        emotion = str(getattr(record, "emotion", "") or "").strip().lower()
        level = str(getattr(record, "risk_level", "") or "").strip().lower()
        style = RISK_STYLE.get(level, RISK_UNKNOWN)
        source = str(getattr(record, "source", "") or "").strip().lower()
        rows.append(
            {
                "When": when,
                "Emotion": f"{EMOTION_VIEW.get(emotion, DEFAULT_EMOJI)} {emotion.capitalize() or 'Unknown'}",
                "Confidence": _number_or_none(getattr(record, "confidence", None)),
                "Risk level": f"{style['icon']} {style['label']}",
                "Risk score": _number_or_none(getattr(record, "risk_score", None)),
                "Input": _SOURCE_WORD.get(source, source.capitalize() or "Unknown"),
            }
        )
    frame = pd.DataFrame(rows, columns=HISTORY_COLUMNS)
    return frame.sort_values("When", ascending=False, kind="stable").reset_index(drop=True)


def history_table(records, days: int) -> None:
    """Draw the history table for the last `days` days (the backend already filtered by date)."""
    frame = history_frame(records)
    if frame.empty:
        st.info(f"No messages in the last {days} days. Try a longer period, or send a message in the Chat page.")
        return
    total = len(frame)
    shown = frame.head(MAX_TABLE_ROWS)
    st.dataframe(
        shown,
        hide_index=True,
        width="stretch",
        height=min(360, 36 * (len(shown) + 1) + 3),
        column_config={
            "When": st.column_config.DatetimeColumn("When", format="DD MMM, HH:mm"),
            "Confidence": st.column_config.NumberColumn("Confidence", format="percent"),
            "Risk score": st.column_config.NumberColumn("Risk score", format="%.2f", help="0 = lower, 1 = higher"),
        },
        alt=f"Table of {len(shown)} past messages with emotion, confidence and risk level, newest first.",
    )
    if total > len(shown):
        st.caption(f"Showing the newest {len(shown)} of {total} messages.")
    else:
        st.caption(f"{total} message{'s' if total != 1 else ''} in the last {days} days, newest first.")
    st.caption(PRIVACY_NOTE)


# --- Delete my data (FE-024) -----------------------------------------------------------
DELETE_FAILED_TEXT = "Your data could not be deleted right now. Please try again in a moment."
DELETE_DONE_TEXT = "Your saved data was deleted and the chat on this screen was cleared. Choose a nickname to start fresh."
_DELETE_KEYS = ("confirm_delete", "delete_confirm_check")


def _close_confirmation() -> None:
    for key in _DELETE_KEYS:
        st.session_state.pop(key, None)


def _ask_to_delete() -> None:
    st.session_state["confirm_delete"] = True


def _delete_now() -> None:
    """Callback of "Delete everything". Runs only after the box was ticked; says "deleted" only on True."""
    from src.services import delete_user_data  # looked up at call time

    if not st.session_state.get("delete_confirm_check"):
        return  # never delete without the confirmation
    user_id = st.session_state.get("user_id")
    result, error = call_service(delete_user_data, user_id) if user_id else (None, DELETE_FAILED_TEXT)
    _close_confirmation()
    if error:
        st.session_state["delete_result"] = {"status": "error", "message": error}
    elif result is True:
        forget_identity()  # nickname, chat history, crisis banner: nothing local is kept
        st.session_state["nickname_input"] = ""
        st.session_state["delete_result"] = {"status": "deleted"}
    else:
        st.session_state["delete_result"] = {"status": "error", "message": DELETE_FAILED_TEXT}


def delete_notice() -> None:
    """Show the outcome of the last delete once: a success line only when the backend said True."""
    result = st.session_state.pop("delete_result", None)
    if not result:
        return
    if result.get("status") == "deleted":
        st.success(DELETE_DONE_TEXT)
    else:
        error_box(result.get("message") or DELETE_FAILED_TEXT)


def delete_panel() -> None:
    """"Delete my data" with a two-step confirmation (button, then a ticked box and a second button)."""
    st.subheader("Delete my data")
    st.caption("Removes everything saved for you (history and mood summary) and clears the chat on this screen.")
    if not st.session_state.get("confirm_delete"):
        st.button("Delete my data", key="delete_start", on_click=_ask_to_delete)
        return
    with st.container(border=True):
        st.markdown("**This cannot be undone.**")
        confirmed = st.checkbox("Yes, I want to delete all my saved data.", key="delete_confirm_check")
        st.button("Delete everything", key="delete_confirm", type="primary", disabled=not confirmed, on_click=_delete_now)
        st.button("Cancel", key="delete_cancel", on_click=_close_confirmation)
