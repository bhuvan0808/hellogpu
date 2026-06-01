interface Props {
  label: string;
  value: string;
  sub?: string;
  testId?: string;
}

export default function MetricCard({ label, value, sub, testId }: Props) {
  return (
    <div className="card metric" data-testid={testId}>
      <div className="label">{label}</div>
      <div className="value">{value}</div>
      {sub && <div className="sub">{sub}</div>}
    </div>
  );
}
