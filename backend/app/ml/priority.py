"""Transparent rule-based priority estimate.

There is no reliable, repository-independent ground truth for priority, so this
is deliberately a heuristic and not a trained model. Every point is explained.
"""

import re
from datetime import datetime

_CRITICAL = re.compile(r"\b(security|vulnerabilit\w+|cve-\d+|data loss|corrupt\w*)\b", re.I)
_SEVERE = re.compile(r"\b(crash\w*|segfault|regression|hangs?|freez\w+|deadlock|memory leak|broken|fails? to)\b", re.I)
_URGENT_LABEL = re.compile(r"(critical|blocker|urgent|\bp0\b|priority[:/ -]*(high|critical|0|1))", re.I)
_LOW_LABEL = re.compile(r"(priority[:/ -]*low|minor|trivial|\bp3\b|nice to have)", re.I)


def estimate_priority(
    title: str,
    body: str,
    labels: list[str],
    category: str,
    comments: int,
    reactions: int,
    created_at: datetime,
    updated_at: datetime,
) -> tuple[str, int, list[str]]:
    """Return (level, score, reasons)."""
    score = 0
    reasons: list[str] = []

    def add(points: int, why: str) -> None:
        nonlocal score
        score += points
        reasons.append(f"{points:+d} {why}")

    text = f"{title}\n{(body or '')[:3000]}"
    label_text = " | ".join(labels)
    if match := _CRITICAL.search(text):
        add(4, f"mentions '{match.group(0).lower()}'")
    if match := _SEVERE.search(text):
        add(2, f"mentions '{match.group(0).lower()}'")
    if _URGENT_LABEL.search(label_text):
        add(5, "maintainer label marks it urgent")
    if _LOW_LABEL.search(label_text):
        add(-3, "maintainer label marks it low priority")
    if category == "bug":
        add(2, "classified as a bug")
    if comments >= 10:
        add(2, f"{comments} comments")
    elif comments >= 4:
        add(1, f"{comments} comments")
    if reactions >= 10:
        add(2, f"{reactions} reactions")
    elif reactions >= 3:
        add(1, f"{reactions} reactions")
    if (updated_at - created_at).days > 180 and comments >= 4:
        add(1, "discussion has continued for over six months")

    level = "critical" if score >= 8 else "high" if score >= 5 else "medium" if score >= 2 else "low"
    return level, score, reasons
