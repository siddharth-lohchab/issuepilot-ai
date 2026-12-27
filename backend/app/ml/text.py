"""Text cleaning shared by training and inference, so both see identical input."""

import re

_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_FENCE = re.compile(r"```.*?```", re.DOTALL)
_URL = re.compile(r"https?://\S+")
_TAG = re.compile(r"<[^>\n]{1,200}>")
_SPACE = re.compile(r"\s+")

MAX_CHARS = 4000


def clean_text(title: str | None, body: str | None) -> str:
    """Join title and body, dropping template comments, code blocks, URLs and HTML."""
    body = _COMMENT.sub(" ", body or "")
    body = _FENCE.sub(" codeblock ", body)
    body = _URL.sub(" url ", body)
    body = _TAG.sub(" ", body)
    # The title is the most informative part, so it is repeated to weigh more.
    title = title or ""
    return _SPACE.sub(" ", f"{title} {title} {body}").strip().lower()[:MAX_CHARS]
