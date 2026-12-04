"""Classifier page: how the document-type model performs, and how to improve it."""

from __future__ import annotations

import tempfile
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.classifier import dataset as ds
from src.classifier import train as trainer
from src.classifier.add_document import add_document
from src.pipeline import rebuild_index
from ui.components import CLASSIFIER_METRICS, load_json, ollama_status, page_header

SHORT_NAMES = {
    "dummy": "Baseline", "tfidf_logreg": "TF-IDF + LogReg", "tfidf_nb": "TF-IDF + NB",
    "tfidf_linearsvc": "TF-IDF + SVM", "embed_logreg": "Embeddings + LogReg",
}

page_header("Document classifier",
            "Predicts the type of each uploaded PDF. Evaluated without leakage, compared to a baseline.")

metrics = load_json(CLASSIFIER_METRICS)
if not metrics or "comparison" not in metrics:
    st.warning("No evaluation found. Train the classifier below.")
else:
    cv = metrics["cross_validation"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Selected model", SHORT_NAMES.get(metrics["selected_model"], metrics["selected_model"]),
              border=True,
              help=metrics["selected_label"])
    c2.metric("Macro-F1", f"{cv['macro_f1']:.2f}", border=True, help=metrics["evaluation_scheme"])
    c3.metric("Training documents", metrics["documents"], border=True)
    c4.metric("Uncertainty threshold", f"{metrics['uncertainty_threshold']:.2f}", border=True,
              help="Below this confidence, the document is labelled 'uncertain'.")

    if metrics["documents"] < trainer.HOLDOUT_MIN_DOCS:
        st.warning(
            f"Only {metrics['documents']} training documents: scores have a high variance and no "
            f"held-out test set can be kept. Add at least {trainer.HOLDOUT_MIN_DOCS} documents "
            "(15–25 per class) for a reliable evaluation.", icon=":material/science:")

    left, right = st.columns(2)
    with left:
        st.markdown("**Model comparison** · macro-F1, out-of-fold")
        rows = [{"model": SHORT_NAMES.get(name, name), "macro_f1": r["macro_f1"],
                 "selected": name == metrics["selected_model"]}
                for name, r in metrics["comparison"].items() if "error" not in r]
        comparison = pd.DataFrame(rows)
        chart = (
            alt.Chart(comparison).mark_bar(cornerRadiusEnd=4)
            .encode(x=alt.X("macro_f1:Q", scale=alt.Scale(domain=[0, 1]), title=None),
                    y=alt.Y("model:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)),
                    color=alt.condition("datum.selected", alt.value("#4F46E5"), alt.value("#C7CBE0")),
                    tooltip=["model", alt.Tooltip("macro_f1:Q", format=".2f")])
            .properties(height=200)
        )
        st.altair_chart(chart, width="stretch")

    with right:
        st.markdown("**Confusion matrix** · rows = true class")
        labels = cv["labels"]
        cells = [{"true": t, "predicted": p, "count": cv["confusion_matrix"][i][j]}
                 for i, t in enumerate(labels) for j, p in enumerate(labels)]
        base = alt.Chart(pd.DataFrame(cells)).encode(
            x=alt.X("predicted:N", title="predicted", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("true:N", title=None))
        heat = base.mark_rect().encode(color=alt.Color("count:Q", scale=alt.Scale(scheme="purples"),
                                                       legend=None))
        text = base.mark_text(fontSize=14).encode(text="count:Q")
        st.altair_chart((heat + text).properties(height=200), width="stretch")

    per_class = pd.DataFrame(cv["per_class"]).T.rename_axis("class").reset_index()
    st.dataframe(per_class, hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="%.2f")
                                for c in ("precision", "recall", "f1")})

    if metrics.get("external_check"):
        with st.expander("External check on the independent sample corpus"):
            st.dataframe(pd.DataFrame(metrics["external_check"]), hide_index=True, width="stretch")
    if cv.get("misclassified"):
        with st.expander(f"Misclassified training documents ({len(cv['misclassified'])})"):
            st.dataframe(pd.DataFrame(cv["misclassified"]), hide_index=True, width="stretch")

st.divider()
st.subheader("Training data")

# Read the manifest only (instant). The full validation reads the text of every PDF,
# which takes tens of seconds on the whole set: it runs when the model is retrained.
manifest = pd.read_csv(ds.LABELS_FILE, dtype=str).fillna("") if ds.LABELS_FILE.exists() else pd.DataFrame()
if not manifest.empty:
    for column in ("language", "source_url", "license"):
        if column not in manifest:
            manifest[column] = ""
    counts = manifest["category"].value_counts()
    st.caption(f"{len(manifest)} labelled documents · "
               + " · ".join(f"{cls}: {n}" for cls, n in counts.sort_index().items()))
    st.dataframe(manifest[["filename", "category", "language", "license", "source_url"]],
                 hide_index=True, width="stretch",
                 column_config={"source_url": st.column_config.LinkColumn("source")})
    undocumented = manifest[(manifest["source_url"] == "") | (manifest["license"] == "")]["filename"]
    if len(undocumented):
        with st.expander(f"{len(undocumented)} document(s) without a documented source or licence"):
            for name in undocumented:
                st.caption(name)

with st.expander("Add a labelled training document", icon=":material/add:"):
    st.caption("⚠️ Training documents are versioned in Git: add only public documents whose licence "
               "allows it — never personal files.")
    with st.form("add-training-doc", clear_on_submit=True):
        upload = st.file_uploader("PDF", type="pdf")
        a, b = st.columns(2)
        category = a.selectbox("Category", ds.VALID_CATEGORIES, format_func=str.title)
        language = b.selectbox("Language", ["en", "fr", "other"])
        source_url = st.text_input("Source URL")
        license_name = st.text_input("Licence", placeholder="e.g. CC BY 4.0, public domain")
        if st.form_submit_button("Add to training set", type="primary"):
            if upload is None:
                st.error("Choose a PDF first.")
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / Path(upload.name).name
                    path.write_bytes(upload.getvalue())
                    try:
                        add_document(path, category, language, source_url, license_name)
                        st.success(f"Added {path.name}. Retrain to use it.")
                    except ValueError as exc:
                        st.error(str(exc))

use_embeddings = ollama_status()["ok"]
if st.button("Retrain and compare models", type="primary", icon=":material/model_training:"):
    with st.spinner("Comparing models with document-grouped cross-validation…"):
        code = trainer.main([] if use_embeddings else ["--no-embeddings"])
    if code == 0:
        st.success("Training finished. See the updated report above.")
        st.rerun()
    else:
        _, report = ds.build_dataset()
        st.error("Training failed. " + (" ".join(report.errors) or "See the terminal output."))
if not use_embeddings:
    st.caption("Ollama is offline: the embedding model will be skipped.")

st.divider()
st.subheader("Maintenance")
st.caption("Re-index every PDF in the documents folder (needed after changing the embedding settings). "
           "Types chosen by the user are kept.")
if st.button("Rebuild index", icon=":material/sync:"):
    bar = st.progress(0.0)
    summary = rebuild_index(progress=lambda value, name: bar.progress(value, text=name))
    st.success(f"{summary['indexed']} document(s) re-indexed.")
    for name, error in summary["failed"].items():
        st.warning(f"{name}: {error}")
