"""Sparse TF-IDF features and regularized binary logistic regression."""

from array import array
from collections import Counter
from math import log, sqrt
import re

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import csr_matrix
from scipy.special import expit

TFIDF_OPTIONS = {"ngram_range": (1, 2), "max_features": 50_000, "smooth_idf": True, "norm": "l2"}
CLASSIFIER_OPTIONS = {"C": 1.0, "class_weight": "balanced", "solver": "L-BFGS-B", "max_iter": 1000}
WORD = re.compile(r"(?u)\b\w\w+\b")


def term_counts(text: str) -> Counter[str]:
    words = WORD.findall(text.lower())
    counts = Counter(words)
    counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
    return counts


class TfidfEncoder:
    def __init__(self, documents: list[str]) -> None:
        frequency: Counter[str] = Counter()
        document_frequency: Counter[str] = Counter()
        for text in documents:
            counts = term_counts(text)
            frequency.update(counts)
            document_frequency.update(counts.keys())
        # Resolve frequency ties alphabetically for repeatable feature selection.
        terms = sorted(frequency, key=lambda term: (-frequency[term], term))[:TFIDF_OPTIONS["max_features"]]
        if not terms:
            raise ValueError("Training data contains no usable words.")
        self.vocabulary = {term: index for index, term in enumerate(terms)}
        self.idf = [1 + log((1 + len(documents)) / (1 + document_frequency[term])) for term in terms]

    def transform(self, documents: list[str]) -> csr_matrix:
        values, columns, offsets = array("d"), array("i"), array("i", [0])
        for text in documents:
            weights = [
                (column, count * self.idf[column])
                for term, count in term_counts(text).items()
                if (column := self.vocabulary.get(term)) is not None
            ]
            if weights:
                norm = sqrt(sum(weight**2 for _, weight in weights))
                values.extend(weight / norm for _, weight in weights)
                columns.extend(column for column, _ in weights)
            offsets.append(len(columns))
        return csr_matrix((values, columns, offsets), shape=(len(documents), len(self.vocabulary)))


class BaselineModel:
    def fit(self, documents: list[str], labels: list[int]) -> None:
        if set(labels) != {0, 1}:
            raise ValueError("Training data must contain both legitimate and phishing emails.")
        self.encoder = TfidfEncoder(documents)
        features = self.encoder.transform(documents)
        targets = np.asarray(labels)
        sample_weights = (len(labels) / (2 * np.bincount(targets)))[targets]
        transpose = features.T
        inverse_c = 1 / CLASSIFIER_OPTIONS["C"]

        def loss_and_gradient(parameters):
            coefficients, intercept = parameters[:-1], parameters[-1]
            logits = features @ coefficients + intercept
            # Stable binary log loss; the intercept is excluded from L2 regularization.
            losses = np.logaddexp(0, np.where(targets == 1, -logits, logits))
            loss = sample_weights @ losses + 0.5 * inverse_c * (coefficients @ coefficients)
            errors = sample_weights * (expit(logits) - targets)
            gradient = np.append(transpose @ errors + inverse_c * coefficients, errors.sum())
            return loss, gradient

        result = minimize(loss_and_gradient, np.zeros(features.shape[1] + 1), jac=True,
                          method=CLASSIFIER_OPTIONS["solver"],
                          options={"maxiter": CLASSIFIER_OPTIONS["max_iter"]})
        if not result.success:
            raise ValueError(f"Logistic regression did not converge: {result.message}")
        self.coefficients, self.intercept = result.x[:-1], result.x[-1]

    def predict(self, documents: list[str]) -> list[int]:
        logits = self.encoder.transform(documents) @ self.coefficients + self.intercept
        return (logits >= 0).astype(int).tolist()
