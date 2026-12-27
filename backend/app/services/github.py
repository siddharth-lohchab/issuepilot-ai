"""Minimal GitHub REST client: URL validation, pagination and rate limit errors."""

import re
from datetime import datetime, timezone

import httpx

from ..config import settings

API = "https://api.github.com"
_REPO_URL = re.compile(
    r"^(?:(?:https?://)?(?:www\.)?github\.com/)?"
    r"([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?$"
)


class GitHubError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def parse_repo_url(url: str) -> str:
    """Return 'owner/name' from a GitHub URL or shorthand."""
    match = _REPO_URL.match(url.strip())
    if not match or match.group(2) in {".", ".."}:
        raise GitHubError("Enter a repository like https://github.com/owner/name", 422)
    return f"{match.group(1)}/{match.group(2)}"


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None)


class GitHubClient:
    def __init__(self, transport: httpx.BaseTransport | None = None):
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        self._http = httpx.Client(base_url=API, headers=headers, timeout=20, transport=transport,
                                  follow_redirects=True)

    def __enter__(self) -> "GitHubClient":
        return self

    def __exit__(self, *_exc) -> None:
        self._http.close()

    def _get(self, url: str, params: dict | None = None) -> httpx.Response:
        try:
            response = self._http.get(url, params=params)
        except httpx.HTTPError as error:
            raise GitHubError("Could not reach GitHub. Try again shortly.") from error
        if response.status_code == 404:
            raise GitHubError("Repository not found. It may be private or misspelled.", 404)
        if response.status_code in (403, 429) and (
            response.headers.get("x-ratelimit-remaining") == "0" or "retry-after" in response.headers
        ):
            reset = response.headers.get("x-ratelimit-reset")
            when = f" Resets at {datetime.fromtimestamp(int(reset), timezone.utc):%H:%M} UTC." if reset else ""
            raise GitHubError(f"GitHub rate limit reached.{when} Set GITHUB_TOKEN for a higher limit.", 429)
        if response.is_error:
            raise GitHubError(f"GitHub returned an error ({response.status_code}).")
        return response

    def repository(self, full_name: str) -> dict:
        return self._get(f"/repos/{full_name}").json()

    def issues(self, full_name: str, limit: int) -> tuple[list[dict], bool]:
        """Return up to `limit` issues (pull requests excluded) and whether more exist."""
        url: str | None = f"/repos/{full_name}/issues"
        params: dict | None = {"state": "all", "sort": "updated", "direction": "desc", "per_page": 100}
        found: list[dict] = []
        pages = 0
        while url and len(found) < limit and pages < 30:
            response = self._get(url, params)
            found += [item for item in response.json() if "pull_request" not in item]
            url = response.links.get("next", {}).get("url")
            params = None  # the next URL already carries the query
            pages += 1
        return found[:limit], bool(url) or len(found) > limit

    def comments(self, full_name: str, number: int) -> str:
        """Comment text only; usernames are deliberately not collected."""
        data = self._get(f"/repos/{full_name}/issues/{number}/comments", {"per_page": 30}).json()
        return "\n\n".join((c.get("body") or "").strip() for c in data)[:8000]
