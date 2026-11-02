"""Streamlit entry point. Files in pages/ appear in the sidebar by numeric prefix."""
import streamlit as st

from ui.components import APP_NAME, setup_page

setup_page("Home")

st.title(APP_NAME)
st.write(
    "A place to put how you feel into words or voice, and get calm, supportive "
    "suggestions in return."
)

st.subheader("Where to go")
st.page_link("pages/1_Chat.py", label="Chat: tell us how you are feeling")
st.page_link("pages/2_Mood_Dashboard.py", label="Mood dashboard: see how your mood changes over time")
st.page_link("pages/3_Resources.py", label="Resources: where to find help")
st.page_link("pages/4_Model_Results.py", label="Model results: how well the analysis works")

st.caption("Sprint 0 skeleton: pages are placeholders until their sprint.")
