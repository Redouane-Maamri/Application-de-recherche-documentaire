"""Shared interface helpers: status, badges, formatting."""

from __future__ import annotations

import json
from pathlib import Path

import ollama
import streamlit as st

from src.documind.config import PROJECT_ROOT, settings

CATEGORY_COLORS = {
    "academic": "blue",
    "technical": "green",
    "business": "orange",
    "administrative": "violet",
    "legal": "red",
    "uncertain": "gray",
    "unclassified": "gray",
}
CATEGORY_ICONS = {
    "academic": ":material/school:",
    "technical": ":material/build:",
    "business": ":material/trending_up:",
    "administrative": ":material/description:",
    "legal": ":material/gavel:",
    "uncertain": ":material/help:",
    "unclassified": ":material/remove:",
}
CATEGORY_HEX = {
    "academic": "#2563EB", "technical": "#059669", "business": "#D97706",
    "administrative": "#7C3AED", "legal": "#DC2626", "uncertain": "#9CA3AF",
    "unclassified": "#D1D5DB",
}
CATEGORY_LABELS = {
    "academic": "Academic",
    "technical": "Technical",
    "business": "Business",
    "administrative": "Administrative",
    "legal": "Legal",
    "uncertain": "Uncategorized",
    "unclassified": "Uncategorized",
}
SAMPLE_DIR = PROJECT_ROOT / "data/sample"
RESULTS_DIR = PROJECT_ROOT / "results/eval"
CLASSIFIER_METRICS = PROJECT_ROOT / "models/classifier_metrics.json"

CSS = """
<style>
.block-container {padding-top: 2.2rem; max-width: 1180px;}
.dm-hero h1 {font-size: 1.9rem; margin-bottom: 0.1rem;}
.dm-hero p {color: #6B7280; margin-top: 0; font-size: 0.98rem;}
.dm-muted {color: #6B7280; font-size: 0.86rem;}
.dm-empty {border: 1px dashed #C7CBE0; border-radius: 14px; padding: 1.6rem 1.8rem;
           background: #F8F9FD;}
[data-testid="stMetricValue"] {font-size: 1.6rem;}
[data-testid="stChatMessage"] {border-radius: 14px;}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="dm-hero"><h1>{title}</h1><p>{subtitle}</p></div>',
                unsafe_allow_html=True)


def category_label(category: str) -> str:
    return CATEGORY_LABELS.get(category, category.title())


def category_badge(category: str) -> None:
    st.badge(category_label(category), icon=CATEGORY_ICONS.get(category),
             color=CATEGORY_COLORS.get(category, "gray"))  # type: ignore[arg-type]


def show_classification(result: dict) -> None:
    """Explain the classifier's decision for one uploaded document: type, confidence, all scores."""
    scores: dict = result.get("scores") or {}
    if not scores:
        st.caption("The document type could not be predicted for this file; you can choose it below.")
        return
    best, confidence = result.get("best_guess", result["category"]), float(result["confidence"])
    threshold = float(result.get("threshold") or 0.0)
    if result["category"] in CATEGORY_ICONS and result["category"] not in ("uncertain", "unclassified"):
        st.markdown(f"Predicted type: **{category_label(best)}** · confidence **{confidence:.0%}**")
    else:
        st.markdown(f"Not sure enough: best guess **{category_label(best)}** ({confidence:.0%}), below the "
                    f"{threshold:.0%} confidence needed. You can set the type in the list below.")
    for category, score in scores.items():
        st.progress(min(max(float(score), 0.0), 1.0), text=f"{category_label(category)} · {float(score):.0%}")
    st.caption(f"Model: {result.get('model') or 'unknown'} · trained on the documents in data/training "
               "(see the /classifier page).")


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


@st.cache_data(ttl=15, show_spinner=False)
def ollama_status() -> dict:
    """Check that Ollama answers and that both models are installed."""
    try:
        installed = {m.model for m in ollama.list().models}
    except Exception:
        return {"ok": False, "message": "Ollama is not reachable", "missing": []}

    def present(name: str) -> bool:
        return (name if ":" in name else f"{name}:latest") in installed

    missing = [m for m in (settings.chat_model, settings.embed_model) if not present(m)]
    if missing:
        return {"ok": False, "message": "Model(s) missing: " + ", ".join(missing), "missing": missing}
    return {"ok": True, "message": "Ollama ready", "missing": []}


def sidebar_status() -> None:
    with st.sidebar:
        st.markdown("### 📚 DocuMind")
        st.caption("Ask questions about your PDFs. Your files stay on this computer.")
    if not ollama_status()["ok"]:
        st.warning("The AI assistant is not available right now. Please start Ollama, then reload "
                   "the page.", icon=":material/power_off:")


def load_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
