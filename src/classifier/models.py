"""Candidate classification models compared during training."""

from __future__ import annotations

import hashlib
from collections.abc import Callable

import numpy as np
import ollama
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from src.classifier.neural import NumpyMLPClassifier
from src.documind.config import settings
from src.vector_store import call_ollama

_EMBEDDING_CACHE: dict[str, list[float]] = {}


class OllamaEmbedder(BaseEstimator, TransformerMixin):
    """Turn texts into nomic-embed-text vectors (cached by content hash).

    Reuses the embedding model already used by the RAG pipeline, so this
    alternative adds no new dependency or model download.
    """

    def __init__(self, model: str | None = None):
        self.model = model

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        model = self.model or settings.embed_model
        texts = list(X)
        keys = [hashlib.sha1(f"{model}:{t}".encode()).hexdigest() for t in texts]
        missing = [(k, t) for k, t in zip(keys, texts, strict=True) if k not in _EMBEDDING_CACHE]

        for start in range(0, len(missing), 32):
            batch = missing[start:start + 32]
            response = call_ollama(ollama.embed, model=model, input=[t for _, t in batch])
            for (key, _), vector in zip(batch, response["embeddings"], strict=True):
                _EMBEDDING_CACHE[key] = vector

        return np.array([_EMBEDDING_CACHE[k] for k in keys])


def _tfidf() -> TfidfVectorizer:
    return TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2),
        max_features=20000,
        sublinear_tf=True,
        min_df=1,
    )


def make_dummy() -> Pipeline:
    return Pipeline([("tfidf", _tfidf()), ("classifier", DummyClassifier(strategy="prior"))])


def make_tfidf_logreg() -> Pipeline:
    return Pipeline([
        ("tfidf", _tfidf()),
        ("classifier", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42)),
    ])


def make_tfidf_linearsvc() -> Pipeline:
    return Pipeline([
        ("tfidf", _tfidf()),
        ("classifier", LinearSVC(class_weight="balanced", random_state=42)),
    ])


def make_tfidf_nb() -> Pipeline:
    return Pipeline([("tfidf", _tfidf()), ("classifier", ComplementNB(alpha=0.3))])


def make_tfidf_mlp() -> Pipeline:
    return Pipeline([("tfidf", _tfidf()), ("classifier", NumpyMLPClassifier())])


def make_embed_logreg() -> Pipeline:
    # C=100 (weak regularisation): with the default C=1 the probabilities stayed close to
    # uniform (median 0.22 for 5 classes), so almost every upload fell under the
    # "uncertain" threshold. Chosen by grouped cross-validation on the development set
    # (macro-F1 0.64 -> 0.75); the held-out test set was not used for this choice.
    return Pipeline([
        ("embed", OllamaEmbedder()),
        ("classifier", LogisticRegression(C=100, max_iter=5000, class_weight="balanced", random_state=42)),
    ])


# Order = preference when scores tie (simplest, cheapest model first).
CANDIDATES: dict[str, tuple[str, Callable[[], Pipeline]]] = {
    "dummy": ("Baseline: class prior (no learning)", make_dummy),
    "tfidf_logreg": ("TF-IDF + Logistic Regression", make_tfidf_logreg),
    "tfidf_nb": ("TF-IDF + Complement Naive Bayes", make_tfidf_nb),
    "tfidf_linearsvc": ("TF-IDF + Linear SVM", make_tfidf_linearsvc),
    "embed_logreg": ("nomic-embed-text embeddings + Logistic Regression", make_embed_logreg),
    # Most parameters (~1.3 M for ~30 segments): last, so it only wins with a strictly better score.
    "tfidf_mlp": ("TF-IDF + neural network (NumPy, trained from scratch)", make_tfidf_mlp),
}
NEEDS_OLLAMA = {"embed_logreg"}


def predict_scores(model: Pipeline, texts) -> np.ndarray:
    """Class probabilities, or a softmax of decision scores for models without them."""
    if hasattr(model, "predict_proba"):
        try:
            return model.predict_proba(texts)
        except AttributeError:
            pass
    scores = model.decision_function(texts)
    if scores.ndim == 1:  # binary case
        scores = np.column_stack([-scores, scores])
    exp = np.exp(scores - scores.max(axis=1, keepdims=True))
    return exp / exp.sum(axis=1, keepdims=True)
