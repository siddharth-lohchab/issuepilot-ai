# Architecture

## Layers

| Folder | Responsibility |
|---|---|
| `backend/app/api` | HTTP routes and input validation |
| `backend/app/services` | GitHub client, import workflow, assistant |
| `backend/app/ml` | Text cleaning, inference, similarity, priority rules |
| `backend/app/db.py` | Tables and sessions |
| `ml/train.py` | Training and evaluation |
| `frontend/src/pages`, `components` | Screens and shared UI |

## Data flow

1. The user submits a URL. It is validated against a strict `owner/name` pattern, so the server only ever calls `api.github.com`.
2. Issues are fetched page by page, pull requests removed.
3. Each issue is classified and scored, then stored (insert or update by issue number).
4. Similarity indexes are built from stored text when requested.
5. The assistant ranks closed issues, fetches comments for the top four, and sends them to the LLM.

## Database

`repositories(id, full_name, description, last_synced_at, truncated)`

`issues(id, repository_id, number, title, body, state, state_reason, labels, comments_count, reactions, created_at, updated_at, closed_at, html_url, category, category_confidence, priority, priority_score, priority_reasons, discussion)`

Unique on `(repository_id, number)`.

## Decisions

- **TF-IDF before transformers.** Small, fast on free hosting and easy to explain.
- **No pgvector yet.** Imports are capped at 500 issues, so in-memory cosine similarity is enough. The index is rebuilt per request, which is the first thing to cache if it becomes slow.
- **One container.** FastAPI serves the built React app, so there is no cross-origin setup.
- **Synchronous import.** Simple, but a large import holds the request open.
- **Tables created at startup.** Add Alembic before changing the schema of a live database.
- **Prompt injection.** Issue text is untrusted. The system prompt says to ignore instructions in it and the model has no tools, which limits but does not remove the risk.
