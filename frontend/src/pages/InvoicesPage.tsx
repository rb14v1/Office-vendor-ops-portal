import { useState, type FormEvent } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { analyticsApi, invoiceApi, vendorApi } from "../api/endpoints";
import type { InvoiceInput, PaymentStatus } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { canWrite } from "../auth/permissions";
import ErrorBanner from "../components/ErrorBanner";
import Field from "../components/Field";
import KpiCard from "../components/KpiCard";
import Modal from "../components/Modal";
import Pagination from "../components/Pagination";
import StatusBadge from "../components/StatusBadge";
import { formatDate, formatINR, statusLabel } from "../lib/format";
import { INVOICE_NUMBER_PATTERN, NOT_INVOICE_NUMBER, stripDisallowed } from "../lib/validation";

const PAYMENT_STATUSES: PaymentStatus[] = ["pending", "approved", "paid"];
const PAGE_SIZE = 10;

type InvoiceFormValues = {
  invoice_number: string;
  vendor_id: string;
  billing_period_start: string;
  billing_period_end: string;
  amount_inr: string;
  due_date: string;
  notes: string;
};

const emptyInvoice: InvoiceFormValues = {
  invoice_number: "",
  vendor_id: "",
  billing_period_start: "",
  billing_period_end: "",
  amount_inr: "",
  due_date: "",
  notes: "",
};

