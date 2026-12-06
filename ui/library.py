"""My documents page: add, browse, organize and delete PDFs."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from src.classifier.dataset import VALID_CATEGORIES
from src.documind import registry
from src.documind.config import settings
from src.pipeline import (
    DuplicateDocumentError,
    InvalidDocumentError,
    delete_document,
    process_upload,
    set_document_category,
)
from src.vector_store import OllamaUnavailableError
from ui.components import category_badge, category_label, human_size, page_header, show_classification

page_header("My documents", "Add PDFs and DocuMind sorts them by type, ready for your questions.")

# ----------------------------------------------------------------------------
# Add documents
# ----------------------------------------------------------------------------
with st.container(border=True):
    files = st.file_uploader(
        "Add PDF documents", type="pdf", accept_multiple_files=True,
        help=f"PDF files with text, up to {settings.max_file_mb} MB each.",
    )
    if st.button("Add to my documents", type="primary", icon=":material/upload:", disabled=not files):
        for file in files or []:
            with st.status(file.name, expanded=True) as status:
                try:
                    result = process_upload(file.name, file.getvalue())
                except DuplicateDocumentError as exc:
                    status.update(label=f"{file.name} — already in your documents", state="error")
                    st.write(str(exc))
                except InvalidDocumentError as exc:
                    status.update(label=f"{file.name} — could not be added", state="error")
                    st.write(str(exc))
                except OllamaUnavailableError:
                    status.update(label=f"{file.name} — AI assistant unavailable", state="error")
                    st.write("Please start Ollama and try again.")
                except Exception:
                    status.update(label=f"{file.name} — could not be added", state="error")
                    st.write("Something went wrong while reading this file.")
                else:
                    kind = category_label(result["category"])
                    show_classification(result)
                    status.update(label=f"{result['filename']} — added ({kind})", state="complete",
                                  expanded=True)  # keep the type and the scores visible

documents = registry.list_documents()

if not documents:
    st.info("You have no documents yet. Add PDFs above to get started.", icon=":material/folder_open:")
    st.stop()

# ----------------------------------------------------------------------------
# Overview and filters
# ----------------------------------------------------------------------------
c1, c2, c3 = st.columns(3)
c1.metric("Documents", len(documents), border=True)
c2.metric("Pages", sum(d.pages for d in documents), border=True)
c3.metric("Document types", len({category_label(d.category) for d in documents}), border=True)

f1, f2 = st.columns([2, 1])
query = f1.text_input("Search", placeholder="Search by name…", label_visibility="collapsed",
                      icon=":material/search:")
labels = sorted({category_label(d.category) for d in documents})
type_filter = f2.multiselect("Type", labels, placeholder="All types", label_visibility="collapsed")

choices = list(VALID_CATEGORIES)

shown = 0
for doc in documents:
    if query and query.lower() not in doc.filename.lower():
        continue
    if type_filter and category_label(doc.category) not in type_filter:
        continue
    shown += 1

    with st.container(border=True):
        info, actions = st.columns([3, 2], vertical_alignment="center")
        with info:
            st.markdown(f"**{doc.filename}**")
            category_badge(doc.category)
            if doc.category_source == "user":
                st.caption("Type set by you")
            elif doc.confidence is not None:
                st.caption(f"Type predicted by the classifier · {doc.confidence:.0%} confidence")
            added = datetime.fromisoformat(doc.uploaded_at).strftime("%d %b %Y")
            st.caption(f"{doc.pages} pages · {human_size(doc.size_bytes)} · added {added}")
        with actions:
            current = doc.category if doc.category in choices else None
            new_type = st.selectbox(
                "Type", choices, index=choices.index(current) if current else None,
                key=f"type-{doc.filename}", format_func=category_label,
                placeholder="Choose a type…", label_visibility="collapsed",
            )
            b1, b2 = st.columns(2)
            if b1.button("Save", key=f"save-{doc.filename}", icon=":material/check:", width="stretch",
                         disabled=new_type in (None, doc.category)):
                set_document_category(doc.filename, str(new_type))
                st.toast(f"{doc.filename} is now {category_label(str(new_type))}")
                st.rerun()
            with b2.popover("Delete", icon=":material/delete:", width="stretch"):
                st.write(f"Delete **{doc.filename}**? This cannot be undone.")
                if st.button("Delete", key=f"del-{doc.filename}", type="primary"):
                    delete_document(doc.filename)
                    st.toast(f"{doc.filename} deleted")
                    st.rerun()

if not shown:
    st.caption("No document matches your search.")
