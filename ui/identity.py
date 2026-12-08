"""Who is using the app (FE-020): nickname box, status line. Frontend only.

Pages call identity_panel() near the top. The nickname rules live in ui.session.
"""
import streamlit as st

from ui.cards import error_box
from ui.session import (
    MAX_NICKNAME_LENGTH,
    get_nickname,
    has_identity,
    set_nickname,
    use_anonymous,
)

NICKNAME_HELP = (
    "Use a made-up name, not your real name or phone number. "
    "Type the same nickname next time to see your history again. "
    "Anyone who types the same nickname can see this history, so pick one that is hard to guess."
)


def _save_nickname() -> None:
    """Callback for the text box (Enter) and the button: validate and keep the nickname."""
    # The typed text stays in the box on purpose: a browser can fire this callback twice in one run
    # (Enter or leaving the box, then the button). Saving the same nickname twice is harmless;
    # clearing the box in between would turn the second call into a "type a nickname" error.
    st.session_state["identity_error"] = set_nickname(st.session_state.get("nickname_input", ""))


def _continue_anonymously() -> None:
    use_anonymous()
    st.session_state.pop("identity_error", None)
    st.session_state["nickname_input"] = ""


def _nickname_form() -> None:
    st.text_input(
        "Nickname",
        key="nickname_input",
        placeholder="For example: BlueFox",
        help=f"Up to {MAX_NICKNAME_LENGTH} characters. {NICKNAME_HELP}",
        on_change=_save_nickname,
    )
    st.caption(NICKNAME_HELP)
    if st.session_state.get("identity_error"):
        error_box(st.session_state["identity_error"])
    st.button("Use this nickname", key="nickname_save", on_click=_save_nickname, width="stretch")
    st.button("Continue anonymously", key="use_anonymous", on_click=_continue_anonymously, width="stretch")


def identity_panel() -> None:
    """Show the nickname box, or who you are now with a way to change it."""
    nickname = get_nickname()
    if not has_identity():
        with st.container(border=True):
            st.markdown("**Before you start: choose a nickname**")
            st.caption("It keeps your mood history together. You can also continue without one.")
            _nickname_form()
    elif nickname:
        st.caption(f"Nickname: **{nickname}**. Your mood history is kept under this nickname.")
        with st.expander("Change nickname"):
            _nickname_form()
    else:
        st.info("You are using a temporary anonymous ID. It is forgotten when you close this page.")
        with st.expander("Choose a nickname to keep your history"):
            _nickname_form()
