import streamlit as st

from src.services import get_mood_summary
from ui.cards import error_box
from ui.charts import (
    distribution_text,
    emotion_distribution_chart,
    emotion_frame,
    latest_level_text,
    mood_trend_chart,
    summary_frame,
)
from ui.components import setup_page
from ui.dashboard import DEFAULT_DAYS, NO_DATA_TEXT, call_service
from ui.identity import identity_panel
from ui.session import get_user_id, has_identity

setup_page("Mood Dashboard")

st.title("Mood Dashboard")
identity_panel()  # FE-020: the dashboard shows the history of whoever is chosen here

if not has_identity():
    st.info("Choose a nickname above, or continue anonymously, to see your mood history.")
    st.stop()

user_id = get_user_id()
days = DEFAULT_DAYS

summary, summary_error = call_service(get_mood_summary, user_id, days)

if summary_error:
    error_box(summary_error)
elif summary_frame(summary).empty and emotion_frame(summary).empty:
    st.info(NO_DATA_TEXT)
else:
    st.subheader("Mood over time")
    if summary_frame(summary).empty:
        st.info("No daily scores yet for this period.")
    else:
        st.caption(f"Average risk per day over the last {days} days. Higher means a heavier day, not a diagnosis.")
        mood_trend_chart(summary)
        st.caption(latest_level_text(summary))

    st.subheader("Emotions in this period")
    if emotion_frame(summary).empty:
        st.info("No emotions recorded in this period yet.")
    else:
        emotion_distribution_chart(summary)
        st.caption(distribution_text(summary))
