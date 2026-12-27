import { useOutletContext } from "react-router-dom";
import { CountBars, Trend } from "../components/Charts";
import { NeedsRepo, type Workspace } from "../components/Layout";
import { ErrorState, Loading, PageHeader } from "../components/ui";
import { useApi, type Analytics as Data, type Status } from "../lib/api";

const percent = (value: number | null | undefined) => (value == null ? "n/a" : `${(value * 100).toFixed(1)}%`);

export default function Analytics() {
  const { repo } = useOutletContext<Workspace>();
  const stats = useApi<Data>(repo ? `/repositories/${repo.id}/analytics` : null);
  const status = useApi<Status>("/status");
  const pairs = useApi<{ pairs: unknown[] }>(repo ? `/repositories/${repo.id}/duplicates?limit=100` : null);
  if (!repo) return <NeedsRepo />;
  if (stats.error) return <ErrorState message={stats.error} />;
  if (!stats.data) return <Loading />;
  const { data } = stats;
  const metrics = status.data?.metrics;

  return (
    <>
      <PageHeader title="Analytics" subtitle={`${data.total} issues from ${repo.full_name}`} />
      <div className="space-y-4">
        <Trend data={data.trend} />
        <div className="grid gap-4 lg:grid-cols-2">
          <CountBars title="Categories" counts={data.categories} order={["bug", "feature", "question", "documentation", "other"]} />
          <CountBars title="Estimated priority" counts={data.priorities} order={["critical", "high", "medium", "low"]} />
        </div>
        <section className="card text-sm">
          <h2 className="mb-3 font-medium">Model statistics</h2>
          <dl className="grid grid-cols-2 gap-4 lg:grid-cols-3">
            {[
              ["Predictions on this repository", data.model.predicted],
              ["Mean confidence", percent(data.model.mean_confidence)],
              ["Below 60% confidence", data.model.low_confidence],
              ["Potential duplicate pairs (up to 100)", pairs.data?.pairs.length ?? "..."],
              ["Test macro-F1 (benchmark)", percent(metrics?.test.macro_f1)],
              ["Baseline macro-F1", percent(metrics?.test.baseline_macro_f1)],
            ].map(([label, value]) => (
              <div key={label}>
                <dt className="text-muted">{label}</dt>
                <dd className="text-xl font-semibold tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-3 text-muted">
            Confidence is not accuracy. The benchmark scores come from the NLBSE'24 test split, not from this repository.
          </p>
        </section>
      </div>
    </>
  );
}
