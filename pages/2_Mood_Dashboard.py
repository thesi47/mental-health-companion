import streamlit as st

from src.services import get_history, get_mood_summary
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
from ui.dashboard import (
    DAY_CHOICES,
    DEFAULT_DAYS,
    NO_DATA_TEXT,
    call_service,
    delete_notice,
    delete_panel,
    history_table,
)
from ui.identity import identity_panel
from ui.session import get_user_id, has_identity

setup_page("Mood Dashboard")

st.title("Mood Dashboard")
delete_notice()  # FE-024: the result of "Delete my data", shown once
identity_panel()  # FE-020: the dashboard shows the history of whoever is chosen here

if not has_identity():
    st.info("Choose a nickname above, or continue anonymously, to see your mood history.")
    st.stop()

user_id = get_user_id()

# FE-023: one date filter for the charts and the table.
days = st.selectbox(
    "Show the last",
    DAY_CHOICES,
    index=DAY_CHOICES.index(DEFAULT_DAYS),
    format_func=lambda choice: f"{choice} days",
    key="dashboard_days",
)

summary, summary_error = call_service(get_mood_summary, user_id, days)
records, history_error = call_service(get_history, user_id, days)

for message in dict.fromkeys(e for e in (summary_error, history_error) if e):  # the same text only once
    error_box(message)

has_summary = summary_error is None and not (summary_frame(summary).empty and emotion_frame(summary).empty)
has_history = history_error is None and bool(records)

if summary_error is None and history_error is None and not has_summary and not has_history:
    st.info(NO_DATA_TEXT)
else:
    if summary_error is None:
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

    if history_error is None:
        st.subheader("History")
        history_table(records, days)

# FE-024: always last, also when there is no data yet.
delete_panel()
