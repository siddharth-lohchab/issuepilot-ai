import { useOutletContext, useSearchParams } from "react-router-dom";
import { NeedsRepo, type Workspace } from "../components/Layout";
import { Empty, ErrorState, IssueRow, Loading, PageHeader } from "../components/ui";
import { useApi, type Issue } from "../lib/api";

const FILTERS = {
  state: ["open", "closed"],
  category: ["bug", "feature", "question", "documentation", "other"],
  priority: ["critical", "high", "medium", "low"],
  sort: ["priority", "comments"],
};

export default function Issues() {
  const { repo } = useOutletContext<Workspace>();
  const [params, setParams] = useSearchParams();
  const page = Number(params.get("page") ?? 1);
  const query = new URLSearchParams(params);
  query.set("page_size", "20");
  const { data, error } = useApi<{ total: number; items: Issue[] }>(
    repo ? `/repositories/${repo.id}/issues?${query}` : null,
  );
  if (!repo) return <NeedsRepo />;

  const set = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setParams(next, { replace: true });
  };
  const pages = Math.max(1, Math.ceil((data?.total ?? 0) / 20));

  return (
    <>
      <PageHeader title="Issue explorer" subtitle={data ? `${data.total} matching issues` : repo.full_name} />
      <div className="mb-4 flex flex-wrap gap-2">
        <input
          className="input min-w-48 flex-1"
          aria-label="Search issues"
          placeholder="Search title or description"
          value={params.get("search") ?? ""}
          onChange={(e) => set("search", e.target.value)}
        />
        {Object.entries(FILTERS).map(([key, options]) => (
          <select key={key} aria-label={key} className="input capitalize" value={params.get(key) ?? ""} onChange={(e) => set(key, e.target.value)}>
            <option value="">{key === "sort" ? "Recently updated" : `Any ${key}`}</option>
            {options.map((o) => <option key={o} value={o}>{key === "sort" ? `Most ${o}` : o}</option>)}
          </select>
        ))}
      </div>
      {error ? <ErrorState message={error} /> : !data ? <Loading /> : !data.items.length ? (
        <Empty title="No issues match">Change the filters or search.</Empty>
      ) : (
        <>
          <div className="card !p-0">{data.items.map((i) => <IssueRow key={i.id} issue={i} />)}</div>
          <div className="mt-4 flex items-center justify-center gap-3 text-sm">
            <button className="btn-ghost" disabled={page <= 1} onClick={() => set("page", String(page - 1))}>Previous</button>
            Page {page} of {pages}
            <button className="btn-ghost" disabled={page >= pages} onClick={() => set("page", String(page + 1))}>Next</button>
          </div>
        </>
      )}
    </>
  );
}
