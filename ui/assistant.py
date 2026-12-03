"""Assistant page: grounded question answering over the indexed documents."""

from __future__ import annotations

import streamlit as st

from src.documind import registry
from src.pipeline import InvalidDocumentError, process_upload
from src.rag import answer_question
from src.vector_store import OllamaUnavailableError
from ui.components import SAMPLE_DIR, category_badge, page_header

page_header("Ask your documents",
            "Answers come only from your indexed PDFs, with the exact page they come from.")

documents = registry.list_documents()


def load_demo_documents() -> None:
    pdfs = sorted(SAMPLE_DIR.glob("*.pdf"))
    progress = st.progress(0.0, text="Indexing demo documents…")
    for number, pdf in enumerate(pdfs, start=1):
        try:
            process_upload(pdf.name, pdf.read_bytes())
        except InvalidDocumentError:
            pass  # already indexed
        except OllamaUnavailableError as exc:
            st.error(str(exc))
            return
        progress.progress(number / len(pdfs), text=f"Indexed {pdf.name}")
    st.rerun()


if not documents:
    st.markdown(
        '<div class="dm-empty"><h4>No document indexed yet</h4>'
        '<p class="dm-muted">Upload your PDFs in the Library, or load the four demo documents '
        '(a sensor manual, course notes, a business report and an HR policy, FR/EN) to try '
        'DocuMind right away.</p></div>',
        unsafe_allow_html=True,
    )
    with st.container(horizontal=True, vertical_alignment="center"):
        load = st.button("Load demo documents", type="primary", icon=":material/auto_awesome:")
        st.page_link("ui/library.py", label="Open the Library", icon=":material/folder_open:")
    if load:
        load_demo_documents()
    st.stop()


# ----------------------------------------------------------------------------
# Scope
# ----------------------------------------------------------------------------
with st.container(border=True):
    col_docs, col_cats, col_clear = st.columns([3, 2, 1], vertical_alignment="bottom")
    names = [d.filename for d in documents]
    categories = sorted({d.category for d in documents})
    selected_docs = col_docs.multiselect("Documents", names, placeholder="All documents")
    selected_cats = col_cats.multiselect("Categories", categories, placeholder="All categories",
                                         format_func=str.title)
    if col_clear.button("New chat", icon=":material/refresh:", width="stretch"):
        st.session_state.messages = []
        st.rerun()

source_filter: str | list[str] | None
if len(selected_docs) == 1:
    source_filter = selected_docs[0]
else:
    source_filter = selected_docs or None


# ----------------------------------------------------------------------------
# Conversation
# ----------------------------------------------------------------------------
def render_answer_details(message: dict) -> None:
    if message.get("abstained"):
        st.badge("Not found in your documents", icon=":material/search_off:", color="gray")
        return

    citations = message.get("citations") or []
    with st.container(horizontal=True):
        if citations:
            st.badge(f"Grounded · {len(citations)} source(s)", icon=":material/verified:", color="green")
        else:
            st.badge("No citation", icon=":material/warning:", color="orange")
        if message.get("truncated"):
            st.badge("Partial context", icon=":material/content_cut:", color="orange")
        if message.get("latency_s") is not None:
            st.badge(f"{message['latency_s']} s", icon=":material/timer:", color="gray")

    passages = citations or message.get("sources") or []
    if passages:
        label = "Cited passages" if citations else "Passages given to the model"
        with st.expander(f"{label} ({len(passages)})"):
            for passage in passages:
                st.markdown(f"**{passage['source']}** — page {passage['page']}")
                text = passage["text"]
                st.caption(text[:700] + ("…" if len(text) > 700 else ""))


if "messages" not in st.session_state:
    st.session_state.messages = []

if not st.session_state.messages:
    st.caption("Try: *What is the replacement part number of the AquaSense membrane?* · "
               "*Combien de jours de télétravail sont autorisés ?* · *Give the revenue of each segment.*")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant":
            render_answer_details(message)

question = st.chat_input("Ask a question about your documents…")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        placeholder.markdown("_Searching your documents…_")

        def show_partial(text: str) -> None:
            placeholder.markdown(text + " ▌")

        try:
            result = answer_question(
                question,
                source=source_filter,
                categories=selected_cats or None,
                on_token=show_partial,
            )
        except OllamaUnavailableError as exc:
            placeholder.error(str(exc))
        except Exception as exc:
            placeholder.error(f"Something went wrong: {exc}")
        else:
            placeholder.markdown(result["answer"])
            message = {"role": "assistant", "content": result["answer"], **result}
            render_answer_details(message)
            st.session_state.messages.append(message)

with st.sidebar:
    st.divider()
    st.markdown("**Indexed documents**")
    for doc in documents[:8]:
        st.caption(doc.filename)
        category_badge(doc.category)
    if len(documents) > 8:
        st.caption(f"… and {len(documents) - 8} more")
