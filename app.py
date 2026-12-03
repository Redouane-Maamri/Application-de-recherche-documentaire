"""DocuMind AI — Streamlit entry point (navigation and shared layout)."""

import streamlit as st

from ui.components import inject_css, sidebar_status

st.set_page_config(page_title="DocuMind AI", page_icon="📚", layout="wide")
inject_css()
sidebar_status()

pages = st.navigation(
    [
        st.Page("ui/assistant.py", title="Assistant", icon=":material/forum:", default=True),
        st.Page("ui/library.py", title="Library", icon=":material/folder_open:"),
        st.Page("ui/classifier_page.py", title="Classifier", icon=":material/category:"),
        st.Page("ui/evaluation.py", title="Evaluation", icon=":material/monitoring:"),
    ],
    position="top",
)
pages.run()
