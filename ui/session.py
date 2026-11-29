"""Session helpers: anonymous user id and chat history (frontend only)."""
import uuid

import streamlit as st


def get_user_id() -> str:
    """Anonymous random id, created once per browser session (nicknames come in Sprint 5)."""
    if "user_id" not in st.session_state:
        st.session_state["user_id"] = "anon-" + uuid.uuid4().hex[:12]
    return st.session_state["user_id"]


def get_messages() -> list:
    return st.session_state.setdefault("messages", [])


def get_crisis_alert():
    """The latest CrisisResult with is_crisis true in this session, or None."""
    return st.session_state.get("crisis_alert")


def set_crisis_alert(crisis) -> None:
    """Remember a crisis result so the banner stays visible while the chat goes on."""
    st.session_state["crisis_alert"] = crisis


def add_message(role: str, text: str, emotion=None, waveform=None, risk=None) -> None:
    """role is 'user' or 'bot'. emotion is an EmotionResult, risk a RiskResult (bot messages only).

    waveform is an optional DataFrame for a voice message (FE-010).
    """
    message = {"role": role, "text": text, "emotion": emotion}
    if waveform is not None:
        message["waveform"] = waveform
    if risk is not None:
        message["risk"] = risk
    get_messages().append(message)
