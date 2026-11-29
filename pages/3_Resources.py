"""Resources page (FE-014): verified helplines, coping guides and the disclaimer.

Reads config/helplines.json through ui.helplines. No helpline number is written in the code.
"""
import streamlit as st

from ui.components import helpline_cards, setup_page
from ui.coping_guides import COPING_GUIDES, COPING_NOTE
from ui.helplines import EMERGENCY_LINE, load_helplines

setup_page("Resources")
st.title("Resources")
st.info(EMERGENCY_LINE)

st.subheader("Helplines")
helpline_cards(load_helplines())

st.subheader("Calming ideas to try")
st.caption(COPING_NOTE)
for guide in COPING_GUIDES:
    with st.container(border=True):
        st.markdown(f"**{guide['title']}**")
        st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(guide["steps"], start=1)))
