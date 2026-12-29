"""Run imports after the request has returned."""
import logging
from uuid import uuid4

from sqlalchemy import update

from ..db import ImportJob, SessionLocal
from .github import GitHubClient, GitHubError
from .sync import sync_repository

log = logging.getLogger(__name__)


def new_job(session):
    job = ImportJob(id=str(uuid4()), status="queued")
    session.add(job)
    session.commit()
    return job


def run_import(job_id: str, url: str):
    with SessionLocal() as session:
        job = session.get(ImportJob, job_id)
        if job is None:
            return
        job.status = "running"
        session.commit()
        try:
            with GitHubClient() as client:
                repo = sync_repository(session, client, url)
            job.repository_id = repo.id
            job.status = "completed"
        except Exception as error:
            session.rollback()
            log.exception("Import %s failed", job_id)
            job = session.get(ImportJob, job_id)
            job.status = "failed"
            job.error = str(error) if isinstance(error, GitHubError) else "Import failed. Please retry."
        session.commit()


def mark_interrupted():
    """Single-process deployments mark unfinished jobs after a restart."""
    with SessionLocal.begin() as session:
        session.execute(update(ImportJob).where(
            ImportJob.status.in_(["queued", "running"])
        ).values(status="failed", error="Import interrupted by a server restart. Please retry."))
