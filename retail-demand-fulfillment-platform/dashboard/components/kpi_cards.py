import streamlit as st

def kpi_card(label, value, delta=None, help_text=None):
    st.metric(label=label, value=value, delta=delta, help=help_text)

def render_kpi_row(metrics):
    cols = st.columns(len(metrics), gap="small")
    for col, (label, value, delta, delta_color) in zip(cols, metrics):
        with col:
            st.metric(label=label, value=value, delta=delta, delta_color=delta_color or "normal")
