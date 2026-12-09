"""Model Results page (FE-008): metrics tables, bar chart, confusion matrices."""
import altair as alt
import streamlit as st

from ui.charts import confusion_chart
from ui.components import setup_page
from ui.results import load_confusions, load_model_table

setup_page("Model Results")  # page title, theme, logo and the disclaimer, like every other page
st.title("Model Results")
st.caption("How well the emotion models perform on held-out test data.")

shown_any = False
for title, filename in [("Text emotion models", "text_models.csv"),
                        ("Speech emotion models", "speech_models.csv")]:
    df = load_model_table(filename)
    if df is None:
        continue
    shown_any = True
    st.subheader(title)
    st.dataframe(df, width="stretch", hide_index=True)
    long = df.melt(id_vars="model", value_vars=["accuracy", "macro_f1"],
                   var_name="metric", value_name="score")
    chart = (alt.Chart(long).mark_bar().encode(
        x=alt.X("model:N", title="Model"),
        xOffset="metric:N",
        y=alt.Y("score:Q", title="Score", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("metric:N", title="Metric"),
        tooltip=["model", "metric", alt.Tooltip("score:Q", format=".3f")],
    ))
    st.altair_chart(chart, width="stretch", alt=f"Bar chart of accuracy and macro F1 for each {title.lower()[:-1]}.")

confusions = load_confusions()
if confusions:
    shown_any = True
    st.subheader("Confusion matrices")
    st.caption("Rows = true emotion, columns = predicted emotion.")
    for model, cm in confusions.items():
        st.markdown(f"**{model}**")
        chart = confusion_chart(cm)
        if chart is None:
            st.info("This matrix could not be drawn.")
            continue
        st.altair_chart(chart, width="stretch", alt=f"Confusion matrix of the {model} model.")

if not shown_any:
    st.info("Results are not available yet. They will appear here once the backend "
            "exports them to the results folder.")
