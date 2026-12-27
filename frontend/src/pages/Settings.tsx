import { CheckCircle2, CircleDashed, Trash2 } from "lucide-react";
import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import type { Workspace } from "../components/Layout";
import { ErrorState, Loading, PageHeader } from "../components/ui";
import { api, useApi, type Status } from "../lib/api";

export default function Settings() {
  const { repo, reload } = useOutletContext<Workspace>();
  const status = useApi<Status>("/status");
  const [token, setToken] = useState("");
  const [message, setMessage] = useState("");
  if (status.error) return <ErrorState message={status.error} />;
  if (!status.data) return <Loading />;
  const s = status.data;

  async function remove() {
    if (!repo || !confirm(`Delete the imported data for ${repo.full_name}?`)) return;
    try {
      await api(`/repositories/${repo.id}`, { method: "DELETE", headers: { "X-Admin-Token": token } });
      setMessage("Repository data deleted.");
      reload();
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  return (
    <>
      <PageHeader title="Settings" subtitle="Keys are set as server environment variables and never reach the browser." />
      <section className="card mb-4 space-y-3 text-sm">
        {[
          ["Classifier model", s.model_loaded, "Run python ml/train.py"],
          ["GitHub token", s.github_token_configured, "Set GITHUB_TOKEN for a higher rate limit"],
          ["Language model", s.llm_configured, "Set LLM_API_KEY and LLM_MODEL"],
        ].map(([name, ready, hint]) => (
          <div key={name as string} className="flex items-center gap-3">
            {ready ? <CheckCircle2 className="text-emerald-500" size={18} /> : <CircleDashed className="text-muted" size={18} />}
            <span className="font-medium">{name}</span>
            <span className="text-muted">{ready ? "Ready" : hint}</span>
          </div>
        ))}
        <p className="text-muted">
          Similarity backend: {s.embedding_backend}. Import limit: {s.max_issues_per_repo} issues per repository.
        </p>
      </section>
      {repo && (
        <section className="card space-y-3 text-sm">
          <h2 className="font-medium">Delete imported data for {repo.full_name}</h2>
          <div className="flex flex-wrap gap-2">
            <input type="password" className="input" placeholder="Admin token (if set)" value={token} onChange={(e) => setToken(e.target.value)} />
            <button className="btn-ghost text-red-500" onClick={remove}><Trash2 size={16} /> Delete</button>
          </div>
        </section>
      )}
      {message && <p role="status" className="mt-3 text-sm">{message}</p>}
    </>
  );
}
