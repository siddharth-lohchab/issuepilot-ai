import { BarChart3, Copy, Download, LayoutDashboard, ListTodo, Moon, Settings, Sparkles, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { useApi, type Repo } from "../lib/api";
import { Empty, ErrorState, Loading } from "./ui";

const NAV = [
  ["/app", "Dashboard", LayoutDashboard],
  ["/app/import", "Import", Download],
  ["/app/issues", "Issues", ListTodo],
  ["/app/duplicates", "Duplicates", Copy],
  ["/app/assistant", "Assistant", Sparkles],
  ["/app/analytics", "Analytics", BarChart3],
  ["/app/settings", "Settings", Settings],
] as const;

export interface Workspace {
  repo?: Repo;
  repos: Repo[];
  select: (id: number) => void;
  reload: () => void;
}

export function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2 font-semibold">
      <span className="grid size-7 place-items-center rounded-lg bg-gradient-to-br from-accent to-fuchsia-500 text-sm text-white">
        IP
      </span>
      IssuePilot
    </Link>
  );
}

function stored(key: string) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function store(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Storage is only a convenience.
  }
}

export default function Layout() {
  const { data: repos, error, loading, reload } = useApi<Repo[]>("/repositories");
  const [selected, setSelected] = useState(() => Number(stored("repo")));
  const [theme, setTheme] = useState(() => stored("theme") ?? "dark");
  const repo = repos?.find((r) => r.id === selected) ?? repos?.[0];

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    store("theme", theme);
  }, [theme]);

  const select = (id: number) => {
    setSelected(id);
    store("repo", String(id));
  };

  return (
    <div className="min-h-screen md:flex">
      <aside className="border-b border-line bg-surface md:sticky md:top-0 md:h-screen md:w-56 md:border-r md:border-b-0">
        <div className="p-4">
          <Logo />
        </div>
        <nav className="flex gap-1 overflow-x-auto px-2 pb-2 md:flex-col">
          {NAV.map(([to, label, Icon]) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/app"}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm whitespace-nowrap ${
                  isActive ? "bg-accent/15 text-accent" : "text-muted hover:text-fg"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="min-w-0 flex-1">
        <header className="flex items-center justify-between gap-3 border-b border-line px-4 py-3 sm:px-8">
          <select
            aria-label="Repository"
            className="input max-w-full min-w-0"
            value={repo?.id ?? ""}
            onChange={(e) => select(Number(e.target.value))}
          >
            {!repos?.length && <option value="">No repository imported</option>}
            {repos?.map((r) => (
              <option key={r.id} value={r.id}>
                {r.full_name}
              </option>
            ))}
          </select>
          <button
            className="btn-ghost"
            aria-label="Toggle theme"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>
        </header>
        <main className="mx-auto max-w-6xl p-4 sm:p-8">
          {loading && !repos ? <Loading /> : error ? <ErrorState message={error} /> : (
            <Outlet context={{ repo, repos: repos ?? [], select, reload } satisfies Workspace} />
          )}
        </main>
      </div>
    </div>
  );
}

export function NeedsRepo() {
  return (
    <Empty title="No repository yet">
      <Link className="text-accent underline" to="/app/import">
        Import a public GitHub repository
      </Link>{" "}
      to begin.
    </Empty>
  );
}
