import { statusLabel } from "../lib/format";

const styles: Record<string, string> = {
  active: "bg-emerald-100 text-emerald-700",
  in_stock: "bg-emerald-100 text-emerald-700",
  paid: "bg-emerald-100 text-emerald-700",
  received: "bg-emerald-100 text-emerald-700",
  completed: "bg-emerald-100 text-emerald-700",
  expiring_soon: "bg-amber-100 text-amber-800",
  low_stock: "bg-amber-100 text-amber-800",
  pending: "bg-amber-100 text-amber-800",
  paused: "bg-slate-200 text-slate-700",
  cancelled: "bg-slate-200 text-slate-700",
  out_of_stock: "bg-rose-100 text-rose-700",
  requested: "bg-sky-100 text-sky-700",
  assigned: "bg-indigo-100 text-indigo-700",
  approved: "bg-indigo-100 text-indigo-700",
};

export default function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${styles[status] ?? "bg-slate-100 text-slate-700"}`}>
      {statusLabel(status)}
    </span>
  );
}
