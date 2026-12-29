"""REST API."""

import json
import secrets
from collections import Counter
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import ImportJob, Issue, Repository, get_session
from ..ml.classifier import load_model
from ..ml.similarity import cached_index as Index, backend_name
from ..services.assistant import answer
from ..services.github import GitHubClient
from ..services.sync import sync_repository
from ..services.import_jobs import new_job, run_import

router = APIRouter(prefix="/api")

Category = Literal["bug", "feature", "question", "documentation", "other"]
Priority = Literal["critical", "high", "medium", "low"]
THRESHOLD = {"tfidf": 0.35, "sentence-transformers": 0.75}


class RepositoryIn(BaseModel):
    url: str = Field(min_length=3, max_length=300)


class Question(BaseModel):
    question: str = Field(min_length=5, max_length=1000)


def get_github():
    with GitHubClient() as client:
        yield client


def find_repo(repo_id: int, session: Session = Depends(get_session)) -> Repository:
    repo = session.get(Repository, repo_id)
    if repo is None:
        raise HTTPException(404, "Repository not found")
    return repo


def repo_out(session: Session, repo: Repository) -> dict:
    count = session.scalar(select(func.count()).select_from(Issue).where(Issue.repository_id == repo.id, Issue.in_snapshot.is_(True)))
    return {"id": repo.id, "full_name": repo.full_name, "description": repo.description,
            "last_synced_at": repo.last_synced_at.isoformat() + "Z", "truncated": repo.truncated,
            "issue_count": count}


def issue_out(issue: Issue, detail: bool = False) -> dict:
    data = {
        "id": issue.id, "number": issue.number, "title": issue.title, "state": issue.state,
        "labels": issue.labels, "comments": issue.comments_count, "reactions": issue.reactions,
        "category": issue.category, "category_confidence": issue.category_confidence,
        "priority": issue.priority, "priority_score": issue.priority_score,
        "created_at": issue.created_at.isoformat() + "Z", "updated_at": issue.updated_at.isoformat() + "Z",
        "url": issue.html_url,
    }
    if detail:
        data |= {"body": issue.body, "priority_reasons": issue.priority_reasons,
                 "repository_id": issue.repository_id}
    return data


def repo_issues(session: Session, repo_id: int) -> list[Issue]:
    return list(session.scalars(select(Issue).where(Issue.repository_id == repo_id, Issue.in_snapshot.is_(True)).order_by(Issue.number)))


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/status")
def status() -> dict:
    """Configuration flags only; secret values are never returned."""
    metrics = json.loads(settings.metrics_path.read_text()) if settings.metrics_path.exists() else None
    return {
        "model_loaded": load_model() is not None,
        "llm_configured": settings.llm_configured,
        "github_token_configured": bool(settings.github_token),
        "embedding_backend": backend_name(),
        "max_issues_per_repo": settings.max_issues_per_repo,
        "metrics": metrics,
    }


@router.get("/repositories")
def list_repositories(session: Session = Depends(get_session)) -> list[dict]:
    repos = session.scalars(select(Repository).order_by(Repository.last_synced_at.desc()))
    return [repo_out(session, r) for r in repos]


@router.post("/repositories", status_code=201)
def import_repository(
    payload: RepositoryIn,
    session: Session = Depends(get_session),
    client: GitHubClient = Depends(get_github),
) -> dict:
    return repo_out(session, sync_repository(session, client, payload.url))


@router.delete("/repositories/{repo_id}", status_code=204)
def delete_repository(
    repo: Repository = Depends(find_repo),
    session: Session = Depends(get_session),
    x_admin_token: str = Header(default=""),
) -> None:
    # Fail closed: an unset ADMIN_TOKEN must never make destructive actions public.
    if not settings.admin_token:
        raise HTTPException(503, "Deletion is disabled because ADMIN_TOKEN is not configured")
    if not secrets.compare_digest(x_admin_token, settings.admin_token):
        raise HTTPException(403, "A valid admin token is required to delete repositories")
    session.delete(repo)
    session.commit()


