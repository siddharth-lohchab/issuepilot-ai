"""API and service tests. GitHub is simulated, so no network or token is needed."""

import os
import tempfile
from datetime import datetime

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
os.environ["LLM_API_KEY"] = ""
os.environ["GITHUB_TOKEN"] = ""
os.environ["ADMIN_TOKEN"] = ""
os.environ["EMBEDDING_BACKEND"] = "tfidf"

import httpx
import pytest
from sqlalchemy import text
from fastapi.testclient import TestClient

from app.api.routes import get_github
from app.config import settings
from app.db import Base, engine
from app.main import app
from app.ml import classifier
from app.ml.priority import estimate_priority
from app.ml.text import clean_text
from app.services.github import GitHubClient, GitHubError, parse_repo_url


def make_issue(number: int, title: str, body: str, state: str = "open", **extra) -> dict:
    return {
        "number": number, "title": title, "body": body, "state": state, "labels": [], "comments": 1,
        "created_at": "2026-01-05T10:00:00Z", "updated_at": "2026-02-01T10:00:00Z",
        "closed_at": "2026-02-01T10:00:00Z" if state == "closed" else None,
        "html_url": f"https://github.com/o/r/issues/{number}",
    } | extra


ISSUES = [
    make_issue(1, "App crashes when uploading large file", "Uploading a large video file crashes the app."),
    make_issue(2, "Crash uploading large video file", "The app crashes on large video upload.", "closed"),
    make_issue(3, "Add dark theme", "Please support a dark colour theme in settings."),
    make_issue(4, "Fix typo", "A pull request", pull_request={}),
]


