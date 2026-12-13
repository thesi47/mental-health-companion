"""Home page: the full web UI (chat, voice, insights, resources).

The page is a Streamlit custom component (ui/serein/dist). Its source lives in webui_src/.
"""
import streamlit as st

st.set_page_config(page_title="AI-Based Mental Health Companion", page_icon="🌿", layout="wide", initial_sidebar_state="collapsed")

from ui.serein_bridge import render_app  # noqa: E402

render_app()