@router.get("/repositories/{repo_id}/issues")
def list_issues(
    repo: Repository = Depends(find_repo),
    session: Session = Depends(get_session),
    search: str = Query("", max_length=200),
    state: Literal["", "open", "closed"] = "",
    category: Category | Literal[""] = "",
    priority: Priority | Literal[""] = "",
    sort: Literal["updated", "priority", "comments"] = "updated",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    query = select(Issue).where(Issue.repository_id == repo.id, Issue.in_snapshot.is_(True))
    if search:
        pattern = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.where(or_(Issue.title.ilike(f"%{pattern}%", escape="\\"),
                                Issue.body.ilike(f"%{pattern}%", escape="\\")))
    for column, value in ((Issue.state, state), (Issue.category, category), (Issue.priority, priority)):
        if value:
            query = query.where(column == value)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    order = {"updated": Issue.updated_at, "priority": Issue.priority_score, "comments": Issue.comments_count}[sort]
    rows = session.scalars(query.order_by(order.desc(), Issue.id).offset((page - 1) * page_size).limit(page_size))
    return {"total": total, "items": [issue_out(i) for i in rows]}


@router.get("/issues/{issue_id}")
def get_issue(issue_id: int, session: Session = Depends(get_session)) -> dict:
    issue = session.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(404, "Issue not found")
    return issue_out(issue, detail=True)


@router.get("/issues/{issue_id}/similar")
def similar_issues(issue_id: int, session: Session = Depends(get_session), limit: int = Query(5, ge=1, le=20)) -> list[dict]:
    issue = session.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(404, "Issue not found")
    others = [i for i in repo_issues(session, issue.repository_id) if i.id != issue.id]
    if not others:
        return []
    index = Index([(i.title, i.body) for i in others] + [(issue.title, issue.body)])
    scores = index.scores(issue.title, issue.body)[: len(others)]
    ranked = sorted(zip(others, scores), key=lambda pair: -pair[1])[:limit]
    return [issue_out(other) | {"similarity": round(float(score), 3)} for other, score in ranked if score > 0.05]


@router.get("/repositories/{repo_id}/duplicates")
def duplicate_pairs(
    repo: Repository = Depends(find_repo),
    session: Session = Depends(get_session),
    threshold: float | None = Query(None, ge=0.1, le=1),
    limit: int = Query(30, ge=1, le=100),
) -> dict:
    issues = repo_issues(session, repo.id)
    cutoff = threshold if threshold is not None else THRESHOLD[backend_name()]
    pairs = Index([(i.title, i.body) for i in issues]).pairs(cutoff, limit) if len(issues) > 1 else []
    return {"threshold": cutoff, "backend": backend_name(), "pairs": [
        {"similarity": round(score, 3), "first": issue_out(issues[a]), "second": issue_out(issues[b])}
        for a, b, score in pairs
    ]}


@router.get("/repositories/{repo_id}/analytics")
def analytics(repo: Repository = Depends(find_repo), session: Session = Depends(get_session)) -> dict:
    issues = repo_issues(session, repo.id)
    opened = Counter(i.created_at.strftime("%Y-%m") for i in issues)
    closed = Counter(i.closed_at.strftime("%Y-%m") for i in issues if i.closed_at)
    months = sorted(set(opened) | set(closed))[-12:]
    confidences = [i.category_confidence for i in issues if i.category_confidence is not None]
    states = Counter(i.state for i in issues)
    return {
        "total": len(issues),
        "open": states["open"],
        "closed": states["closed"],
        "categories": Counter(i.category for i in issues),
        "priorities": Counter(i.priority for i in issues),
        "trend": [{"month": m, "opened": opened[m], "closed": closed[m]} for m in months],
        "model": {
            "predicted": len(confidences),
            "mean_confidence": round(sum(confidences) / len(confidences), 3) if confidences else None,
            "low_confidence": sum(c < 0.6 for c in confidences),
        },
        "recent": [issue_out(i) for i in sorted(issues, key=lambda i: i.updated_at, reverse=True)[:6]],
    }


@router.post("/repositories/{repo_id}/ask")
def ask(
    payload: Question,
    repo: Repository = Depends(find_repo),
    session: Session = Depends(get_session),
    client: GitHubClient = Depends(get_github),
) -> dict:
    return answer(session, repo, payload.question, client)

@router.post("/imports", status_code=202)
def start_import(payload: RepositoryIn, tasks: BackgroundTasks, session: Session = Depends(get_session)) -> dict:
    job = new_job(session)
    tasks.add_task(run_import, job.id, payload.url)
    return {"id": job.id, "status": job.status}


@router.get("/imports/{job_id}")
def import_status(job_id: str, session: Session = Depends(get_session)) -> dict:
    job = session.get(ImportJob, job_id)
    if job is None:
        raise HTTPException(404, "Import job not found")
    repo = session.get(Repository, job.repository_id) if job.repository_id else None
    return {"id": job.id, "status": job.status, "error": job.error,
            "repository": repo_out(session, repo) if repo else None}
