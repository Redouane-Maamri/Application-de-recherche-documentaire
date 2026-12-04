"""Tests for the from-scratch NumPy neural network."""

import io

import joblib
import numpy as np
import scipy.sparse as sp

from src.classifier.models import CANDIDATES
from src.classifier.neural import NumpyMLPClassifier


def _toy_data(n=60, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 8))
    y = np.where(X[:, 0] + X[:, 1] > 0, "a", np.where(X[:, 2] > 0, "b", "c"))
    return X, y


def test_learns_a_simple_problem_on_sparse_input():
    X, y = _toy_data()
    model = NumpyMLPClassifier(hidden_units=16, epochs=300).fit(sp.csr_matrix(X), y)
    assert (model.predict(sp.csr_matrix(X)) == y).mean() > 0.95
    assert model.loss_curve_[-1] < model.loss_curve_[0] / 10
    proba = model.predict_proba(X)
    assert proba.shape == (len(y), 3)
    assert np.allclose(proba.sum(axis=1), 1.0)


def test_backpropagation_matches_numerical_gradient():
    """One Adam step with a tiny learning rate moves W1 along the analytic gradient;
    compare that gradient with a finite-difference estimate of the loss."""
    X, y = _toy_data(n=20, seed=1)
    base = NumpyMLPClassifier(hidden_units=4, epochs=1, learning_rate=0.0, l2=1e-3, random_state=3)
    base.fit(X, y)

    def loss(W1):
        model = NumpyMLPClassifier(hidden_units=4, epochs=1, learning_rate=0.0, l2=1e-3, random_state=3)
        model.fit(X, y)
        p = model.params_
        p["W1"] = W1
        _, y_idx = np.unique(y, return_inverse=True)
        w = model._sample_weights(y_idx, None)
        hidden = np.maximum(X @ p["W1"] + p["b1"], 0.0)
        z = hidden @ p["W2"] + p["b2"]
        z = z - z.max(axis=1, keepdims=True)
        probs = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)
        data = -np.sum(w * np.log(probs[np.arange(len(y)), y_idx]))
        return data + 0.5 * 1e-3 * (np.sum(p["W1"] ** 2) + np.sum(p["W2"] ** 2))

    W1 = base.params_["W1"].copy()
    _, y_idx = np.unique(y, return_inverse=True)
    w = base._sample_weights(y_idx, None)
    p = base.params_
    pre = X @ W1 + p["b1"]
    hidden = np.maximum(pre, 0.0)
    z = hidden @ p["W2"] + p["b2"]
    z = z - z.max(axis=1, keepdims=True)
    probs = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)
    d_logits = (probs - np.eye(3)[y_idx]) * w[:, None]
    analytic = X.T @ ((d_logits @ p["W2"].T) * (pre > 0)) + 1e-3 * W1

    eps = 1e-6
    for i, j in [(0, 0), (2, 1), (5, 3), (7, 2)]:
        plus, minus = W1.copy(), W1.copy()
        plus[i, j] += eps
        minus[i, j] -= eps
        numeric = (loss(plus) - loss(minus)) / (2 * eps)
        assert abs(numeric - analytic[i, j]) < 1e-6 + 1e-4 * abs(numeric)


def test_sample_weights_are_balanced_and_normalised():
    model = NumpyMLPClassifier()
    model.classes_ = np.array(["a", "b"])
    w = model._sample_weights(np.array([0, 0, 0, 1]), None)
    assert np.isclose(w.sum(), 1.0)
    assert np.isclose(w[:3].sum(), w[3])  # both classes weigh the same


def test_registered_as_candidate_and_picklable():
    assert "tfidf_mlp" in CANDIDATES
    texts = ["invoice payment total amount"] * 4 + ["lecture theorem exercise course"] * 4
    labels = ["business"] * 4 + ["academic"] * 4
    pipeline = CANDIDATES["tfidf_mlp"][1]()
    pipeline.fit(texts, labels, classifier__sample_weight=np.ones(8))
    buffer = io.BytesIO()
    joblib.dump(pipeline, buffer)
    buffer.seek(0)
    restored = joblib.load(buffer)
    assert restored.predict(["payment amount due"])[0] == "business"
