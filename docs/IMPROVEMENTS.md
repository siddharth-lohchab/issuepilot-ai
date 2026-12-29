# Deployment and evaluation notes

CI trains the classifier once and passes the resulting artifact to the Docker build. For repeatable releases, supply the matching `ml/models/classifier.joblib` in the build context. A standalone build without an artifact still trains the model and requires network access. Training downloads use bounded retries.

Re-imports retain historical rows and mark only the latest imported set as current. Lists, analytics, similarity and assistant retrieval use the current snapshot. A truncated import represents the most recently updated issues, so older issues are excluded from current results.

Existing databases are upgraded to the snapshot schema at startup. Back up the database before upgrading. New schema changes should use Alembic revisions.

## Evaluation priorities

Use repository-held-out macro-F1 when comparing classifiers. Collect independently labelled issues from additional repositories before expanding model complexity. Evaluate duplicate ranking against labelled pairs using precision and recall at the chosen threshold. Priority remains a heuristic until reliable labels are available.

## Scaling

The similarity cache is bounded to 16 distinct document sets per process and automatically changes when issue text changes. Restarting the process clears it. For larger deployments, measure cache memory and evaluate a persistent vector store.

## Background imports

The interface submits an import job and polls its persisted status. Jobs run in the application process. A restart marks unfinished jobs as failed so they can be retried. Run a single API process with this implementation. For multiple replicas or guaranteed delivery, move execution to a shared job queue and workers.

Run duplicate evaluation with python ml/evaluate_duplicates.py labelled_pairs.csv --threshold 0.35. The script reports precision, recall, F1 and average precision. Use a separate held-out set for final reporting. No labelled pairs are bundled, so no new accuracy claims are made.
