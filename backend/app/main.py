"""FastAPI entry point. In production it also serves the built React app."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from .api.routes import router
from .config import settings
from .db import init_db
from .services.github import GitHubError
from .services.import_jobs import mark_interrupted

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    mark_interrupted()
    yield


app = FastAPI(title="IssuePilot API", version="0.1.0", lifespan=lifespan)
app.include_router(router)


@app.exception_handler(GitHubError)
async def github_error(_request: Request, error: GitHubError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.status)


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str) -> FileResponse:
    root = settings.frontend_dist.resolve()
    if path.startswith("api/") or not (root / "index.html").is_file():
        raise HTTPException(404, "Not found")
    target = (root / path).resolve()
    # Only serve files inside the build folder; everything else is a client-side route.
    return FileResponse(target if target.is_relative_to(root) and target.is_file() else root / "index.html")