def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/repos/o/r":
        return httpx.Response(200, json={"full_name": "o/r", "description": "demo"})
    if path == "/repos/o/r/issues":
        if request.url.params.get("page") == "2":
            return httpx.Response(200, json=ISSUES[2:])
        link = '<https://api.github.com/repos/o/r/issues?page=2>; rel="next"'
        return httpx.Response(200, json=ISSUES[:2], headers={"link": link})
    if path.endswith("/comments"):
        return httpx.Response(200, json=[{"body": "Fixed by streaming the upload in chunks."}])
    if path == "/repos/o/empty":
        return httpx.Response(200, json={"full_name": "o/empty", "description": None})
    if path == "/repos/o/empty/issues":
        return httpx.Response(200, json=[])
    if path == "/repos/o/limited":
        return httpx.Response(403, headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1800000000"})
    return httpx.Response(404)


def fake_github():
    with GitHubClient(httpx.MockTransport(handler)) as client:
        yield client


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    # Alembic owns this table separately from Base.metadata.
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
    app.dependency_overrides[get_github] = fake_github
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def load(client: TestClient) -> int:
    response = client.post("/api/repositories", json={"url": "https://github.com/o/r"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.mark.parametrize("url", ["https://github.com/o/r", "github.com/o/r.git", "o/r", "https://github.com/o/r/"])
def test_parse_valid_urls(url):
    assert parse_repo_url(url) == "o/r"


@pytest.mark.parametrize("url", ["", "https://gitlab.com/o/r", "o", "https://github.com/o/r/issues", "o/.."])
def test_parse_invalid_urls(url):
    with pytest.raises(GitHubError):
        parse_repo_url(url)


def test_clean_text_removes_noise():
    text = clean_text("Title", "<!-- template -->```secret code``` see https://x.y <br> done")
    assert "template" not in text and "secret" not in text and "https" not in text and "done" in text


def test_priority_is_explained():
    now = datetime(2026, 1, 1)
    level, score, reasons = estimate_priority("Security hole causes crash", "", [], "bug", 0, 0, now, now)
    assert level == "critical" and score == 8 and len(reasons) == 3
    assert estimate_priority("Change colour", "", [], "feature", 0, 0, now, now)[0] == "low"


def test_import_paginates_skips_pull_requests_and_resyncs(client):
    repo_id = load(client)
    assert load(client) == repo_id
    assert client.get("/api/repositories").json()[0]["issue_count"] == 3


@pytest.mark.parametrize("url,status", [("o/missing", 404), ("o/limited", 429), ("nonsense", 422)])
def test_import_errors(client, url, status):
    response = client.post("/api/repositories", json={"url": url})
    assert response.status_code == status and response.json()["detail"]


def test_empty_repository(client):
    repo_id = client.post("/api/repositories", json={"url": "o/empty"}).json()["id"]
    assert client.get(f"/api/repositories/{repo_id}/analytics").json()["total"] == 0
    assert client.get(f"/api/repositories/{repo_id}/duplicates").json()["pairs"] == []
    answer = client.post(f"/api/repositories/{repo_id}/ask", json={"question": "why does it crash?"}).json()
    assert answer["mode"] == "not_found"


def test_filters_detail_and_similarity(client):
    repo_id = load(client)
    found = client.get(f"/api/repositories/{repo_id}/issues", params={"search": "dark"}).json()
    assert found["total"] == 1
    assert client.get(f"/api/repositories/{repo_id}/issues", params={"search": "%"}).json()["total"] == 0
    first = client.get(f"/api/repositories/{repo_id}/issues", params={"search": "when uploading"}).json()["items"][0]
    assert client.get(f"/api/issues/{first['id']}").json()["priority_reasons"]
    assert client.get(f"/api/issues/{first['id']}/similar").json()[0]["number"] == 2
    pairs = client.get(f"/api/repositories/{repo_id}/duplicates", params={"threshold": 0.2}).json()["pairs"]
    assert {pairs[0]["first"]["number"], pairs[0]["second"]["number"]} == {1, 2}


def test_assistant_without_and_with_llm(client, monkeypatch):
    repo_id = load(client)
    url, body = f"/api/repositories/{repo_id}/ask", {"question": "large video upload crash"}
    result = client.post(url, json=body).json()
    assert result["mode"] == "retrieval_only" and result["sources"][0]["number"] == 2

    monkeypatch.setattr(settings, "llm_api_key", "test")
    monkeypatch.setattr(settings, "llm_model", "test-model")
    request = httpx.Request("POST", "https://llm.invalid")

    def fake_post(*_args, **kwargs):
        assert "streaming the upload" in kwargs["json"]["messages"][1]["content"]
        return httpx.Response(200, request=request, json={"choices": [{"message": {"content": "Use chunks [1]"}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    assert client.post(url, json=body).json()["mode"] == "generated"

    monkeypatch.setattr(httpx, "post", lambda *a, **k: httpx.Response(503, request=request))
    assert client.post(url, json=body).json()["mode"] == "retrieval_only"


def test_delete_is_disabled_when_admin_token_is_missing(client, monkeypatch):
    repo_id = load(client)
    monkeypatch.setattr(settings, "admin_token", "")
    assert client.delete(f"/api/repositories/{repo_id}").status_code == 503
    assert client.get("/api/repositories").json()[0]["id"] == repo_id


def test_delete_requires_admin_token_when_configured(client, monkeypatch):
    repo_id = load(client)
    monkeypatch.setattr(settings, "admin_token", "secret")
    assert client.delete(f"/api/repositories/{repo_id}").status_code == 403
    assert client.delete(f"/api/repositories/{repo_id}", headers={"x-admin-token": "secret"}).status_code == 204


def test_works_without_trained_model(client, monkeypatch):
    monkeypatch.setattr(settings, "model_path", settings.model_path.parent / "missing")
    classifier.load_model.cache_clear()
    assert classifier.classify([("a", "b", [])]) == [("other", None)]
    classifier.load_model.cache_clear()


def test_trained_model_predicts():
    if classifier.load_model() is None:
        pytest.skip("run ml/train.py first")
    category, confidence = classifier.classify([("App crashes with error", "Traceback on startup, it crashed", [])])[0]
    assert category in {"bug", "feature", "question", "other"} and 0 < confidence <= 1
