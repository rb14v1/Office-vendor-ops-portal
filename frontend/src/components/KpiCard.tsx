interface KpiCardProps {
  label: string;
  value: string | number;
  hint?: string;
  tone?: "default" | "warn" | "danger";
}

const toneClass = {
  default: "text-slate-900",
  warn: "text-amber-600",
  danger: "text-rose-600",
};

export default function KpiCard({ label, value, hint, tone = "default" }: KpiCardProps) {
  return (
    <div className="card">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-2 text-2xl font-semibold ${toneClass[tone]}`}>{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}
