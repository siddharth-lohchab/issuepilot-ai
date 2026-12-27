import { useOutletContext } from "react-router-dom";
import { CountBars } from "../components/Charts";
import { NeedsRepo, type Workspace } from "../components/Layout";
import { Empty, ErrorState, IssueRow, Loading, PageHeader } from "../components/ui";
import { useApi, type Analytics, type Issue } from "../lib/api";

export default function Dashboard() {
  const { repo } = useOutletContext<Workspace>();
  const stats = useApi<Analytics>(repo ? `/repositories/${repo.id}/analytics` : null);
  const urgent = useApi<{ items: Issue[] }>(
    repo ? `/repositories/${repo.id}/issues?state=open&sort=priority&page_size=6` : null,
  );
  if (!repo) return <NeedsRepo />;
  if (stats.error) return <ErrorState message={stats.error} />;
  if (!stats.data) return <Loading />;
  const data = stats.data;

  return (
    <>
      <PageHeader title="Dashboard" subtitle={repo.description || repo.full_name} />
      <div className="mb-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[
          ["Issues analysed", data.total],
          ["Open", data.open],
          ["Closed", data.closed],
          ["High or critical", (data.priorities.high ?? 0) + (data.priorities.critical ?? 0)],
        ].map(([label, value]) => (
          <div key={label} className="card">
            <p className="text-sm text-muted">{label}</p>
            <p className="mt-1 text-3xl font-semibold tabular-nums">{value}</p>
          </div>
        ))}
      </div>
      {!data.total ? (
        <Empty title="This repository has no issues" />
      ) : (
        <>
          <div className="mb-4 grid gap-4 lg:grid-cols-2">
            <CountBars title="Categories" counts={data.categories} order={["bug", "feature", "question", "documentation", "other"]} />
            <CountBars title="Estimated priority" counts={data.priorities} order={["critical", "high", "medium", "low"]} />
          </div>
          {[
            ["Highest priority open issues", urgent.data?.items ?? []],
            ["Recently updated", data.recent],
          ].map(([title, items]) => (
            <section key={title as string} className="card mb-4 !p-0">
              <h2 className="border-b border-line px-4 py-3 font-medium">{title as string}</h2>
              {(items as Issue[]).map((issue) => <IssueRow key={issue.id} issue={issue} />)}
            </section>
          ))}
        </>
      )}
    </>
  );
}
