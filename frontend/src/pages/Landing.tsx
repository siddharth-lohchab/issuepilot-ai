import { ArrowRight, BarChart3, Copy, ListChecks, Sparkles, Tags } from "lucide-react";
import { Link } from "react-router-dom";
import { Logo } from "../components/Layout";

const FEATURES = [
  [Tags, "Issue classification", "A trained model suggests bug, feature or question, with its confidence."],
  [ListChecks, "Explainable priority", "A rule-based score that shows every point it added."],
  [Copy, "Potential duplicates", "Similar issues ranked for a human to check."],
  [Sparkles, "Grounded assistant", "Finds resolved issues and links every source."],
  [BarChart3, "Analytics", "Categories, priorities and monthly trends from imported data."],
] as const;

const STACK = ["React", "TypeScript", "Tailwind CSS", "FastAPI", "scikit-learn", "PostgreSQL", "Docker"];

export default function Landing() {
  return (
    <div className="bg-[radial-gradient(ellipse_at_top,color-mix(in_oklab,var(--accent)_22%,transparent),transparent_60%)]">
      <div className="mx-auto max-w-5xl px-5">
        <header className="flex items-center justify-between py-5">
          <Logo />
          <Link to="/app" className="btn-ghost">Open app</Link>
        </header>
        <section className="py-20 text-center">
          <h1 className="mx-auto max-w-3xl text-4xl font-semibold tracking-tight sm:text-6xl">
            Triage GitHub issues without reading every one
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-muted">
            Import a public repository to sort its issues, spot likely duplicates and search how past problems were solved.
          </p>
          <div className="mt-8 flex justify-center gap-3">
            <Link to="/app/import" className="btn">Import a repository <ArrowRight size={16} /></Link>
            <Link to="/app" className="btn-ghost">View dashboard</Link>
          </div>
        </section>
        <img
          src="/preview.png"
          alt="IssuePilot dashboard"
          onError={(e) => e.currentTarget.remove()}
          className="w-full rounded-xl border border-line shadow-2xl shadow-accent/10"
        />
        <section className="grid gap-4 py-16 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(([Icon, title, text]) => (
            <div key={title} className="card">
              <Icon className="mb-3 text-accent" size={20} />
              <h2 className="font-medium">{title}</h2>
              <p className="mt-1 text-sm text-muted">{text}</p>
            </div>
          ))}
        </section>
        <section className="pb-16 text-center">
          <h2 className="mb-4 text-sm text-muted">Built with</h2>
          <ul className="flex flex-wrap justify-center gap-2">
            {STACK.map((name) => (
              <li key={name} className="rounded-full border border-line px-3 py-1 text-sm">{name}</li>
            ))}
          </ul>
        </section>
        <footer className="border-t border-line py-6 text-center text-sm text-muted">
          IssuePilot. Predictions are suggestions, so check them before acting.
        </footer>
      </div>
    </div>
  );
}