function InvoiceForm({
  vendorOptions,
  submitting,
  error,
  onSubmit,
}: {
  vendorOptions: { id: string; name: string }[];
  submitting: boolean;
  error: unknown;
  onSubmit: (value: InvoiceInput) => void;
}) {
  const [form, setForm] = useState<InvoiceFormValues>(emptyInvoice);
  const set = <K extends keyof InvoiceFormValues>(key: K, value: InvoiceFormValues[K]) => setForm((f) => ({ ...f, [key]: value }));

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onSubmit({
      invoice_number: form.invoice_number,
      vendor_id: form.vendor_id,
      billing_period_start: form.billing_period_start,
      billing_period_end: form.billing_period_end,
      amount_inr: Number(form.amount_inr),
      due_date: form.due_date,
      notes: form.notes.trim() || null,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="grid gap-4 md:grid-cols-2">
      <Field label="Invoice number *">
        <input
          className="input"
          required
          maxLength={40}
          pattern={INVOICE_NUMBER_PATTERN}
          title="3 to 40 characters: letters, digits, and / _ - only. Must start with a letter or digit."
          placeholder="e.g. INV-202612-01"
          value={form.invoice_number}
          onChange={(e) => set("invoice_number", stripDisallowed(e.target.value, NOT_INVOICE_NUMBER))}
        />
      </Field>
      <Field label="Vendor *">
        <select className="input" required value={form.vendor_id} onChange={(e) => set("vendor_id", e.target.value)}>
          <option value="" disabled>
            Select a vendor
          </option>
          {vendorOptions.map((v) => (
            <option key={v.id} value={v.id}>
              {v.name}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Billing period start *">
        <input type="date" className="input" required value={form.billing_period_start} onChange={(e) => set("billing_period_start", e.target.value)} />
      </Field>
      <Field label="Billing period end *">
        <input
          type="date"
          className="input"
          required
          min={form.billing_period_start || undefined}
          value={form.billing_period_end}
          onChange={(e) => set("billing_period_end", e.target.value)}
        />
      </Field>
      <Field label="Amount (INR) *">
        <input type="number" min={0.01} step="0.01" className="input" required value={form.amount_inr} onChange={(e) => set("amount_inr", e.target.value)} />
      </Field>
      <Field label="Due date *">
        <input type="date" className="input" required value={form.due_date} onChange={(e) => set("due_date", e.target.value)} />
      </Field>
      <div className="md:col-span-2">
        <Field label="Notes (optional)">
          <input className="input" maxLength={500} value={form.notes} onChange={(e) => set("notes", e.target.value)} />
        </Field>
      </div>
      <div className="md:col-span-2">
        <ErrorBanner error={error} />
      </div>
      <div className="flex items-center justify-between md:col-span-2">
        <span className="text-xs text-slate-500">Fields marked * are required.</span>
        <button type="submit" className="btn-primary" disabled={submitting}>
          {submitting ? "Logging..." : "Log invoice"}
        </button>
      </div>
    </form>
  );
}

export default function InvoicesPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [paymentStatus, setPaymentStatus] = useState("");
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);

  const params = {
    payment_status: paymentStatus || undefined,
    overdue: overdueOnly || undefined,
    page,
    page_size: PAGE_SIZE,
  };

  const invoices = useQuery({ queryKey: ["invoices", params], queryFn: () => invoiceApi.list(params), placeholderData: keepPreviousData });
  const summary = useQuery({ queryKey: ["analytics", "summary"], queryFn: analyticsApi.summary });
  const vendors = useQuery({ queryKey: ["vendors", "options"], queryFn: vendorApi.options });
  const vendorOptions = (vendors.data?.items ?? []).map((v) => ({ id: v.id, name: v.name }));

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["invoices"] });
    queryClient.invalidateQueries({ queryKey: ["analytics"] });
  };

  const create = useMutation({
    mutationFn: (value: InvoiceInput) => invoiceApi.create(value),
    onSuccess: () => {
      setCreating(false);
      invalidate();
    },
  });

  const transition = useMutation({
    mutationFn: ({ id, next }: { id: string; next: PaymentStatus }) => invoiceApi.updateStatus(id, next),
    onSuccess: invalidate,
  });

  const nextAction: Partial<Record<PaymentStatus, { label: string; next: PaymentStatus }>> = {
    pending: { label: "Approve", next: "approved" },
    approved: { label: "Mark paid", next: "paid" },
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="page-title">Vendor invoices</h1>
        {canWrite(user) && (
          <button
            type="button"
            className="btn-primary"
            onClick={() => {
              create.reset();
              setCreating(true);
            }}
          >
            Log invoice
          </button>
        )}
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <KpiCard label="Billed" value={summary.data ? formatINR(summary.data.total_billed_inr) : "..."} />
        <KpiCard label="Paid" value={summary.data ? formatINR(summary.data.paid_inr) : "..."} />
        <KpiCard label="Outstanding" value={summary.data ? formatINR(summary.data.outstanding_inr) : "..."} />
        <KpiCard label="Overdue" value={summary.data?.overdue_invoices ?? "..."} tone={summary.data && summary.data.overdue_invoices > 0 ? "danger" : "default"} />
      </div>

      <div className="card flex flex-wrap items-end gap-4">
        <Field label="Payment status">
          <select
            className="input w-48"
            value={paymentStatus}
            onChange={(e) => {
              setPaymentStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            {PAYMENT_STATUSES.map((s) => (
              <option key={s} value={s}>
                {statusLabel(s)}
              </option>
            ))}
          </select>
        </Field>
        <label className="flex items-center gap-2 pb-2 text-sm">
          <input
            type="checkbox"
            checked={overdueOnly}
            onChange={(e) => {
              setOverdueOnly(e.target.checked);
              setPage(1);
            }}
          />
          Overdue only
        </label>
      </div>

      <ErrorBanner error={invoices.error ?? transition.error} />

      <div className="card overflow-x-auto p-0">
        <table className="min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="th">Invoice</th>
              <th className="th">Vendor</th>
              <th className="th">Billing period</th>
              <th className="th text-right">Amount</th>
              <th className="th">Due</th>
              <th className="th">Status</th>
              <th className="th">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {invoices.data?.items.map((invoice) => {
              const action = nextAction[invoice.payment_status];
              return (
                <tr key={invoice.id}>
                  <td className="td font-mono text-xs">{invoice.invoice_number}</td>
                  <td className="td">{invoice.vendor_name ?? "-"}</td>
                  <td className="td">
                    {formatDate(invoice.billing_period_start)} to {formatDate(invoice.billing_period_end)}
                  </td>
                  <td className="td text-right">{formatINR(invoice.amount_inr)}</td>
                  <td className="td">
                    {formatDate(invoice.due_date)}
                    {invoice.is_overdue && <div className="text-xs font-medium text-rose-600">Overdue</div>}
                  </td>
                  <td className="td">
                    <StatusBadge status={invoice.payment_status} />
                  </td>
                  <td className="td">
                    {action && canWrite(user) && (
                      <button
                        type="button"
                        className="btn-secondary"
                        disabled={transition.isPending}
                        onClick={() => transition.mutate({ id: invoice.id, next: action.next })}
                      >
                        {action.label}
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
            {invoices.data?.items.length === 0 && (
              <tr>
                <td className="td text-slate-500" colSpan={7}>
                  No invoices match these filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {invoices.data && <Pagination page={page} pageSize={PAGE_SIZE} total={invoices.data.total} onPageChange={setPage} />}

      <Modal title="Log vendor invoice" open={creating} onClose={() => setCreating(false)}>
        {creating && (
          <InvoiceForm
            vendorOptions={vendorOptions}
            submitting={create.isPending}
            error={create.error}
            onSubmit={(value) => create.mutate(value)}
          />
        )}
      </Modal>
    </div>
  );
}
