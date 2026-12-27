import { ExternalLink } from "lucide-react";
import { useParams } from "react-router-dom";
import { Badge, Empty, ErrorState, IssueRow, Loading } from "../components/ui";
import { useApi, type Issue } from "../lib/api";

export default function IssueDetail() {
  const { id } = useParams();
  const issue = useApi<Issue>(`/issues/${id}`);
  const similar = useApi<Issue[]>(`/issues/${id}/similar`);
  if (issue.error) return <ErrorState message={issue.error} />;
  if (!issue.data) return <Loading />;
  const data = issue.data;

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_18rem]">
      <article className="card min-w-0">
        <p className="text-sm text-muted">#{data.number}</p>
        <h1 className="mb-3 text-xl font-semibold">{data.title}</h1>
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <Badge value={data.state} />
          {data.labels.map((label) => <Badge key={label} value={label} />)}
          <a href={data.url} target="_blank" rel="noreferrer" className="ml-auto flex items-center gap-1 text-sm text-accent">
            View on GitHub <ExternalLink size={14} />
          </a>
        </div>
        <pre className="max-h-[32rem] overflow-auto font-sans text-sm break-words whitespace-pre-wrap">
          {data.body || "No description provided."}
        </pre>
      </article>
      <aside className="card h-fit space-y-4 text-sm">
        <div>
          <p className="mb-1 text-muted">Category</p>
          <Badge value={data.category} />
          <p className="mt-1 text-xs text-muted">
            {data.category_confidence === null
              ? "No model confidence (assigned from labels or no model)."
              : `Model confidence ${Math.round(data.category_confidence * 100)}%`}
          </p>
        </div>
        <div>
          <p className="mb-1 text-muted">Estimated priority</p>
          <Badge value={data.priority} /> <span className="text-xs text-muted">score {data.priority_score}</span>
          <ul className="mt-2 space-y-1 text-xs">
            {data.priority_reasons?.map((reason) => <li key={reason}>{reason}</li>)}
          </ul>
          <p className="mt-2 text-xs text-muted">A rule-based estimate, not a maintainer's decision.</p>
        </div>
      </aside>
      <section className="lg:col-span-2">
        <h2 className="mb-2 font-medium">Similar issues (potential duplicates)</h2>
        {similar.error ? <ErrorState message={similar.error} /> : !similar.data ? <Loading /> : similar.data.length ? (
          <div className="card !p-0">{similar.data.map((i) => <IssueRow key={i.id} issue={i} />)}</div>
        ) : (
          <Empty title="Nothing similar found" />
        )}
      </section>
    </div>
  );
}
