"""A small neural network implemented and trained from scratch with NumPy.

No pretrained weights and no deep-learning framework: the forward pass,
backpropagation and the Adam optimiser are written out below. It is used as
one of the candidate classifiers, on top of TF-IDF features.

Architecture: input (TF-IDF, sparse) -> dense(hidden) -> ReLU -> dense(classes) -> softmax.
Loss: weighted cross-entropy (each document weighs 1, classes are balanced) + L2.
"""

from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=1, keepdims=True)


class NumpyMLPClassifier(BaseEstimator, ClassifierMixin):
    """One-hidden-layer perceptron trained by full-batch gradient descent (Adam)."""

    def __init__(
        self,
        hidden_units: int = 64,
        epochs: int = 300,
        learning_rate: float = 0.01,
        l2: float = 1e-4,
        class_weight: str | None = "balanced",
        random_state: int = 42,
    ):
        self.hidden_units = hidden_units
        self.epochs = epochs
        self.learning_rate = learning_rate
        self.l2 = l2
        self.class_weight = class_weight
        self.random_state = random_state

    # -- training ---------------------------------------------------------

    def _sample_weights(self, y_idx: np.ndarray, sample_weight) -> np.ndarray:
        w = np.ones(len(y_idx)) if sample_weight is None else np.asarray(sample_weight, dtype=float)
        if self.class_weight == "balanced":
            totals = np.bincount(y_idx, weights=w, minlength=len(self.classes_))
            factors = w.sum() / (len(self.classes_) * np.maximum(totals, 1e-12))
            w = w * factors[y_idx]
        return w / w.sum()

    def fit(self, X, y, sample_weight=None):
        rng = np.random.default_rng(self.random_state)
        self.classes_, y_idx = np.unique(np.asarray(y), return_inverse=True)
        n_features, n_classes = X.shape[1], len(self.classes_)
        weights = self._sample_weights(y_idx, sample_weight)
        targets = np.eye(n_classes)[y_idx]

        # He initialisation for the ReLU layer, small weights for the output layer.
        params = {
            "W1": rng.normal(0.0, np.sqrt(2.0 / n_features), (n_features, self.hidden_units)),
            "b1": np.zeros(self.hidden_units),
            "W2": rng.normal(0.0, np.sqrt(1.0 / self.hidden_units), (self.hidden_units, n_classes)),
            "b2": np.zeros(n_classes),
        }
        moment1 = {k: np.zeros_like(v) for k, v in params.items()}
        moment2 = {k: np.zeros_like(v) for k, v in params.items()}
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        self.loss_curve_: list[float] = []

        for step in range(1, self.epochs + 1):
            # Forward pass.
            pre_hidden = np.asarray(X @ params["W1"]) + params["b1"]
            hidden = np.maximum(pre_hidden, 0.0)
            probs = _softmax(hidden @ params["W2"] + params["b2"])

            data_loss = -np.sum(weights * np.log(probs[np.arange(len(y_idx)), y_idx] + 1e-12))
            reg_loss = 0.5 * self.l2 * (np.sum(params["W1"] ** 2) + np.sum(params["W2"] ** 2))
            self.loss_curve_.append(float(data_loss + reg_loss))

            # Backward pass (gradients of the weighted cross-entropy + L2).
            d_logits = (probs - targets) * weights[:, None]
            d_hidden = (d_logits @ params["W2"].T) * (pre_hidden > 0)
            grads = {
                "W2": hidden.T @ d_logits + self.l2 * params["W2"],
                "b2": d_logits.sum(axis=0),
                "W1": np.asarray(X.T @ d_hidden) + self.l2 * params["W1"],
                "b1": d_hidden.sum(axis=0),
            }

            # Adam update.
            for key, grad in grads.items():
                moment1[key] = beta1 * moment1[key] + (1 - beta1) * grad
                moment2[key] = beta2 * moment2[key] + (1 - beta2) * grad ** 2
                m_hat = moment1[key] / (1 - beta1 ** step)
                v_hat = moment2[key] / (1 - beta2 ** step)
                params[key] -= self.learning_rate * m_hat / (np.sqrt(v_hat) + eps)

        self.params_ = params
        return self

    # -- inference --------------------------------------------------------

    def predict_proba(self, X) -> np.ndarray:
        p = self.params_
        hidden = np.maximum(np.asarray(X @ p["W1"]) + p["b1"], 0.0)
        return _softmax(hidden @ p["W2"] + p["b2"])

    def predict(self, X) -> np.ndarray:
        return self.classes_[self.predict_proba(X).argmax(axis=1)]
