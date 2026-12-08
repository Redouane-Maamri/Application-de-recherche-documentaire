"""Ask page: questions answered from the user's documents, with sources."""

from __future__ import annotations

import streamlit as st

from src.documind import registry
from src.pipeline import InvalidDocumentError, process_upload
from src.rag import answer_question
from src.vector_store import OllamaUnavailableError
from ui.components import CATEGORY_LABELS, SAMPLE_DIR, category_label, page_header

page_header("Ask your documents", "Get answers from your PDFs, with the page they come from.")

documents = registry.list_documents()


def load_examples() -> None:
    pdfs = sorted(SAMPLE_DIR.glob("*.pdf"))
    progress = st.progress(0.0, text="Adding example documents…")
    for number, pdf in enumerate(pdfs, start=1):
        try:
            process_upload(pdf.name, pdf.read_bytes())
        except InvalidDocumentError:
            pass  # already added
        except OllamaUnavailableError:
            st.error("The AI assistant is not available. Please start Ollama and try again.")
            return
        progress.progress(number / len(pdfs))
    st.rerun()


if not documents:
    st.markdown(
        '<div class="dm-empty"><h4>Add your first document</h4>'
        '<p class="dm-muted">Upload PDFs in <b>My documents</b>, then ask questions about them here. '
        'You can also try DocuMind with four example documents.</p></div>',
        unsafe_allow_html=True,
    )
    with st.container(horizontal=True, vertical_alignment="center"):
        upload = st.button("Upload documents", type="primary", icon=":material/upload:")
        examples = st.button("Try with examples", icon=":material/auto_awesome:")
    if upload:
        st.switch_page("ui/library.py")
    if examples:
        load_examples()
    st.stop()


# ----------------------------------------------------------------------------
# Search scope
# ----------------------------------------------------------------------------
col_docs, col_types, col_new = st.columns([3, 2, 1], vertical_alignment="bottom")
names = [d.filename for d in documents]
types = sorted({d.category for d in documents}, key=category_label)
selected_docs = col_docs.multiselect("Search in", names, placeholder="All my documents")
selected_types = col_types.multiselect("Document type", types, placeholder="All types",
                                       format_func=category_label)
if col_new.button("New chat", icon=":material/add_comment:", width="stretch"):
    st.session_state.messages = []
    st.rerun()

source_filter: str | list[str] | None
if len(selected_docs) == 1:
    source_filter = selected_docs[0]
else:
    source_filter = selected_docs or None

# "Uncategorized" covers both internal labels.
category_filter = None
if selected_types:
    category_filter = [c for c in CATEGORY_LABELS if category_label(c) in
                       {category_label(t) for t in selected_types}]


# ----------------------------------------------------------------------------
# Conversation
# ----------------------------------------------------------------------------
def show_sources(message: dict) -> None:
    passages = message.get("citations") or []
    if message.get("abstained") or not passages:
        return
    with st.expander(f"Sources ({len(passages)})", icon=":material/menu_book:"):
        for passage in passages:
            st.markdown(f"**{passage['source']}** · page {passage['page']}")
            text = passage["text"]
            st.caption(text[:500] + ("…" if len(text) > 500 else ""))


VERIFICATION_STYLE = {
    "verified": (":material/verified:", "green", "Verified"),
    "wrong_citation": (":material/swap_horiz:", "orange", "Proof on another page"),
    "partial": (":material/rule:", "orange", "Partly supported"),
    "unsupported": (":material/report:", "red", "Not found in the source"),
}


def show_verification(message: dict) -> None:
    """Sentence-by-sentence proof: each claim of the answer checked against its source."""
    check = message.get("verification")
    if message.get("abstained") or not check or not check.get("checked"):
        return
    statuses = [claim["status"] for claim in check["claims"]]
    verified, checked = statuses.count("verified"), len(statuses)
    if verified == checked:
        st.badge(f"{verified}/{checked} sentences verified against the sources",
                 icon=":material/verified:", color="green")
    else:
        parts = [f"{verified}/{checked} verified"]
        for status, words in (("partial", "partly supported"), ("wrong_citation", "wrong page cited"),
                              ("unsupported", "not found in the source")):
            if statuses.count(status):
                parts.append(f"{statuses.count(status)} {words}")
        alarm = "unsupported" in statuses or "wrong_citation" in statuses
        st.badge(" · ".join(parts), icon=":material/report:" if alarm else ":material/rule:",
                 color="orange" if alarm else "blue")
    with st.expander("Proof for each sentence", icon=":material/fact_check:"):
        for claim in check["claims"]:
            icon, color, label = VERIFICATION_STYLE[claim["status"]]
            st.badge(label, icon=icon, color=color)  # type: ignore[arg-type]
            st.markdown(claim["text"])
            evidence = claim["evidence"]
            if claim["status"] == "unsupported" and claim["missing_facts"]:
                st.caption("Not in the cited passage: " + ", ".join(claim["missing_facts"]))
            elif evidence["sentence"]:
                where = f"{evidence['source']} · page {evidence['page']}"
                if claim["status"] == "wrong_citation":
                    where = f"found in {where}, not in the cited passage"
                st.caption(f"« {evidence['sentence'][:300]} » — {where}")


if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant":
            show_verification(message)
            show_sources(message)

question = st.chat_input("Ask a question…")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        placeholder.markdown("_Looking through your documents…_")

        def show_partial(text: str) -> None:
            placeholder.markdown(text + " ▌")

        try:
            result = answer_question(
                question,
                source=source_filter,
                categories=category_filter,
                on_token=show_partial,
            )
        except OllamaUnavailableError:
            placeholder.error("The AI assistant is not available. Please start Ollama and try again.")
        except Exception:
            placeholder.error("Sorry, something went wrong. Please try again.")
        else:
            placeholder.markdown(result["answer"])
            message = {"role": "assistant", "content": result["answer"], **result}
            show_verification(message)
            show_sources(message)
            st.session_state.messages.append(message)
