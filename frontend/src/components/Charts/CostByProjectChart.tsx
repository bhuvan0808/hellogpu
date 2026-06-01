import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { NamedValue } from "../../api/types";

const COLORS = ["#4f9cff", "#21c08b", "#ffb020", "#ff5c5c", "#a78bfa"];

export default function CostByProjectChart({ data }: { data: NamedValue[] }) {
  if (!data.length) return <p className="muted">No data yet.</p>;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#2a323d" />
        <XAxis dataKey="name" stroke="#9aa7b4" fontSize={11} interval={0} angle={-12} textAnchor="end" height={50} />
        <YAxis stroke="#9aa7b4" fontSize={11} tickFormatter={(v) => `$${v}`} />
        <Tooltip
          cursor={{ fill: "rgba(255,255,255,0.04)" }}
          contentStyle={{ background: "#161b22", border: "1px solid #2a323d", borderRadius: 8 }}
          formatter={(v: number) => [`$${v.toFixed(2)}`, "Spend"]}
        />
        <Bar dataKey="value" radius={[6, 6, 0, 0]}>
          {data.map((_, i) => (
            <Cell key={i} fill={COLORS[i % COLORS.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
