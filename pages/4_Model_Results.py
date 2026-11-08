"""Model Results page (FE-008): metrics tables, bar chart, confusion matrices."""
import altair as alt
import streamlit as st

from ui.components import disclaimer
from ui.results import load_confusions, load_model_table

disclaimer()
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
    st.dataframe(df, use_container_width=True, hide_index=True)
    long = df.melt(id_vars="model", value_vars=["accuracy", "macro_f1"],
                   var_name="metric", value_name="score")
    chart = (alt.Chart(long).mark_bar().encode(
        x=alt.X("model:N", title="Model"),
        xOffset="metric:N",
        y=alt.Y("score:Q", title="Score", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("metric:N", title="Metric"),
        tooltip=["model", "metric", alt.Tooltip("score:Q", format=".3f")],
    ))
    st.altair_chart(chart, use_container_width=True)

confusions = load_confusions()
if confusions:
    shown_any = True
    st.subheader("Confusion matrices")
    st.caption("Rows = true emotion, columns = predicted emotion.")
    for model, cm in confusions.items():
        st.markdown(f"**{model}**")
        long = (cm.reset_index().rename(columns={cm.index.name or "index": "true"})
                .melt(id_vars="true", var_name="predicted", value_name="count"))
        base = alt.Chart(long).encode(
            x=alt.X("predicted:N", title="Predicted"),
            y=alt.Y("true:N", title="True"))
        heat = base.mark_rect().encode(
            color=alt.Color("count:Q", scale=alt.Scale(scheme="blues"), legend=None))
        text = base.mark_text().encode(text="count:Q")
        st.altair_chart(heat + text, use_container_width=True)

if not shown_any:
    st.info("Results are not available yet. They will appear here once the backend "
            "exports them to the results folder.")
