# Deployment guide

IssuePilot is a single-container application: the Docker image builds the React frontend and serves it from FastAPI. The API health endpoint is `/api/health`.

## Before deploying

- Use a managed PostgreSQL database. Do not rely on the container filesystem for production SQLite data; container filesystems can be replaced during deploys or restarts.
- Set `DATABASE_URL` to the provider's PostgreSQL connection URL.
- Set a long, unique `ADMIN_TOKEN`. Repository deletion is disabled (HTTP 503) when this value is missing and requires the `X-Admin-Token` header when configured.
- Set `GITHUB_TOKEN` to a fine-grained token with read-only access to public repositories if you need a higher GitHub API rate limit. It is optional.
- Set `LLM_API_KEY`, `LLM_MODEL`, and optionally `LLM_BASE_URL` only if generated assistant answers are wanted. Without these, the assistant returns retrieved issue matches without generated text.
- Keep all secrets in the hosting provider's secret/environment settings. Never commit `.env`.

## Render Blueprint

1. Push the repository to GitHub.
2. In Render, create a new Blueprint and select this repository.
3. Review the service settings in `render.yaml`.
4. Create or select a managed PostgreSQL database and copy its **internal** connection URL into the web service's `DATABASE_URL` environment variable.
5. Add the other optional environment variables described above. Render can generate `ADMIN_TOKEN` automatically from the blueprint.
6. Deploy and wait for the Docker build to finish.
7. Open `https://YOUR-SERVICE.onrender.com/api/health`; expect JSON containing `"status":"ok"`.
8. Open the service root URL to verify the React application loads. Import a public test repository and verify issues, duplicates, analytics, and assistant retrieval.
9. Check `/api/status` for configuration flags. It does not expose secret values.

Check current Render pricing, sleeping behavior, database retention, and persistent storage limits before choosing a plan. A free web service may sleep and is not a production availability guarantee.

## Local production-like check

```bash
cp .env.example .env
# Fill in DATABASE_URL and a long ADMIN_TOKEN for a production-like setup.
docker compose up --build
curl -fsS http://localhost:8000/api/health
```

## Important current limitations

- The application does not have user accounts or per-user authorization. Imported repositories and issue data are visible to anyone who can reach the deployment.
- Repository import and assistant endpoints are public. Put the app behind an access-control layer or add authentication, rate limiting, quotas, and abuse monitoring before operating it as a public multi-user service.
- Configure a managed PostgreSQL database and backups before relying on production data.
- The optional LLM provider may incur usage charges; configure provider-side budgets and limits.
- The project is a portfolio/demo application, not a hardened multi-tenant SaaS service.
