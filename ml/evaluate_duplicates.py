"""Evaluate duplicate ranking on independently labelled issue pairs.

CSV columns: left_title, left_body, right_title, right_body, is_duplicate (0 or 1).
Use repository-disjoint validation data when choosing a threshold.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_fscore_support

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.ml.similarity import Index  # noqa: E402


def evaluate(path: Path, threshold: float) -> dict:
    frame = pd.read_csv(path).fillna("")
    columns = {"left_title", "left_body", "right_title", "right_body", "is_duplicate"}
    if not columns.issubset(frame.columns):
        raise ValueError(f"Missing columns: {sorted(columns - set(frame.columns))}")
    labels = frame.is_duplicate.astype(int)
    if frame.empty or set(labels.unique()) != {0, 1}:
        raise ValueError("Provide labelled positive and negative pairs")
    documents = list(dict.fromkeys(
        list(zip(frame.left_title, frame.left_body)) +
        list(zip(frame.right_title, frame.right_body))
    ))
    positions = {doc: i for i, doc in enumerate(documents)}
    index = Index(documents)
    scores = [
        float(index.scores(title, body)[positions[(right_title, right_body)]])
        for title, body, right_title, right_body in zip(
            frame.left_title, frame.left_body, frame.right_title, frame.right_body
        )
    ]
    predicted = [int(score >= threshold) for score in scores]
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predicted, average="binary", zero_division=0
    )
    return {"pairs": len(frame), "threshold": threshold, "precision": precision,
            "recall": recall, "f1": f1, "average_precision": average_precision_score(labels, scores)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    parser.add_argument("--threshold", type=float, default=0.35)
    args = parser.parse_args()
    if not 0 <= args.threshold <= 1:
        parser.error("threshold must be between 0 and 1")
    print(json.dumps(evaluate(args.csv, args.threshold), indent=2))
