"""Vector similarity between issues, used for duplicate detection and retrieval.

Two backends:
* tfidf (default): lexical similarity, fitted per repository, no downloads.
* sentence-transformers: semantic embeddings (pip install -r requirements-semantic.txt).
"""

from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from ..config import settings
from .text import clean_text


@lru_cache
def _sentence_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model)


def backend_name() -> str:
    return settings.embedding_backend


class Index:
    """An in-memory similarity index over one repository's issues."""

    def __init__(self, documents: list[tuple[str, str]]):
        texts = [clean_text(title, body) for title, body in documents]
        if settings.embedding_backend == "sentence-transformers":
            self._vectorizer = None
            self.matrix = _sentence_model().encode(texts, normalize_embeddings=True)
        else:
            self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
            try:
                self.matrix = self._vectorizer.fit_transform(texts)
            except ValueError as error:
                if "empty vocabulary" not in str(error):
                    raise
                self._vectorizer = TfidfVectorizer()
                self.matrix = self._vectorizer.fit_transform(["placeholder"] * max(1, len(texts)))[:len(texts)] * 0

    def _encode(self, text: str):
        if self._vectorizer is None:
            return _sentence_model().encode([text], normalize_embeddings=True)
        return self._vectorizer.transform([text])

    def scores(self, title: str, body: str = "") -> np.ndarray:
        """Cosine similarity of a query to every indexed document."""
        product = self.matrix @ self._encode(clean_text(title, body)).T
        return np.asarray(product.toarray() if hasattr(product, "toarray") else product).ravel()

    def pairs(self, threshold: float, limit: int) -> list[tuple[int, int, float]]:
        """Most similar document pairs at or above the threshold."""
        found: list[tuple[int, int, float]] = []
        total = self.matrix.shape[0]
        for start in range(0, total, 500):  # batches keep memory bounded
            product = self.matrix[start : start + 500] @ self.matrix.T
            block = product.toarray() if hasattr(product, "toarray") else np.asarray(product)
            for row, col in zip(*np.nonzero(block >= threshold)):
                first, second = start + int(row), int(col)
                if first < second:
                    found.append((first, second, float(block[row, col])))
        return sorted(found, key=lambda item: -item[2])[:limit]

@lru_cache(maxsize=16)
def _cached_index(backend: str, documents: tuple[tuple[str, str], ...]) -> Index:
    return Index(list(documents))


def cached_index(documents: list[tuple[str, str]]) -> Index:
    return _cached_index(backend_name(), tuple(documents))
