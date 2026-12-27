import { CheckCircle2, Loader2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useOutletContext } from "react-router-dom";
import type { Workspace } from "../components/Layout";
import { ErrorState, PageHeader } from "../components/ui";
import { api, type Repo } from "../lib/api";

export default function Import() {
  const { repos, select, reload } = useOutletContext<Workspace>();
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState<Repo>();

  async function load(target: string) {
    setBusy(true);
    setError("");
    setDone(undefined);
    try {
      const repo = await api<Repo>("/repositories", { method: "POST", body: JSON.stringify({ url: target }) });
      setDone(repo);
      select(repo.id);
      reload();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void load(url);
  };

  return (
    <>
      <PageHeader title="Import repository" subtitle="Public repositories only. Pull requests are skipped." />
      <form onSubmit={submit} className="card mb-4 flex flex-col gap-3 sm:flex-row">
        <input
          className="input flex-1"
          aria-label="Repository URL"
          placeholder="https://github.com/owner/name"
          value={url}
          required
          onChange={(e) => setUrl(e.target.value)}
        />
        <button className="btn" disabled={busy}>
          {busy && <Loader2 className="animate-spin" size={16} />}
          {busy ? "Analysing" : "Import"}
        </button>
      </form>
      {error && <ErrorState message={error} />}
      {done && (
        <div role="status" className="card mb-4 flex items-center gap-3 border-emerald-500/40 text-sm">
          <CheckCircle2 className="shrink-0 text-emerald-500" size={18} />
          <span>
            Imported {done.issue_count} issues from {done.full_name}.
            {done.truncated && " Only the most recently updated issues were loaded."}{" "}
            <Link to="/app" className="text-accent underline">Open dashboard</Link>
          </span>
        </div>
      )}
      {repos.length > 0 && (
        <section className="card !p-0">
          <h2 className="border-b border-line px-4 py-3 font-medium">Imported repositories</h2>
          {repos.map((repo) => (
            <div key={repo.id} className="flex items-center justify-between gap-3 border-b border-line px-4 py-3 last:border-0">
              <div className="min-w-0 text-sm">
                <p className="truncate">{repo.full_name}</p>
                <p className="text-muted">
                  {repo.issue_count} issues, synced {new Date(repo.last_synced_at).toLocaleString()}
                </p>
              </div>
              <button className="btn-ghost" disabled={busy} onClick={() => load(repo.full_name)}>Sync</button>
            </div>
          ))}
        </section>
      )}
    </>
  );
}
