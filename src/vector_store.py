"""Embedding generation and ChromaDB storage / retrieval."""

from __future__ import annotations

import chromadb
import ollama

from src.documind.config import settings

# Kept as module attributes for backward compatibility (evaluation snapshot, scripts).
DB_PATH = settings.chroma_path
EMBED_MODEL = settings.embed_model
COLLECTION_NAME = settings.collection

QUERY_PREFIX = "search_query: "
DOCUMENT_PREFIX = "search_document: "


class OllamaUnavailableError(RuntimeError):
    """Raised when the local Ollama server or a model cannot be used."""


def call_ollama(function, *args, **kwargs):
    """Call an ollama client function and turn failures into clear messages."""
    try:
        return function(*args, **kwargs)
    except ConnectionError as exc:
        raise OllamaUnavailableError(
            "Ollama is not reachable. Start it with `ollama serve` "
            "(or check OLLAMA_HOST)."
        ) from exc
    except ollama.ResponseError as exc:
        if exc.status_code == 404:
            model = kwargs.get("model", "the model")
            raise OllamaUnavailableError(
                f"Model '{model}' is not installed. Run: ollama pull {model}"
            ) from exc
        raise


def get_collection():
    """Open or create the persistent ChromaDB collection."""
    client = chromadb.PersistentClient(path=str(settings.chroma_path))
    return client.get_or_create_collection(
        name=settings.collection,
        metadata={"hnsw:space": settings.distance},
    )


def embed_texts(texts: list[str], kind: str = "document") -> list[list[float]]:
    """Generate local embeddings using Ollama.

    ``kind`` is "document" for indexed chunks and "query" for questions.
    """
    if not texts:
        return []

    if settings.embed_prefixes:
        prefix = QUERY_PREFIX if kind == "query" else DOCUMENT_PREFIX
        texts = [prefix + text for text in texts]

    response = call_ollama(ollama.embed, model=settings.embed_model, input=texts)
    return response["embeddings"]


def list_sources() -> list[str]:
    """Return the unique filenames currently indexed."""
    collection = get_collection()

    data = collection.get(include=["metadatas"])

    return sorted({
        metadata["source"]
        for metadata in data["metadatas"]
        if metadata and metadata.get("source")
    })


def store_chunks(chunks: list[dict]) -> int:
    """Replace previously indexed chunks for each source."""
    if not chunks:
        return 0

    collection = get_collection()
    texts = [item["text"] for item in chunks]
    embeddings = embed_texts(texts, kind="document")

    ids = [
        f"{item['source']}-page{item['page']}-chunk{item['chunk_index']}"
        for item in chunks
    ]

    metadatas = [
        {
            "source": item["source"],
            "page": item["page"],
            "chunk_index": item["chunk_index"],
            "category": item.get("category") or "unclassified",
        }
        for item in chunks
    ]

    # Remove old chunks only after embeddings have been generated.
    sources = {item["source"] for item in chunks}
    for source in sources:
        collection.delete(where={"source": source})

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    return len(chunks)


def diversify(passages: list[dict], k: int, max_per_source: int) -> list[dict]:
    """Keep the best k passages with at most ``max_per_source`` per document.

    Passages must be sorted by relevance. If the cap leaves fewer than k
    passages (e.g. a single document is indexed), the best remaining ones
    fill the gap, so the cap never reduces the context size.
    """
    if max_per_source <= 0:
        return passages[:k]

    selected: list[dict] = []
    overflow: list[dict] = []
    per_source: dict[str, int] = {}
    for passage in passages:
        count = per_source.get(passage["source"], 0)
        if count < max_per_source:
            selected.append(passage)
            per_source[passage["source"]] = count + 1
        else:
            overflow.append(passage)
        if len(selected) == k:
            return selected

    return (selected + overflow)[:k]


def build_where(
    source: str | list[str] | None = None,
    categories: list[str] | None = None,
) -> dict | None:
    """Chroma metadata filter for the selected documents and categories."""
    clauses: list[dict] = []
    if isinstance(source, str):
        clauses.append({"source": source})
    elif source:
        clauses.append({"source": {"$in": list(source)}})
    if categories:
        clauses.append({"category": {"$in": list(categories)}})
    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}


def delete_source(source: str) -> None:
    """Remove every chunk of one document from the index."""
    get_collection().delete(where={"source": source})


def set_category(source: str, category: str) -> int:
    """Update the category stored on every chunk of one document."""
    collection = get_collection()
    data = collection.get(where={"source": source}, include=["metadatas"])
    if not data["ids"]:
        return 0
    metadatas = [{**meta, "category": category} for meta in data["metadatas"]]
    collection.update(ids=data["ids"], metadatas=metadatas)
    return len(data["ids"])


def search_chunks(
    question: str,
    n_results: int | None = None,
    source: str | list[str] | None = None,
    categories: list[str] | None = None,
) -> list[dict]:
    """Retrieve relevant passages, optionally restricted to documents/categories."""
    collection = get_collection()

    if collection.count() == 0:
        return []

    k = n_results or settings.top_k
    embedding = embed_texts([question], kind="query")[0]

    query_args = {
        "query_embeddings": [embedding],
        "n_results": max(k, settings.candidates),
        "include": ["documents", "metadatas", "distances"],
    }

    where = build_where(source, categories)
    if where:
        query_args["where"] = where

    results = collection.query(**query_args)

    passages = []

    for i, text in enumerate(results["documents"][0]):
        metadata = results["metadatas"][0][i]
        passages.append({
            "text": text,
            "source": metadata["source"],
            "page": metadata["page"],
            "distance": results["distances"][0][i],
        })

    # Restricting to one document makes the per-source cap meaningless.
    cap = 0 if isinstance(source, str) else settings.max_per_source
    return diversify(passages, k, cap)
