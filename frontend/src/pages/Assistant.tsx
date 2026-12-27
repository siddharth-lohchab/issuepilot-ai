import { Loader2, Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useOutletContext } from "react-router-dom";
import { NeedsRepo, type Workspace } from "../components/Layout";
import { ErrorState, PageHeader } from "../components/ui";
import { api, type Answer } from "../lib/api";

export default function Assistant() {
  const { repo } = useOutletContext<Workspace>();
  // Keyed by repository so switching never shows another repository's answer.
  return repo ? <Chat key={repo.id} repoId={repo.id} /> : <NeedsRepo />;
}

function Chat({ repoId }: { repoId: number }) {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Answer>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(undefined);
    try {
      setResult(await api<Answer>(`/repositories/${repoId}/ask`, { method: "POST", body: JSON.stringify({ question }) }));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="Solution assistant" subtitle="Searches resolved issues in this repository." />
      <form onSubmit={submit} className="card mb-4 space-y-3">
        <textarea
          className="input w-full"
          rows={3}
          minLength={5}
          maxLength={1000}
          required
          aria-label="Question"
          placeholder="Describe the problem you are facing"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button className="btn" disabled={busy}>
          {busy ? <Loader2 className="animate-spin" size={16} /> : <Sparkles size={16} />}
          {busy ? "Searching" : "Find a solution"}
        </button>
      </form>
      {error && <ErrorState message={error} />}
      {result && (
        <section className="card">
          {result.mode === "generated" && <p className="mb-2 text-xs text-amber-500">AI-generated from the sources below. Not verified.</p>}
          <p className="text-sm whitespace-pre-wrap">{result.answer}</p>
          {result.sources.length > 0 && (
            <ol className="mt-4 space-y-2 border-t border-line pt-4 text-sm">
              {result.sources.map((s) => (
                <li key={s.ref}>
                  [{s.ref}]{" "}
                  <a className="text-accent hover:underline" href={s.url} target="_blank" rel="noreferrer">#{s.number} {s.title}</a>
                  <span className="text-muted"> ({Math.round(s.score * 100)}% match)</span>
                </li>
              ))}
            </ol>
          )}
        </section>
      )}
    </>
  );
}
