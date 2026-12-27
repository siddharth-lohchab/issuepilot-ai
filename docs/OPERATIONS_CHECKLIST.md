# Operations checklist

## Before first public deployment

- [ ] Connect the GitHub repository to Render and review the Blueprint.
- [ ] Provision managed PostgreSQL and set `DATABASE_URL`.
- [ ] Generate and store a unique `ADMIN_TOKEN`.
- [ ] Add optional GitHub and LLM secrets only if needed.
- [ ] Confirm no real secrets are committed to Git.
- [ ] Deploy and verify `/api/health`, the frontend, and `/api/status`.
- [ ] Import a public test repository and exercise issues, duplicates, analytics, and assistant retrieval.
- [ ] Configure database backups and provider usage limits.

## Before treating it as a public multi-user service

- [ ] Add authentication and authorization.
- [ ] Add rate limiting, request quotas, and abuse monitoring.
- [ ] Restrict who can import repositories and view stored issue data.
- [ ] Add operational logging, error monitoring, and alerting.
- [ ] Test database restore and secret rotation procedures.
- [ ] Review dependency vulnerabilities and update cadence.
