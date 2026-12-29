"""Import a repository: fetch issues, run the models, store the results."""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import Issue, Repository
from ..ml.classifier import classify
from ..ml.priority import estimate_priority
from ..config import settings
from .github import GitHubClient, parse_repo_url, parse_time


def sync_repository(session: Session, client: GitHubClient, url: str) -> Repository:
    info = client.repository(parse_repo_url(url))
    full_name = info["full_name"]
    raw, truncated = client.issues(full_name, settings.max_issues_per_repo)

    repo = session.scalar(select(Repository).where(func.lower(Repository.full_name) == full_name.lower()))
    if repo is None:
        repo = Repository(full_name=full_name)
        session.add(repo)
    repo.description = info.get("description") or ""
    repo.truncated = truncated
    repo.last_synced_at = datetime.now(timezone.utc).replace(tzinfo=None)
    session.flush()

    existing = {i.number: i for i in session.scalars(select(Issue).where(Issue.repository_id == repo.id))}
    label_sets = [[label["name"] for label in item.get("labels", [])] for item in raw]
    # Preserve history while exposing only the latest import snapshot.
    for issue in existing.values():
        issue.in_snapshot = False
    categories = classify([(i["title"], i.get("body") or "", labels) for i, labels in zip(raw, label_sets)])

    for item, labels, (category, confidence) in zip(raw, label_sets, categories):
        issue = existing.get(item["number"])
        if issue is None:
            issue = Issue(repository_id=repo.id, number=item["number"])
            session.add(issue)
        updated_at = parse_time(item["updated_at"])
        if issue.updated_at != updated_at:
            issue.discussion = None
        issue.in_snapshot = True
        issue.title = item["title"]
        issue.body = (item.get("body") or "")[:20000]
        issue.state = item["state"]
        issue.state_reason = item.get("state_reason") or ""
        issue.labels = labels
        issue.comments_count = item.get("comments", 0)
        issue.reactions = item.get("reactions", {}).get("total_count", 0)
        issue.created_at = parse_time(item["created_at"])
        issue.updated_at = updated_at
        issue.closed_at = parse_time(item.get("closed_at"))
        issue.html_url = item["html_url"]
        issue.category, issue.category_confidence = category, confidence
        issue.priority, issue.priority_score, issue.priority_reasons = estimate_priority(
            issue.title, issue.body, labels, category, issue.comments_count,
            issue.reactions, issue.created_at, issue.updated_at,
        )

    session.commit()
    return repo
