"""Chat page (FE-005, FE-006, FE-007). Calls only src.services / src.schemas."""
import logging

import streamlit as st

from src.services import process_message

try:
    from src.schemas import ServiceError  # decision 7
except ImportError:  # pragma: no cover
    from src.services import ServiceError

from ui.cards import emotion_card, error_box
from ui.components import disclaimer
from ui.session import add_message, get_messages, get_user_id

log = logging.getLogger(__name__)

disclaimer()
st.title("Chat")

text = st.chat_input("How are you feeling today?")
error = None

if text is not None:
    if not text.strip():
        st.warning("Please type a message before sending.")
    else:
        add_message("user", text)
        try:
            with st.spinner("Reading your message…"):
                turn = process_message(get_user_id(), text=text)
            # Risk, crisis and reply are placeholders until Sprints 3-4: not shown.
            add_message("bot", "Here's what I picked up from your message.", emotion=turn.emotion)
        except ServiceError as e:
            error = str(e)
        except Exception:  # the app must never crash
            log.exception("Unexpected error in chat page")
            error = "Something unexpected went wrong. Please try again in a moment."

messages = get_messages()
if not messages:
    st.info("Say hello to get started. Tell me how you're feeling in a sentence or two.")

for m in messages:
    with st.chat_message("user" if m["role"] == "user" else "assistant"):
        st.write(m["text"])
        if m.get("emotion") is not None:
            emotion_card(m["emotion"])

if error:
    error_box(error)
