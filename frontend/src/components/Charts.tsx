import { Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const axis = { stroke: "var(--muted)", fontSize: 12, tickLine: false } as const;
const tooltip = { contentStyle: { background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 8 } };

export function CountBars({ title, counts, order }: { title: string; counts: Record<string, number>; order: string[] }) {
  const data = order.map((name) => ({ name, issues: counts[name] ?? 0 }));
  return (
    <section className="card">
      <h2 className="mb-4 font-medium">{title}</h2>
      <ResponsiveContainer width="100%" height={240}>
        <BarChart data={data} margin={{ left: -20 }}>
          <CartesianGrid stroke="var(--line)" vertical={false} />
          <XAxis dataKey="name" {...axis} interval={0} tick={{ fontSize: 11 }} />
          <YAxis allowDecimals={false} {...axis} />
          <Tooltip cursor={{ fill: "var(--line)", opacity: 0.4 }} {...tooltip} />
          <Bar dataKey="issues" fill="var(--accent)" radius={[6, 6, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </section>
  );
}

export function Trend({ data }: { data: { month: string; opened: number; closed: number }[] }) {
  return (
    <section className="card">
      <h2 className="mb-1 font-medium">Issue trends</h2>
      <p className="mb-4 text-xs text-muted">Opened and closed per month, for imported issues only.</p>
      <ResponsiveContainer width="100%" height={260}>
        <AreaChart data={data} margin={{ left: -20 }}>
          <CartesianGrid stroke="var(--line)" vertical={false} />
          <XAxis dataKey="month" {...axis} />
          <YAxis allowDecimals={false} {...axis} />
          <Tooltip {...tooltip} />
          <Legend />
          <Area dataKey="opened" stroke="#7c7cf8" fill="#7c7cf8" fillOpacity={0.2} isAnimationActive={false} />
          <Area dataKey="closed" stroke="#10b981" fill="#10b981" fillOpacity={0.15} isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </section>
  );
}
