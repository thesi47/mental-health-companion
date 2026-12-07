"""Session helpers: anonymous user id and chat history (frontend only)."""
import re
import uuid

import streamlit as st


# --- Identity (FE-020, decision 3) -----------------------------------------------------
# The user types a nickname (or continues with a random anonymous id). The nickname, lower-cased,
# is what we pass to the backend as user_id; the backend stores only an anonymous id derived from it.
MAX_NICKNAME_LENGTH = 30
# False: the identity box sits above the chat and a message without a choice gets an anonymous id.
# True: the chat stays hidden until a nickname or "continue anonymously" is chosen.
IDENTITY_REQUIRED = False

ERR_NICKNAME_EMPTY = "Please type a nickname first."
ERR_NICKNAME_LONG = f"Please use {MAX_NICKNAME_LENGTH} characters or fewer for your nickname."
ERR_NICKNAME_CHARS = "Please use only letters, numbers, spaces, dots, dashes or underscores in your nickname."
ERR_NICKNAME_PHONE = "A nickname should not look like a phone number. Please pick a made-up name instead."

_NICKNAME_PATTERN = re.compile(r"[\w .\-]+")
_CHAT_KEYS = ("messages", "crisis_alert", "pending_quick")


def clean_nickname(raw):
    """Check a typed nickname. Returns (nickname, None) or ("", friendly error message).

    Extra spaces are squeezed. Only letters, numbers, spaces, dots, dashes and underscores are
    allowed, at most MAX_NICKNAME_LENGTH characters, and nothing that looks like a phone number.
    """
    text = " ".join(str(raw if raw is not None else "").split())
    if not text:
        return "", ERR_NICKNAME_EMPTY
    if len(text) > MAX_NICKNAME_LENGTH:
        return "", ERR_NICKNAME_LONG
    if not _NICKNAME_PATTERN.fullmatch(text):
        return "", ERR_NICKNAME_CHARS
    if sum(ch.isdigit() for ch in text) >= 7:
        return "", ERR_NICKNAME_PHONE
    return text, None


def _clear_chat() -> None:
    for key in _CHAT_KEYS:
        st.session_state.pop(key, None)


def has_identity() -> bool:
    """True once a nickname was chosen, "continue anonymously" was used, or a message was sent."""
    return "user_id" in st.session_state


def get_nickname():
    """The nickname as typed (for display), or None."""
    return st.session_state.get("nickname")


def is_anonymous() -> bool:
    return has_identity() and get_nickname() is None


def set_nickname(raw):
    """Use a nickname. Returns None on success, or a friendly error message (nothing changes).

    Switching to a different person clears the on-screen chat, so two histories never mix.
    """
    nickname, error = clean_nickname(raw)
    if error:
        return error
    user_id = nickname.casefold()
    if st.session_state.get("user_id") != user_id:
        _clear_chat()
    st.session_state["nickname"] = nickname
    st.session_state["user_id"] = user_id
    return None


def use_anonymous() -> None:
    """Continue with a fresh random anonymous id (the on-screen chat is cleared)."""
    _clear_chat()
    st.session_state.pop("nickname", None)
    st.session_state["user_id"] = "anon-" + uuid.uuid4().hex[:12]


def forget_identity() -> None:
    """Forget who this is and everything on screen (used after "Delete my data")."""
    for key in ("user_id", "nickname", "identity_error", *_CHAT_KEYS):
        st.session_state.pop(key, None)


def get_user_id() -> str:
    """The id to pass to the backend: the nickname, or an anonymous random id made on first use."""
    if "user_id" not in st.session_state:
        st.session_state["user_id"] = "anon-" + uuid.uuid4().hex[:12]
    return st.session_state["user_id"]


def reset_chat() -> None:
    """Forget this chat (used by demo mode).

    With a nickname the identity stays and only the messages go. Without one, a fresh anonymous
    id is used, so the backend's risk history starts empty too.
    """
    keys = _CHAT_KEYS if get_nickname() else ("user_id", *_CHAT_KEYS)
    for key in keys:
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
