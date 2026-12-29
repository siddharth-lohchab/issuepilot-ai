from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base, Issue
from app.services.sync import sync_repository


class FakeGitHub:
    def __init__(self, numbers, truncated=False):
        self.numbers = numbers
        self.truncated = truncated

    def repository(self, name):
        return {"full_name": name, "description": "test"}

    def issues(self, name, limit):
        return [{
            "number": number, "title": f"Issue {number}", "body": "Example",
            "state": "open", "labels": [], "comments": 0, "reactions": {},
            "created_at": "2025-01-01T00:00:00Z", "updated_at": "2025-01-02T00:00:00Z",
            "closed_at": None, "html_url": f"https://github.com/example/project/issues/{number}",
        } for number in self.numbers], self.truncated


def test_resync_preserves_history_and_replaces_current_snapshot():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        sync_repository(session, FakeGitHub([1, 2]), "example/project")
        sync_repository(session, FakeGitHub([2, 3], truncated=True), "example/project")
        rows = list(session.scalars(select(Issue).order_by(Issue.number)))
        assert [(row.number, row.in_snapshot) for row in rows] == [(1, False), (2, True), (3, True)]
