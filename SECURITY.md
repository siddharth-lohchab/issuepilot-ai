# Security policy

## Supported versions

Security fixes are made against the latest commit on the default branch.

## Reporting a vulnerability

Please do not publish credentials, API tokens, private repository details, or exploitable vulnerability steps in a public issue. Use GitHub's private vulnerability reporting feature for this repository when available, or contact the repository owner privately through GitHub.

Include the affected component, impact, reproduction conditions, and a suggested mitigation where possible.

## Deployment security notes

- Never commit `.env`, provider tokens, database passwords, or LLM API keys.
- Use a unique high-entropy `ADMIN_TOKEN`; deletion is disabled when it is not configured.
- Use a managed PostgreSQL service with backups for persistent deployment data.
- Restrict public access with an authentication/access-control layer before hosting private or sensitive issue content.
- Add rate limits and quotas to repository imports and assistant requests before public multi-user use.
- Set provider-side usage budgets for any configured LLM key.
- Rotate any secret that may have been exposed; removing it from the latest commit alone is insufficient.
