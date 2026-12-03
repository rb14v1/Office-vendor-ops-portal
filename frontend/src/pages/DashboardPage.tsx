import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyticsApi } from "../api/endpoints";
import ErrorBanner from "../components/ErrorBanner";
import KpiCard from "../components/KpiCard";
import { formatINR, statusLabel } from "../lib/format";

export default function DashboardPage() {
  const summary = useQuery({ queryKey: ["analytics", "summary"], queryFn: analyticsApi.summary });
  const byCategory = useQuery({ queryKey: ["analytics", "category"], queryFn: analyticsApi.byCategory });
  const monthly = useQuery({ queryKey: ["analytics", "monthly", 12], queryFn: () => analyticsApi.monthly(12) });
  const topVendors = useQuery({ queryKey: ["analytics", "top-vendors", 5], queryFn: () => analyticsApi.topVendors(5) });

  const s = summary.data;
  const money = (value: number | undefined) => (value === undefined ? "..." : formatINR(value));

  return (
    <div className="space-y-6">
      <h1 className="page-title">Dashboard</h1>
      <ErrorBanner error={summary.error} />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <KpiCard label="Total billed" value={money(s?.total_billed_inr)} hint={`${s?.invoice_count ?? 0} invoices`} />
        <KpiCard label="Outstanding" value={money(s?.outstanding_inr)} hint={`${money(s?.paid_inr)} paid`} />
        <KpiCard
          label="Overdue invoices"
          value={s?.overdue_invoices ?? "..."}
          tone={s && s.overdue_invoices > 0 ? "danger" : "default"}
        />
        <KpiCard
          label="Low-stock items"
          value={s?.low_stock_items ?? "..."}
          hint={`${s?.open_restock_requests ?? 0} restocks in progress`}
          tone={s && s.low_stock_items > 0 ? "warn" : "default"}
        />
        <KpiCard label="Open cab rosters" value={s?.open_rosters ?? "..."} />
        <KpiCard
          label="Vendors"
          value={s?.active_vendors ?? "..."}
          hint={`${s?.expiring_vendors ?? 0} expiring soon`}
          tone={s && s.expiring_vendors > 0 ? "warn" : "default"}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card h-80">
          <h2 className="mb-2 text-sm font-semibold text-slate-700">Spend by vendor category</h2>
          <ResponsiveContainer width="100%" height="90%">
            <BarChart data={byCategory.data ?? []}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="category" tickFormatter={(v: string) => statusLabel(v)} fontSize={12} />
              <YAxis tickFormatter={(v: number) => formatINR(v)} width={110} fontSize={11} />
              <Tooltip formatter={(v) => formatINR(Number(v))} />
              <Bar dataKey="total_inr" name="Spend" fill="#4f46e5" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </section>

        <section className="card h-80">
          <h2 className="mb-2 text-sm font-semibold text-slate-700">Monthly spend trend</h2>
          <ResponsiveContainer width="100%" height="90%">
            <LineChart data={monthly.data ?? []}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="month" fontSize={12} />
              <YAxis tickFormatter={(v: number) => formatINR(v)} width={110} fontSize={11} />
              <Tooltip formatter={(v) => formatINR(Number(v))} />
              <Line type="monotone" dataKey="total_inr" name="Spend" stroke="#4f46e5" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </section>
      </div>

      <section className="card">
        <h2 className="mb-3 text-sm font-semibold text-slate-700">Top vendors by billed amount</h2>
        <table className="min-w-full divide-y divide-slate-200">
          <thead>
            <tr>
              <th className="th">Vendor</th>
              <th className="th">Invoices</th>
              <th className="th text-right">Billed</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(topVendors.data ?? []).map((row) => (
              <tr key={row.vendor_id}>
                <td className="td">{row.vendor_name}</td>
                <td className="td">{row.invoice_count}</td>
                <td className="td text-right">{formatINR(row.total_inr)}</td>
              </tr>
            ))}
            {topVendors.data?.length === 0 && (
              <tr>
                <td className="td text-slate-500" colSpan={3}>
                  No invoices yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>
    </div>
  );
}
