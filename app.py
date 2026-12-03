"""DocuMind AI — Streamlit entry point (navigation and shared layout)."""

import streamlit as st

from ui.components import inject_css, sidebar_status

st.set_page_config(page_title="DocuMind", page_icon="📚", layout="wide")
inject_css()
sidebar_status()

pages = st.navigation(
    [
        st.Page("ui/assistant.py", title="Ask", icon=":material/forum:", default=True),
        st.Page("ui/library.py", title="My documents", icon=":material/folder_open:"),
        # Not in the menu (technical): reachable at /classifier and /evaluation
        # to present the model evaluation during the defence.
        st.Page("ui/classifier_page.py", title="Classifier", url_path="classifier", visibility="hidden"),
        st.Page("ui/evaluation.py", title="Evaluation", url_path="evaluation", visibility="hidden"),
    ],
    position="top",
)
pages.run()
