from pathlib import Path

import streamlit as st

from src.classifier.predict import classify_pdf
from src.documind.config import settings
from src.pipeline import InvalidDocumentError, ingest_pdf, safe_filename, validate_pdf_bytes
from src.rag import answer_question
from src.vector_store import OllamaUnavailableError, list_sources

DOCUMENTS_DIR = Path("data/documents")


st.set_page_config(
    page_title="DocuMind AI",
    page_icon="📚",
    layout="wide"
)

st.title("📚 DocuMind AI")
st.caption("Local AI document assistant powered by RAG and Machine Learning")


def show_sources(citations: list[dict], sources: list[dict]) -> None:
    """Display cited passages first, then the rest of the context."""
    shown = citations or sources
    label = "Cited sources" if citations else "Retrieved passages (not cited)"
    if not shown:
        return
    with st.expander(f"{label} ({len(shown)})"):
        for passage in shown:
            st.markdown(f"**{passage['source']} — page {passage['page']}**")
            st.caption(passage["text"][:600] + ("…" if len(passage["text"]) > 600 else ""))


# ==========================================
# SIDEBAR: DOCUMENT UPLOAD AND CLASSIFICATION
# ==========================================

with st.sidebar:
    st.header("Your documents")

    files = st.file_uploader(
        "Upload PDFs",
        type="pdf",
        accept_multiple_files=True,
        help=f"Up to {settings.max_file_mb} MB and {settings.max_pages} pages per file.",
    )

    if st.button("Index documents", use_container_width=True):

        if not files:
            st.warning("Upload a PDF first.")

        else:
            for file in files:
                st.divider()
                st.subheader(file.name)

                # STEP 0: VALIDATION BEFORE WRITING TO DISK
                try:
                    data = file.getvalue()
                    validate_pdf_bytes(data)
                    path = DOCUMENTS_DIR / safe_filename(file.name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                except InvalidDocumentError as exc:
                    st.error(f"Rejected: {exc}")
                    continue

                # STEP 1: DOCUMENT CLASSIFICATION
                try:
                    with st.spinner("Classifying document..."):
                        classification = classify_pdf(path)

                    st.success(
                        f"Predicted category: "
                        f"**{classification['category'].title()}**"
                    )

                    with st.expander("Classification scores"):
                        for category, score in classification["scores"].items():
                            st.write(f"{category.title()}: {score:.1%}")
                            st.progress(float(score))

                except Exception as exc:
                    st.warning(f"Classification unavailable: {exc}")

                # STEP 2: RAG INGESTION
                try:
                    with st.spinner("Indexing document into knowledge base..."):
                        count = ingest_pdf(str(path))

                    st.success(
                        f"RAG indexing completed: {count} chunks"
                    )

                except (InvalidDocumentError, OllamaUnavailableError) as exc:
                    st.error(f"Indexing failed: {exc}")
                except Exception as exc:
                    st.error(f"Indexing failed unexpectedly: {exc}")

    with st.expander("Maintenance"):
        stored = sorted(DOCUMENTS_DIR.glob("*.pdf")) if DOCUMENTS_DIR.exists() else []
        st.caption(
            f"{len(stored)} PDF(s) in {DOCUMENTS_DIR}/. Rebuild the index after "
            "changing the embedding settings."
        )
        if st.button("Rebuild index", use_container_width=True, disabled=not stored):
            progress = st.progress(0.0)
            for number, pdf in enumerate(stored, start=1):
                try:
                    ingest_pdf(str(pdf))
                except Exception as exc:
                    st.warning(f"{pdf.name}: {exc}")
                progress.progress(number / len(stored))
            st.success("Index rebuilt.")

    st.divider()

    # ==========================================
    # SEARCH SETTINGS
    # ==========================================

    st.subheader("Search settings")

    try:
        sources = list_sources()
    except Exception as exc:
        sources = []
        st.error(f"Vector store unavailable: {exc}")

    if not sources:
        st.info("No document indexed yet. Upload PDFs or rebuild the index.")

    selected_sources = st.multiselect(
        "Search in",
        sources,
        placeholder="All documents",
        help="Leave empty to search all documents.",
    )

    if len(selected_sources) == 1:
        source_filter = selected_sources[0]
    else:
        source_filter = selected_sources or None


# ==========================================
# CHAT INTERFACE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []


for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        show_sources(message.get("citations", []), message.get("sources", []))


question = st.chat_input("Ask about your documents...")


if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question,
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        try:
            with st.spinner("Searching and thinking..."):

                result = answer_question(
                    question,
                    source=source_filter,
                )

            st.markdown(result["answer"])
            show_sources(result["citations"], result["sources"])
            st.caption(f"{result['latency_s']} s")

            st.session_state.messages.append({
                "role": "assistant",
                "content": result["answer"],
                "sources": result["sources"],
                "citations": result["citations"],
            })

        except OllamaUnavailableError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Error: {exc}")
