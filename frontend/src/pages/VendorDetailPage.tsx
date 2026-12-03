import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { vendorApi } from "../api/endpoints";
import ErrorBanner from "../components/ErrorBanner";
import KpiCard from "../components/KpiCard";
import StatusBadge from "../components/StatusBadge";
import { formatDate, formatINR, statusLabel } from "../lib/format";

export default function VendorDetailPage() {
  const { id = "" } = useParams();
  const detail = useQuery({ queryKey: ["vendors", "detail", id], queryFn: () => vendorApi.detail(id), enabled: !!id });

  if (detail.isLoading) return <p className="text-sm text-slate-500">Loading vendor...</p>;
  if (detail.error || !detail.data) {
    return (
      <div className="space-y-4">
        <ErrorBanner error={detail.error ?? new Error("Vendor not found")} />
        <Link to="/vendors" className="text-indigo-600 underline">
          Back to vendors
        </Link>
      </div>
    );
  }

  const { vendor, invoices, rosters, restock_orders: restocks, items, total_billed_inr: billed } = detail.data;
  const openInvoices = invoices.filter((i) => i.payment_status !== "paid").length;

  return (
    <div className="space-y-6">
      <div>
        <Link to="/vendors" className="text-sm text-indigo-600 underline">
          Back to vendors
        </Link>
        <h1 className="page-title mt-2">{vendor.name}</h1>
        <p className="text-sm text-slate-600">
          {statusLabel(vendor.category)} · Contact {vendor.contact_name} · {vendor.contact_phone} · {vendor.contact_email}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <KpiCard label="Total billed" value={formatINR(billed)} />
        <KpiCard label="Open invoices" value={openInvoices} />
        <KpiCard label="Cab rosters" value={rosters.length} hint="Most recent 20 shown" />
        <div className="card">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">SLA and renewal</p>
          <div className="mt-2">
            <StatusBadge status={vendor.sla_status} />
          </div>
          <p className="mt-2 text-xs text-slate-500">Renews {formatDate(vendor.renewal_date)} · Rating {vendor.rating === null ? "-" : vendor.rating.toFixed(1)}</p>
        </div>
      </div>

      <section className="card overflow-x-auto p-0">
        <h2 className="px-5 pt-5 text-sm font-semibold text-slate-700">Invoices</h2>
        <table className="mt-3 min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="th">Number</th>
              <th className="th">Period</th>
              <th className="th text-right">Amount</th>
              <th className="th">Due</th>
              <th className="th">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {invoices.map((invoice) => (
              <tr key={invoice.id}>
                <td className="td font-mono text-xs">{invoice.invoice_number}</td>
                <td className="td">
                  {formatDate(invoice.billing_period_start)} to {formatDate(invoice.billing_period_end)}
                </td>
                <td className="td text-right">{formatINR(invoice.amount_inr)}</td>
                <td className="td">{formatDate(invoice.due_date)}</td>
                <td className="td">
                  <StatusBadge status={invoice.payment_status} />
                  {invoice.is_overdue && <span className="ml-2 text-xs font-medium text-rose-600">Overdue</span>}
                </td>
              </tr>
            ))}
            {invoices.length === 0 && (
              <tr>
                <td className="td text-slate-500" colSpan={5}>
                  No invoices linked to this vendor.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      <section className="card overflow-x-auto p-0">
        <h2 className="px-5 pt-5 text-sm font-semibold text-slate-700">Cab rosters</h2>
        <table className="mt-3 min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="th">Date</th>
              <th className="th">Shift</th>
              <th className="th">Employee</th>
              <th className="th">Route</th>
              <th className="th">Vehicle</th>
              <th className="th">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rosters.map((roster) => (
              <tr key={roster.id}>
                <td className="td">{formatDate(roster.travel_date)}</td>
                <td className="td">
                  {statusLabel(roster.shift)} · {roster.shift_start}
                </td>
                <td className="td">{roster.employee_name}</td>
                <td className="td">{roster.route_zone}</td>
                <td className="td">{roster.vehicle_no ?? "-"}</td>
                <td className="td">
                  <StatusBadge status={roster.status} />
                </td>
              </tr>
            ))}
            {rosters.length === 0 && (
              <tr>
                <td className="td text-slate-500" colSpan={6}>
                  No rosters linked to this vendor.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      <section className="card overflow-x-auto p-0">
        <h2 className="px-5 pt-5 text-sm font-semibold text-slate-700">Supplies and restock orders</h2>
        <div className="grid gap-6 p-5 lg:grid-cols-2">
          <div>
            <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-slate-500">Supplied items</h3>
            <ul className="space-y-2 text-sm">
              {items.map((item) => (
                <li key={item.id} className="flex items-center justify-between">
                  <span>{item.name}</span>
                  <StatusBadge status={item.stock_status} />
                </li>
              ))}
              {items.length === 0 && <li className="text-slate-500">No supply items linked.</li>}
            </ul>
          </div>
          <div>
            <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-slate-500">Restock orders</h3>
            <ul className="space-y-2 text-sm">
              {restocks.map((order) => (
                <li key={order.id} className="flex items-center justify-between">
                  <span>
                    {order.quantity} units · {formatINR(order.total_inr)}
                  </span>
                  <StatusBadge status={order.status} />
                </li>
              ))}
              {restocks.length === 0 && <li className="text-slate-500">No restock orders yet.</li>}
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}
