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
4. Similarity indexes are cached by document content and reused while the snapshot remains unchanged.
5. The assistant ranks closed issues and fetches comments for the top four. When configured, it sends the retrieved context to the LLM. Otherwise it returns source matches.

## Database

`repositories(id, full_name, description, last_synced_at, truncated)`

`issues(id, repository_id, number, title, body, state, state_reason, labels, comments_count, reactions, created_at, updated_at, closed_at, html_url, category, category_confidence, priority, priority_score, priority_reasons, in_snapshot, discussion)

`import_jobs(id, status, repository_id, error)``

Unique on `(repository_id, number)`.

## Decisions

- **TF-IDF before transformers.** Small, fast on free hosting and easy to explain.
- **No pgvector yet.** Imports are capped at 500 issues, so in-memory cosine similarity is enough. A bounded in-process cache reuses indexes for unchanged documents.
- **One container.** FastAPI serves the built React app, so there is no cross-origin setup.
- **Background imports.** The UI polls persisted job status. Run one API process with the current in-process execution model.
- **Database migrations.** Startup applies Alembic revisions. Existing unversioned databases are stamped at the baseline before upgrading.
- **Prompt injection.** Issue text is untrusted. The system prompt says to ignore instructions in it and the model has no tools, which limits but does not remove the risk.
