"""Chat page (FE-005 to FE-019). Calls only src.services / src.schemas."""
import logging

import streamlit as st

from src.services import process_message

try:
    from src.schemas import ServiceError  # decision 7
except ImportError:  # pragma: no cover
    from src.services import ServiceError

from ui.audio_input import SPEECH_HINT, render_voice_input, send_voice_message
from ui.cards import emotion_card, error_box
from ui.charts import waveform_chart
from ui.components import (
    QUICK_REPLIES,
    crisis_banner,
    follow_up_question,
    quick_replies,
    risk_badge,
    setup_page,
    tip_cards,
    why_panel,
)
from ui.demo import DEMO_NOTE, DEMO_SEQUENCES
from ui.identity import identity_panel
from ui.session import (
    add_bot_turn,
    add_message,
    get_crisis_alert,
    get_messages,
    IDENTITY_REQUIRED,
    get_user_id,
    has_identity,
    pop_quick_reply,
    queue_quick_reply,
    reset_chat,
    set_crisis_alert,
)

log = logging.getLogger(__name__)

setup_page("Chat")  # page config, theme (needed for the risk badge colors), logo, disclaimer
st.title("Chat")
identity_slot = st.container()  # filled after the message is processed, so it shows the current identity
banner_slot = st.container()  # filled after the message is processed, so it is always above the chat


def note_crisis(turn) -> None:
    """Remember a crisis flag from the backend. Risk and crisis are separate signals."""
    crisis = getattr(turn, "crisis", None)
    if getattr(crisis, "is_crisis", False):
        set_crisis_alert(crisis)


def send_text(text: str):
    """Send one typed message through the backend. Returns an error message, or None."""
    add_message("user", text)
    try:
        with st.spinner("Reading your message…"):
            turn = process_message(get_user_id(), text=text)
        add_bot_turn(turn)  # FE-017: the backend's reply text, shown exactly as sent
        note_crisis(turn)
    except ServiceError as e:
        return str(e)
    except Exception:  # the app must never crash
        log.exception("Unexpected error in chat page")
        return "Something unexpected went wrong. Please try again in a moment."
    return None


if IDENTITY_REQUIRED and not has_identity():  # FE-020: the chat waits for a nickname or "continue anonymously"
    with identity_slot:
        identity_panel()
    st.stop()

queued_reply = pop_quick_reply()  # a quick reply tapped on the previous run (FE-019)
text = st.chat_input("How are you feeling today?")
error = None

if text is not None:
    if not text.strip():
        st.warning("Please type a message before sending.")
    else:
        error = send_text(text)
elif queued_reply in QUICK_REPLIES:  # only the fixed sentences are ever sent this way
    error = send_text(queued_reply)

# Defense demo mode (FE-016): buttons that send dummy sample messages.
with st.sidebar.expander("🎬 Demo mode (for presentations)"):
    st.caption(DEMO_NOTE)
    for key, sequence in DEMO_SEQUENCES.items():
        if st.button(sequence.label, key=f"demo_{key}"):
            for sample in sequence.messages:
                error = send_text(sample)
                if error:
                    break  # stop at the first problem and show it
        st.caption(sequence.description)
    if st.button("Start over (new chat)", key="demo_reset"):
        reset_chat()
        error = None

# Voice input (FE-009, FE-010, FE-011). One input at a time: text above or a voice clip here.
with st.expander("🎤 Send a voice message"):
    voice = render_voice_input()
    if voice is not None and st.button("Analyse voice message", key="send_voice"):
        result = send_voice_message(get_user_id(), voice)
        if result.error:
            error = result.error
        else:
            add_message("user", "🎤 Voice message", waveform=result.waveform)
            add_bot_turn(result.turn, note=SPEECH_HINT)
            note_crisis(result.turn)

# FE-020: show who is chatting (filled here so it reflects a message sent in this run).
with identity_slot:
    identity_panel()

# Decision (Sprint 4): once a crisis flag has been raised, the banner stays above the chat for the
# rest of the session, however many normal messages follow. Each flagged turn also keeps a short
# text marker in the history. "Start over" (demo mode) is what clears both.
alert = get_crisis_alert()
if alert is not None:
    with banner_slot:
        crisis_banner(alert)

messages = get_messages()
if not messages:
    st.info("Say hello to get started. Tell me how you're feeling in a sentence or two.")

bot_positions = [i for i, item in enumerate(messages) if item["role"] != "user"]
latest_bot = bot_positions[-1] if bot_positions else -1  # only the newest reply shows its tips open

for position, m in enumerate(messages):
    with st.chat_message("user" if m["role"] == "user" else "assistant"):
        st.write(m["text"])
        if m.get("note"):
            st.caption(m["note"])
        if m.get("crisis") is not None:
            st.warning("Support options are shown at the top of this page.", icon="⚠️")
        if m.get("tips"):
            tip_cards(m["tips"], expanded=(position == latest_bot))  # FE-018
        if m.get("follow_up") and position == latest_bot:
            follow_up_question(m["follow_up"])  # FE-019: only the newest question is still current
        if m.get("waveform") is not None:
            waveform_chart(m["waveform"])
        if m.get("emotion") is not None:
            emotion_card(m["emotion"])
        if m.get("risk") is not None:
            risk_badge(m["risk"])
            why_panel(m["risk"])

# FE-019: quick replies under the newest reply. Not after a crisis flag (support comes first),
# and only when the reply asked a follow-up question.
if messages and messages[-1]["role"] != "user":
    newest = messages[-1]
    if newest.get("follow_up") and newest.get("crisis") is None:
        quick_replies(queue_quick_reply)

if error:
    error_box(error)
