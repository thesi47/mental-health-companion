"""Session helpers: anonymous user id and chat history (frontend only)."""
import uuid

import streamlit as st


def get_user_id() -> str:
    """Anonymous random id, created once per browser session (nicknames come in Sprint 5)."""
    if "user_id" not in st.session_state:
        st.session_state["user_id"] = "anon-" + uuid.uuid4().hex[:12]
    return st.session_state["user_id"]


def reset_chat() -> None:
    """Forget this chat and start a fresh anonymous session (used by demo mode).

    A new anonymous id means the backend's risk history starts empty too.
    Sprint 5 note: when nicknames exist, keep the nickname here and only clear the messages.
    """
    for key in ("messages", "user_id", "crisis_alert"):
        st.session_state.pop(key, None)


def get_messages() -> list:
    return st.session_state.setdefault("messages", [])


def get_crisis_alert():
    """The latest CrisisResult with is_crisis true in this session, or None."""
    return st.session_state.get("crisis_alert")


def set_crisis_alert(crisis) -> None:
    """Remember a crisis result so the banner stays visible while the chat goes on."""
    st.session_state["crisis_alert"] = crisis


def add_message(
    role: str,
    text: str,
    emotion=None,
    waveform=None,
    risk=None,
    tips=None,
    follow_up: str = "",
    crisis=None,
    note: str | None = None,
) -> None:
    """role is 'user' or 'bot'. emotion is an EmotionResult, risk a RiskResult (bot messages only).

    waveform is an optional DataFrame for a voice message (FE-010). The last four are for bot
    messages (Sprint 4): tips and follow_up come from the BotReply, crisis is the CrisisResult
    of that turn (only kept when it is a crisis), note is a short frontend hint under the reply.
    Each turn keeps its own emotion, risk and crisis flag, so history never shows the latest ones only.
    """
    message = {"role": role, "text": text, "emotion": emotion}
    if waveform is not None:
        message["waveform"] = waveform
    if risk is not None:
        message["risk"] = risk
    if tips:
        message["tips"] = list(tips)
    if follow_up:
        message["follow_up"] = follow_up
    if crisis is not None:
        message["crisis"] = crisis
    if note:
        message["note"] = note
    get_messages().append(message)


# Used only when the backend sends a blank reply message; a normal reply is shown exactly as sent.
EMPTY_REPLY_TEXT = "Thank you for sharing that with me."


def add_bot_turn(turn, note: str | None = None) -> None:
    """Store the bot side of a ChatTurn: the reply text exactly as the backend wrote it (FE-017).

    The reply text is never rewritten or filtered here (sprint-4.md). Missing parts
    (no reply, no tips, no follow-up) are simply left out of the stored message.
    """
    reply = getattr(turn, "reply", None)
    message = getattr(reply, "message", None)
    text = message if isinstance(message, str) and message.strip() else EMPTY_REPLY_TEXT
    suggestions = getattr(reply, "suggestions", None)
    follow_up = getattr(reply, "follow_up", "")
    crisis = getattr(turn, "crisis", None)
    add_message(
        "bot",
        text,
        emotion=getattr(turn, "emotion", None),
        risk=getattr(turn, "risk", None),
        tips=suggestions if isinstance(suggestions, (list, tuple)) else None,
        follow_up=follow_up if isinstance(follow_up, str) else "",
        crisis=crisis if getattr(crisis, "is_crisis", False) else None,
        note=note,
    )


# --- Quick replies (FE-019) ------------------------------------------------------------
# A tapped quick reply is parked in session state by the button callback and sent at the top of
# the next run, so the new messages are drawn in the same pass.
def queue_quick_reply(text: str) -> None:
    st.session_state["pending_quick"] = text


def pop_quick_reply():
    """Return the parked quick reply (and forget it, so it is never sent twice), or None."""
    return st.session_state.pop("pending_quick", None)
