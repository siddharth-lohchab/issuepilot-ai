"""Issue category prediction.

Repository labels set by maintainers are trusted first. Otherwise the trained
model predicts bug / feature / question, and low confidence becomes "other".
"""

from functools import lru_cache

import joblib

from ..config import settings
from .text import clean_text

OTHER_THRESHOLD = 0.45
_DOC_WORDS = ("documentation", "docs")


@lru_cache
def load_model():
    """Return the trained pipeline, or None if `ml/train.py` has not been run."""
    if not settings.model_path.exists():
        return None
    return joblib.load(settings.model_path)


def classify(items: list[tuple[str, str, list[str]]]) -> list[tuple[str, float | None]]:
    """Classify (title, body, labels) tuples into (category, model confidence)."""
    results: list[tuple[str, float | None]] = []
    pending: list[int] = []
    for index, (_, _, labels) in enumerate(items):
        # The training data has no documentation class, so only a maintainer's label can assign it.
        is_docs = any(word in label.lower() for label in labels for word in _DOC_WORDS)
        results.append(("documentation", None) if is_docs else ("other", None))
        if not is_docs:
            pending.append(index)

    model = load_model()
    if model is None or not pending:
        return results

    probabilities = model.predict_proba([clean_text(items[i][0], items[i][1]) for i in pending])
    for index, row in zip(pending, probabilities):
        best = int(row.argmax())
        confidence = float(row[best])
        label = str(model.classes_[best]) if confidence >= OTHER_THRESHOLD else "other"
        results[index] = (label, round(confidence, 3))
    return results
