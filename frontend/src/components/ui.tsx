import { AlertTriangle, Inbox } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import type { Issue } from "../lib/api";

const TONES: Record<string, string> = {
  critical: "text-red-500 border-red-500/40 bg-red-500/10",
  high: "text-orange-500 border-orange-500/40 bg-orange-500/10",
  medium: "text-amber-500 border-amber-500/40 bg-amber-500/10",
  low: "text-muted border-line",
  open: "text-emerald-500 border-emerald-500/40 bg-emerald-500/10",
  closed: "text-violet-400 border-violet-400/40 bg-violet-400/10",
};

export function Badge({ value }: { value: string }) {
  return (
    <span className={`rounded-full border px-2 py-0.5 text-xs capitalize ${TONES[value] ?? "border-line text-accent"}`}>
      {value}
    </span>
  );
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle: string; action?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        <p className="text-sm text-muted">{subtitle}</p>
      </div>
      {action}
    </div>
  );
}

export function Loading() {
  return (
    <div role="status" aria-label="Loading" className="space-y-3">
      {[0, 1, 2].map((i) => (
        <div key={i} className="h-20 animate-pulse rounded-xl border border-line bg-surface" />
      ))}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div role="alert" className="card flex items-center gap-3 border-red-500/40 text-sm">
      <AlertTriangle className="shrink-0 text-red-500" size={18} />
      {message}
    </div>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-2 py-12 text-center">
      <Inbox className="text-muted" />
      <p className="font-medium">{title}</p>
      <div className="text-sm text-muted">{children}</div>
    </div>
  );
}

export function IssueRow({ issue }: { issue: Issue }) {
  return (
    <Link
      to={`/app/issues/${issue.id}`}
      className="flex flex-col gap-2 border-b border-line px-4 py-3 last:border-0 hover:bg-accent/5 sm:flex-row sm:items-center"
    >
      <span className="min-w-0 flex-1 truncate text-sm">
        <span className="mr-2 text-muted">#{issue.number}</span>
        {issue.title}
      </span>
      <span className="flex gap-2">
        {issue.similarity !== undefined && <Badge value={`${Math.round(issue.similarity * 100)}% similar`} />}
        <Badge value={issue.category} />
        <Badge value={issue.priority} />
        <Badge value={issue.state} />
      </span>
    </Link>
  );
}
