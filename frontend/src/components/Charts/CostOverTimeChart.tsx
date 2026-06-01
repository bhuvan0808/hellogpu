import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { TimePoint } from "../../api/types";

export default function CostOverTimeChart({ data }: { data: TimePoint[] }) {
  if (!data.length) return <p className="muted">No data yet.</p>;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="costFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#4f9cff" stopOpacity={0.5} />
            <stop offset="100%" stopColor="#4f9cff" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#2a323d" />
        <XAxis dataKey="date" stroke="#9aa7b4" fontSize={11} />
        <YAxis stroke="#9aa7b4" fontSize={11} tickFormatter={(v) => `$${v}`} />
        <Tooltip
          contentStyle={{ background: "#161b22", border: "1px solid #2a323d", borderRadius: 8 }}
          formatter={(v: number) => [`$${v.toFixed(2)}`, "Cost"]}
        />
        <Area type="monotone" dataKey="cost" stroke="#4f9cff" fill="url(#costFill)" strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  );
}
