# IssuePilot

AI-powered GitHub issue intelligence platform using Machine Learning, NLP, semantic search and Retrieval-Augmented Generation.

[![CI](https://github.com/siddharth-lohchab/issuepilot-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/siddharth-lohchab/issuepilot-ai/actions/workflows/ci.yml)

Import a public repository and IssuePilot classifies its issues, estimates priority, ranks potential duplicates and searches resolved issues for solutions.

## Features

| Feature | How it works |
|---|---|
| Repository import | GitHub REST API with pagination and rate limit handling. Pull requests and usernames are not stored. |
| Classification | TF-IDF (word and character n-grams) with Logistic Regression: bug, feature, question. Low confidence becomes "other". "documentation" comes only from maintainer labels. |
| Priority | A transparent rule-based score, **not** a trained model, because no reliable ground truth exists. |
| Duplicates | Cosine similarity, shown as *potential* duplicates. TF-IDF by default; Sentence Transformers optional. |
| Assistant | Retrieves closed issues and comments, then asks an OpenAI-compatible LLM to answer with citations. Without a key it returns the matching issues only. |
| Analytics | Categories, priorities, monthly trends and model confidence, all from imported data. |

## Architecture

```mermaid
flowchart LR
  UI[React app] -->|REST /api| API[FastAPI]
  API --> SYNC[Import service] --> GH[GitHub REST API]
  SYNC --> ML[Classifier and priority rules]
  SYNC --> DB[(PostgreSQL or SQLite)]
  API --> SIM[Similarity index] --> DB
  API --> RAG[Assistant] --> SIM
  RAG --> LLM[LLM provider]
```

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Stack:** React, TypeScript, Tailwind CSS, Recharts, Lucide, FastAPI, SQLAlchemy, scikit-learn, PostgreSQL, Docker.

## Run it

### Docker

```bash
cp .env.example .env    # optional: add tokens
docker compose up --build
```

Open http://localhost:8000.

### Without Docker

Needs Python 3.13 and Node 22.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ml/train.py
cd frontend && npm install && npm run build && cd ..
cd backend && uvicorn app.main:app --reload
```

For frontend hot reload, run `npm run dev` in `frontend/` alongside the API.

## Configuration

All settings are environment variables; see [.env.example](.env.example).

| Variable | Purpose |
|---|---|
| `GITHUB_TOKEN` | Higher GitHub rate limit |
| `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | Generated answers |
| `DATABASE_URL` | PostgreSQL connection (SQLite if unset) |
| `EMBEDDING_BACKEND` | `tfidf` or `sentence-transformers` (`pip install -r requirements-semantic.txt`) |
| `MAX_ISSUES_PER_REPO` | Import limit, default 500 |
| `ADMIN_TOKEN` | Protects deletion |

## API

Interactive documentation is at `/docs` when the server runs.

| Method and path | Purpose |
|---|---|
| `GET /api/health`, `GET /api/status` | Health and configuration |
| `GET`, `POST /api/repositories` | List, import or re-sync |
| `DELETE /api/repositories/{id}` | Delete imported data |
| `GET /api/repositories/{id}/issues` | Search, filter, sort, paginate |
| `GET /api/issues/{id}`, `/similar` | Detail and similar issues |
| `GET /api/repositories/{id}/duplicates`, `/analytics` | Pairs and statistics |
| `POST /api/repositories/{id}/ask` | Solution assistant |

## Model evaluation

Data: [NLBSE'24 issue report classification](https://github.com/nlbse2024/issue-report-classification), 1,500 training and 1,500 test issues from five repositories, balanced over three classes. The dataset repository states no licence in its LICENSE file, so the data is downloaded at training time and not redistributed here.

Model selection used 5-fold cross-validation on training data only:

| Model | CV macro-F1 |
|---|---|
| Majority baseline | 0.167 |
| Complement Naive Bayes | 0.638 |
| Linear SVM (calibrated) | 0.757 |
| **Logistic Regression** | **0.770** |

Held-out test (after removing 4 rows that overlapped training):

| Class | Precision | Recall | F1 |
|---|---|---|---|
| bug | 0.84 | 0.78 | 0.81 |
| feature | 0.76 | 0.82 | 0.79 |
| question | 0.74 | 0.73 | 0.74 |

Accuracy 0.777, macro-F1 0.777, baseline 0.167.

**Limitation:** training on four repositories and testing on the fifth gives macro-F1 of only 0.46 to 0.67. Expect weaker results on unfamiliar projects. Scores exclude the "other" threshold and label-based rules. Full numbers: [ml/reports/metrics.json](ml/reports/metrics.json).

Duplicate detection and priority have **not** been evaluated against labelled data.

## Tests

```bash
cd backend && python -m pytest -q
cd frontend && npm test
```

GitHub and the LLM are simulated in tests.

## Deployment

The Docker image serves the API and the web app from one port. [render.yaml](render.yaml) is a starting point for Render: create a Blueprint from this repository, provide a PostgreSQL URL and your tokens. Check current plan limits first.

This app has no user accounts. Anyone who can reach a public deployment can import repositories and use your GitHub and LLM quotas.

## Screenshots

`python scripts/screenshots.py` imports a real repository into a running app and saves screens to `docs/screenshots/`. CI does the same on the first push.

## Future work

- Evaluate duplicate detection on labelled duplicate pairs
- Store embeddings in pgvector for large repositories
- Background import jobs, authentication and rate limiting
- Compare a transformer classifier against the current baseline

## Licence

[MIT](LICENSE). Contributions: see [CONTRIBUTING.md](CONTRIBUTING.md).
