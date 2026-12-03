"""Library page: upload, classify, browse and manage indexed documents."""

from __future__ import annotations

from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from src.classifier.dataset import VALID_CATEGORIES
from src.documind import registry
from src.documind.config import settings
from src.pipeline import (
    DuplicateDocumentError,
    InvalidDocumentError,
    delete_document,
    process_upload,
    rebuild_index,
    set_document_category,
)
from src.vector_store import OllamaUnavailableError
from ui.components import CATEGORY_HEX, category_badge, human_size, page_header

page_header("Library", "Upload PDFs: each one is validated, classified and indexed for search.")

# ----------------------------------------------------------------------------
# Upload
# ----------------------------------------------------------------------------
with st.container(border=True):
    st.markdown("**Add documents**")
    files = st.file_uploader(
        "PDF files", type="pdf", accept_multiple_files=True, label_visibility="collapsed",
        help=f"Text PDFs up to {settings.max_file_mb} MB and {settings.max_pages} pages.",
    )
    if st.button("Classify and index", type="primary", icon=":material/upload:", disabled=not files):
        for file in files or []:
            with st.status(f"{file.name}", expanded=True) as status:
                try:
                    st.write("Validating, classifying and indexing…")
                    result = process_upload(file.name, file.getvalue())
                except DuplicateDocumentError as exc:
                    status.update(label=f"{file.name} — duplicate", state="error")
                    st.warning(str(exc))
                except (InvalidDocumentError, OllamaUnavailableError) as exc:
                    status.update(label=f"{file.name} — rejected", state="error")
                    st.error(str(exc))
                except Exception as exc:
                    status.update(label=f"{file.name} — failed", state="error")
                    st.error(f"Unexpected error: {exc}")
                else:
                    status.update(label=f"{result['filename']} — {result['chunks']} chunks indexed",
                                  state="complete")
                    category_badge(result["category"], result.get("confidence"))
                    if result["category"] == "uncertain":
                        st.caption(f"Low confidence (best guess: {result.get('best_guess')}). "
                                   "You can set the category below.")

documents = registry.list_documents()

if not documents:
    st.info("Your library is empty. Upload PDFs above, or load the demo documents from the Assistant.")
    st.stop()

# ----------------------------------------------------------------------------
# Overview
# ----------------------------------------------------------------------------
frame = pd.DataFrame([vars(d) for d in documents])
c1, c2, c3, c4 = st.columns(4)
c1.metric("Documents", len(frame), border=True)
c2.metric("Pages", int(frame["pages"].sum()), border=True)
c3.metric("Indexed chunks", int(frame["chunks"].sum()), border=True)
c4.metric("Storage", human_size(int(frame["size_bytes"].sum())), border=True)

counts = frame["category"].value_counts().rename_axis("category").reset_index(name="documents")
chart = (
    alt.Chart(counts)
    .mark_bar(cornerRadiusEnd=4)
    .encode(
        x=alt.X("documents:Q", title=None, axis=alt.Axis(tickMinStep=1)),
        y=alt.Y("category:N", sort="-x", title=None, axis=alt.Axis(labelLimit=200, labelOverlap=False)),
        color=alt.Color("category:N", legend=None, scale=alt.Scale(
            domain=list(CATEGORY_HEX), range=list(CATEGORY_HEX.values()))),
        tooltip=["category", "documents"],
    )
    .properties(height=max(110, 40 * len(counts)))
)
st.altair_chart(chart, width="stretch")

# ----------------------------------------------------------------------------
# Documents
# ----------------------------------------------------------------------------
f1, f2 = st.columns([2, 1])
query = f1.text_input("Search by name", placeholder="Filter documents…", label_visibility="collapsed")
category_filter = f2.multiselect("Category", sorted(frame["category"].unique()),
                                 placeholder="All categories", label_visibility="collapsed",
                                 format_func=str.title)

choices = list(VALID_CATEGORIES)

for doc in documents:
    if query and query.lower() not in doc.filename.lower():
        continue
    if category_filter and doc.category not in category_filter:
        continue

    with st.container(border=True):
        info, actions = st.columns([3, 2], vertical_alignment="center")
        with info:
            st.markdown(f"**{doc.filename}**")
            with st.container(horizontal=True):
                category_badge(doc.category, doc.confidence if doc.category_source == "model" else None)
                if doc.category_source == "user":
                    st.badge("set by you", icon=":material/person:", color="gray")
            uploaded = datetime.fromisoformat(doc.uploaded_at).strftime("%d %b %Y, %H:%M")
            st.caption(f"{doc.pages} pages · {doc.chunks} chunks · {human_size(doc.size_bytes)} · {uploaded}")
        with actions:
            current = doc.category if doc.category in choices else None
            new_category = st.selectbox(
                "Category", choices, index=choices.index(current) if current else None,
                key=f"cat-{doc.filename}", format_func=str.title, placeholder="Set category…",
                label_visibility="collapsed",
            )
            b1, b2 = st.columns(2)
            if b1.button("Save", key=f"save-{doc.filename}", icon=":material/check:", width="stretch",
                         disabled=new_category in (None, doc.category)):
                set_document_category(doc.filename, str(new_category))
                st.toast(f"{doc.filename} → {str(new_category).title()}")
                st.rerun()
            with b2.popover("Delete", icon=":material/delete:", width="stretch"):
                st.write(f"Remove **{doc.filename}** from the index and the documents folder?")
                if st.button("Delete permanently", key=f"del-{doc.filename}", type="primary"):
                    delete_document(doc.filename)
                    st.toast(f"Deleted {doc.filename}")
                    st.rerun()

with st.expander("Maintenance"):
    st.caption("Re-index every PDF in the documents folder (needed after changing the embedding "
               "settings). Categories you set by hand are kept.")
    if st.button("Rebuild index", icon=":material/sync:"):
        bar = st.progress(0.0)
        summary = rebuild_index(progress=lambda value, name: bar.progress(value, text=name))
        st.success(f"{summary['indexed']} document(s) re-indexed.")
        for name, error in summary["failed"].items():
            st.warning(f"{name}: {error}")
