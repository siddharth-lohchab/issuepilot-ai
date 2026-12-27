import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import { NeedsRepo, type Workspace } from "../components/Layout";
import { Empty, ErrorState, IssueRow, Loading, PageHeader } from "../components/ui";
import { useApi, type Issue } from "../lib/api";

interface Result {
  threshold: number;
  backend: string;
  pairs: { similarity: number; first: Issue; second: Issue }[];
}

export default function Duplicates() {
  const { repo } = useOutletContext<Workspace>();
  const [threshold, setThreshold] = useState<number>();
  const { data, error } = useApi<Result>(
    repo ? `/repositories/${repo.id}/duplicates${threshold ? `?threshold=${threshold}` : ""}` : null,
  );
  if (!repo) return <NeedsRepo />;

  return (
    <>
      <PageHeader
        title="Potential duplicates"
        subtitle="Similar wording does not prove two issues are the same. Open both before closing either."
        action={
          <select aria-label="Minimum similarity" className="input" value={threshold ?? ""} onChange={(e) => setThreshold(Number(e.target.value) || undefined)}>
            <option value="">Default threshold</option>
            {[0.2, 0.3, 0.5, 0.7, 0.85].map((t) => <option key={t} value={t}>At least {t * 100}%</option>)}
          </select>
        }
      />
      {error ? <ErrorState message={error} /> : !data ? <Loading /> : !data.pairs.length ? (
        <Empty title="No pairs above the threshold">Try a lower value.</Empty>
      ) : (
        data.pairs.map((pair) => (
          <section key={`${pair.first.id}-${pair.second.id}`} className="card mb-3 !p-0">
            <p className="border-b border-line px-4 py-2 text-sm text-accent">
              {Math.round(pair.similarity * 100)}% similarity
            </p>
            <IssueRow issue={pair.first} />
            <IssueRow issue={pair.second} />
          </section>
        ))
      )}
    </>
  );
}
