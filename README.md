# IssuePilot AI

**GitHub issue triage and search for maintainers.**

Import a public repository to classify issues, explain priority estimates, explore potential duplicates, and find related resolved reports. IssuePilot combines a React dashboard with a FastAPI service and a locally trained classifier.

[![CI](https://github.com/siddharth-lohchab/issuepilot-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/siddharth-lohchab/issuepilot-ai/actions/workflows/ci.yml)

![IssuePilot dashboard](docs/screenshots/dashboard.png)

## What it does

| Feature | How it works |
| --- | --- |
| Repository import | Fetches public GitHub issues with pagination, skips pull requests, and reports background job status. |
| Classification | Uses word and character TF-IDF features with a trained classifier to suggest bug, feature, or question. Low-confidence predictions become `other`; documentation comes from maintainer labels. |
| Priority | Calculates an explainable rule-based score and shows the contributing signals. |
| Potential duplicates | Ranks similar issue pairs using cosine similarity. TF-IDF is the default; Sentence Transformers is optional. |
| Solution assistant | Retrieves related closed issues and links the sources. An optional OpenAI-compatible model can generate a cited answer. |
| Analytics | Summarizes categories, priorities, confidence, and monthly activity in the latest import. |

Predictions and similarity scores are suggestions. Review the original issues before making triage decisions.

## Quick start

### Docker

With Docker Compose installed, run from the repository root.

```bash
cp .env.example .env
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000). Compose starts the app and PostgreSQL. The first build may take several minutes because it installs dependencies and trains the classifier if no model artifact is supplied.

### Local development

Use Python 3.13 and Node 22. Run from the repository root.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ml/train.py
cd frontend
npm ci
npm run build
cd ../backend
uvicorn app.main:app --reload
```

Open [http://localhost:8000](http://localhost:8000). On Windows, activate the environment with `.venv\Scripts\activate`. The default database is local SQLite. Training downloads the public dataset and writes the model to `ml/models/`.

For frontend development, run `npm run dev` from `frontend/` in a second terminal while the API is running.

### Try a real repository

1. Select **Import** and enter `https://github.com/fastapi/typer`.
2. Wait for the import to complete, then open **Dashboard**.
3. Browse **Issues**, inspect a priority explanation, and compare **Potential duplicates**.
4. Use **Assistant** to search resolved issues, for example with “How do I support datetime.date in addition to datetime.datetime?”
5. Open **Analytics** to review the imported issue mix and trends.

The default import limit is 500 issues. Results reflect the latest imported snapshot, which may be truncated.

## Configuration

Copy [`.env.example`](.env.example) to `.env` and set only the options you need.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL. Defaults to local SQLite without Compose. |
| `GITHUB_TOKEN` | Optional GitHub API token for a higher request limit. |
| `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | Optional provider settings for generated answers. Retrieval works without them. |
| `EMBEDDING_BACKEND` | `tfidf` or `sentence-transformers`. Install `requirements-semantic.txt` for the latter. |
| `MAX_ISSUES_PER_REPO` | Maximum issues per import, default 500. |
| `ADMIN_TOKEN` | Required for repository deletion. |

Generated answers send retrieved issue text to the configured LLM provider. Keep credentials in your environment and out of Git.

## Architecture

```mermaid
flowchart LR
  UI[React and TypeScript] --> API[FastAPI]
  API --> JOB[Import jobs]
  JOB --> GH[GitHub API]
  JOB --> ML[Classifier and priority rules]
  JOB --> DB[(SQLite or PostgreSQL)]
  API --> SIM[Similarity index] --> DB
  API --> RAG[Assistant] --> SIM
  RAG --> LLM[Optional LLM provider]
```

See [architecture](docs/ARCHITECTURE.md) and [deployment and evaluation notes](docs/IMPROVEMENTS.md). Background jobs run in the API process and currently support a single API process. Interrupted jobs can be retried.

## Model evaluation

The training script uses the [NLBSE'24 issue report classification dataset](https://github.com/nlbse2024/issue-report-classification). It selects a model using mean repository-held-out macro-F1 on training data, then evaluates it on the separate test split. The dataset is downloaded during training and is not bundled here.

| Metric | Recorded result |
| --- | ---: |
| Selected model | Calibrated linear SVM |
| Held-out test accuracy | 0.7928 |
| Held-out test macro-F1 | 0.7909 |
| Mean repository-held-out macro-F1 | 0.5921 |
| Majority baseline test macro-F1 | 0.1665 |

Performance varies across repositories. The evaluation covers the three trained classes and excludes the `other` threshold and documentation label rules. See [full metrics](ml/reports/metrics.json). Duplicate ranking and priority estimates still need independent labelled evaluation.

To evaluate duplicate ranking with labelled pairs, run `python ml/evaluate_duplicates.py labelled_pairs.csv --threshold 0.35`. The CSV format is documented in the script.

## API and tests

Interactive API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health`, `GET /api/status` | Health and configuration status |
| `POST /api/imports`, `GET /api/imports/{id}` | Start an import and poll its status |
| `GET /api/repositories`, `POST /api/repositories` | List repositories or import synchronously |
| `GET /api/repositories/{id}/issues` | Search, filter, sort, and paginate issues |
| `GET /api/issues/{id}`, `GET /api/issues/{id}/similar` | Issue details and similar reports |
| `GET /api/repositories/{id}/duplicates`, `GET /api/repositories/{id}/analytics` | Candidate pairs and summaries |
| `POST /api/repositories/{id}/ask` | Retrieve related resolved issues |

From the repository root with the Python environment activated.

```bash
(cd backend && python -m pytest -q)
(cd frontend && npm test && npm run build)
```

Tests simulate GitHub and the LLM. CI also runs the backend tests against PostgreSQL and builds the container on non-PR runs.

## Screenshots

[Dashboard](docs/screenshots/dashboard.png) · [Issues](docs/screenshots/issues.png) · [Duplicates](docs/screenshots/duplicates.png) · [Analytics](docs/screenshots/analytics.png)

## Deployment and scope

See the [deployment guide](docs/DEPLOYMENT.md) and [Render blueprint](render.yaml). Use persistent PostgreSQL storage for hosted deployments. The application is designed for portfolio demonstrations and single-process use.

## Licence

[MIT](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidance.
