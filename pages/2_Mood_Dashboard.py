import streamlit as st

from ui.components import setup_page
from ui.identity import identity_panel
from ui.session import has_identity

setup_page("Mood Dashboard")

st.title("Mood Dashboard")
identity_panel()  # FE-020: the dashboard shows the history of whoever is chosen here

if not has_identity():
    st.info("Choose a nickname above, or continue anonymously, to see your mood history.")
    st.stop()

st.info("Your mood trend and history arrive in the next steps of Sprint 5.")
