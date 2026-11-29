"""Chart drawing helpers. Sprint 2 adds the waveform; Sprint 5 adds the mood charts."""
from __future__ import annotations

import streamlit as st


def waveform_chart(frame) -> None:
    """Draw the audio waveform. Does nothing if there is no preview data."""
    if frame is None or getattr(frame, "empty", True):
        return
    st.caption("Waveform of your recording")
    st.line_chart(frame, height=140)
