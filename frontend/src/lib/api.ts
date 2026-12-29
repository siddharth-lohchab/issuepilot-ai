import { useCallback, useEffect, useState } from "react";

export interface Repo {
  id: number;
  full_name: string;
  description: string;
  last_synced_at: string;
  issue_count: number;
  truncated: boolean;
}

export interface Issue {
  id: number;
  number: number;
  title: string;
  state: "open" | "closed";
  labels: string[];
  comments: number;
  reactions: number;
  category: string;
  category_confidence: number | null;
  priority: string;
  priority_score: number;
  created_at: string;
  updated_at: string;
  url: string;
  body?: string;
  priority_reasons?: string[];
  repository_id?: number;
  similarity?: number;
}

export interface Analytics {
  total: number;
  open: number;
  closed: number;
  categories: Record<string, number>;
  priorities: Record<string, number>;
  trend: { month: string; opened: number; closed: number }[];
  model: { predicted: number; mean_confidence: number | null; low_confidence: number };
  recent: Issue[];
}

export interface Status {
  model_loaded: boolean;
  llm_configured: boolean;
  github_token_configured: boolean;
  embedding_backend: string;
  max_issues_per_repo: number;
  metrics: {
    selected_model: string;
    test: { accuracy: number; macro_f1: number; baseline_macro_f1: number };
    unseen_repository_macro_f1: Record<string, number>;
  } | null;
}

export interface Answer {
  mode: "generated" | "retrieval_only" | "not_found";
  answer: string;
  sources: { ref: number; number: number; title: string; url: string; score: number }[];
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

/** Load data for a path; pass null to skip. Stale responses are ignored. */
export function useApi<T>(path: string | null) {
  const [state, setState] = useState<{ data?: T; error?: string; path?: string }>({});
  const [version, setVersion] = useState(0);

  useEffect(() => {
    if (!path) return;
    let active = true;
    api<T>(path)
      .then((data) => active && setState({ data, path }))
      .catch((error: Error) => active && setState({ error: error.message, path }));
    return () => {
      active = false;
    };
  }, [path, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  const current = state.path === path ? state : {};
  return { data: current.data, error: current.error, loading: !!path && state.path !== path, reload };
}

interface ImportStatus {
  id: string;
  status: "queued" | "running" | "completed" | "failed";
  error?: string;
  repository?: Repo;
}

export async function importRepository(url: string): Promise<Repo> {
  const job = await api<ImportStatus>("/imports", { method: "POST", body: JSON.stringify({ url }) });
  while (true) {
    await new Promise((resolve) => setTimeout(resolve, 1500));
    const status = await api<ImportStatus>(`/imports/${job.id}`);
    if (status.status === "failed") throw new Error(status.error || "Import failed");
    if (status.status === "completed" && status.repository) return status.repository;
  }
}
