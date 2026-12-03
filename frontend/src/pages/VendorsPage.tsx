import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { vendorApi } from "../api/endpoints";
import type { SlaStatus, Vendor, VendorCategory, VendorInput } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { canWrite } from "../auth/permissions";
import ErrorBanner from "../components/ErrorBanner";
import Field from "../components/Field";
import Modal from "../components/Modal";
import Pagination from "../components/Pagination";
import StatusBadge from "../components/StatusBadge";
import { formatDate, statusLabel } from "../lib/format";

const CATEGORIES: VendorCategory[] = ["catering", "pantry", "cab_transport", "housekeeping", "it_facility"];
const SLA_STATUSES: SlaStatus[] = ["active", "expiring_soon", "paused"];
const PAGE_SIZE = 10;

export const VENDOR_NAME_PATTERN = "[A-Za-z0-9]+( [A-Za-z0-9]+)*";
export const PERSON_NAME_PATTERN = "[A-Za-z]+( [A-Za-z]+)*";
export const PHONE_PATTERN = "[0-9]{10}";

type VendorFormValues = Omit<VendorInput, "rating" | "category" | "sla_status"> & {
  category: VendorCategory | "";
  sla_status: SlaStatus | "";
  rating: string;
};

const emptyVendor: VendorFormValues = {
  name: "",
  category: "",
  sla_status: "",
  renewal_date: "",
  contact_name: "",
  contact_phone: "",
  contact_email: "",
  rating: "",
};

const todayIso = () => new Date().toISOString().slice(0, 10);

export const stripDisallowed = (value: string, disallowed: RegExp) => value.replace(disallowed, "").replace(/ {2,}/g, " ");

function VendorForm({
  initial,
  minRenewal,
  submitting,
  error,
  onSubmit,
}: {
  initial: VendorFormValues;
  minRenewal: string;
  submitting: boolean;
  error: unknown;
  onSubmit: (value: VendorInput) => void;
}) {
  const [form, setForm] = useState<VendorFormValues>(initial);
  const set = <K extends keyof VendorFormValues>(key: K, value: VendorFormValues[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onSubmit({
      name: form.name.trim(),
      category: form.category as VendorCategory,
      sla_status: form.sla_status as SlaStatus,
      renewal_date: form.renewal_date,
      contact_name: form.contact_name.trim(),
      contact_phone: form.contact_phone,
      contact_email: form.contact_email.trim(),
      rating: form.rating === "" ? null : Number(form.rating),
    });
  };

  return (
    <form onSubmit={handleSubmit} className="grid gap-4 md:grid-cols-2">
      <Field label="Vendor name *">
        <input
          className="input"
          required
          minLength={2}
          maxLength={120}
          pattern={VENDOR_NAME_PATTERN}
          title="Letters, digits and single spaces only. No symbols."
          placeholder="e.g. Techbridge IT Facility Pvt Ltd"
          value={form.name}
          onChange={(e) => set("name", stripDisallowed(e.target.value, /[^A-Za-z0-9 ]/g))}
        />
      </Field>
      <Field label="Category *">
        <select className="input" required value={form.category} onChange={(e) => set("category", e.target.value as VendorCategory)}>
          <option value="" disabled>
            Select a category
          </option>
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {statusLabel(c)}
            </option>
          ))}
        </select>
      </Field>
      <Field label="SLA status *">
        <select className="input" required value={form.sla_status} onChange={(e) => set("sla_status", e.target.value as SlaStatus)}>
          <option value="" disabled>
            Select a status
          </option>
          {SLA_STATUSES.map((s) => (
            <option key={s} value={s}>
              {statusLabel(s)}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Contract renewal date *">
        <input
          type="date"
          className="input"
          required
          min={minRenewal}
          title={`Pick ${minRenewal} or a later date`}
          value={form.renewal_date}
          onChange={(e) => set("renewal_date", e.target.value)}
        />
      </Field>
      <Field label="Primary contact name *">
        <input
          className="input"
          required
          minLength={2}
          maxLength={80}
          pattern={PERSON_NAME_PATTERN}
          title="Letters and single spaces only. No digits or symbols."
          value={form.contact_name}
          onChange={(e) => set("contact_name", stripDisallowed(e.target.value, /[^A-Za-z ]/g))}
        />
      </Field>
      <Field label="Contact phone (10 digits) *">
        <input
          type="tel"
          inputMode="numeric"
          className="input"
          required
          pattern={PHONE_PATTERN}
          maxLength={10}
          title="Exactly 10 digits, no spaces, no +91"
          value={form.contact_phone}
          onChange={(e) => set("contact_phone", e.target.value.replace(/\D/g, ""))}
        />
      </Field>
      <Field label="Contact email (.in, .com or .org) *">
        <input
          type="email"
          className="input"
          required
          pattern="[^@\s]+@[^@\s]+\.([iI][nN]|[cC][oO][mM]|[oO][rR][gG])"
          title="Email must end in .in, .com or .org"
          value={form.contact_email}
          onChange={(e) => set("contact_email", e.target.value)}
        />
      </Field>
      <Field label="Rating (0 to 5, optional)">
        <input
          type="number"
          step="0.1"
          min={0}
          max={5}
          className="input"
          value={form.rating}
          onChange={(e) => set("rating", e.target.value)}
        />
      </Field>
      <div className="md:col-span-2">
        <ErrorBanner error={error} />
      </div>
      <div className="flex items-center justify-between md:col-span-2">
        <span className="text-xs text-slate-500">Fields marked * are required.</span>
        <button type="submit" className="btn-primary" disabled={submitting}>
          {submitting ? "Saving..." : "Save vendor"}
        </button>
      </div>
    </form>
  );
}

export default function VendorsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [slaStatus, setSlaStatus] = useState("");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<Vendor | null>(null);
  const [creating, setCreating] = useState(false);

  const params = {
    q: q || undefined,
    category: category || undefined,
    sla_status: slaStatus || undefined,
    page,
    page_size: PAGE_SIZE,
  };

  const vendors = useQuery({
    queryKey: ["vendors", params],
    queryFn: () => vendorApi.list(params),
    placeholderData: keepPreviousData,
  });

  const save = useMutation({
    mutationFn: (value: VendorInput) => (editing ? vendorApi.update(editing.id, value) : vendorApi.create(value)),
    onSuccess: () => {
      setCreating(false);
      setEditing(null);
      queryClient.invalidateQueries({ queryKey: ["vendors"] });
    },
  });

  const resetPage = <T,>(setter: (v: T) => void) => (value: T) => {
    setter(value);
    setPage(1);
  };

  const modalOpen = creating || editing !== null;
  const today = todayIso();
  const initial: VendorFormValues = editing
    ? {
        name: editing.name,
        category: editing.category,
        sla_status: editing.sla_status,
        renewal_date: editing.renewal_date,
        contact_name: editing.contact_name,
        contact_phone: editing.contact_phone,
        contact_email: editing.contact_email,
        rating: editing.rating === null ? "" : String(editing.rating),
      }
    : emptyVendor;
  const minRenewal = editing && editing.renewal_date < today ? editing.renewal_date : today;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="page-title">Vendor directory</h1>
        {canWrite(user) && (
          <button
            type="button"
            className="btn-primary"
            onClick={() => {
              save.reset();
              setCreating(true);
            }}
          >
            Add vendor
          </button>
        )}
      </div>

      <div className="card grid gap-3 md:grid-cols-4">
        <Field label="Search name or contact">
          <input className="input" placeholder="e.g. Techbridge" value={q} onChange={(e) => resetPage(setQ)(e.target.value)} />
        </Field>
        <Field label="Category">
          <select className="input" value={category} onChange={(e) => resetPage(setCategory)(e.target.value)}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {statusLabel(c)}
              </option>
            ))}
          </select>
        </Field>
        <Field label="SLA status">
          <select className="input" value={slaStatus} onChange={(e) => resetPage(setSlaStatus)(e.target.value)}>
            <option value="">All statuses</option>
            {SLA_STATUSES.map((s) => (
              <option key={s} value={s}>
                {statusLabel(s)}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <ErrorBanner error={vendors.error} />

      <div className="card overflow-x-auto p-0">
        <table className="min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="th">Vendor</th>
              <th className="th">Category</th>
              <th className="th">SLA</th>
              <th className="th">Renewal</th>
              <th className="th">Contact</th>
              <th className="th">Rating</th>
              <th className="th">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {vendors.data?.items.map((vendor) => (
              <tr key={vendor.id}>
                <td className="td font-medium">
                  <Link to={`/vendors/${vendor.id}`} className="text-indigo-600 hover:underline">
                    {vendor.name}
                  </Link>
                </td>
                <td className="td">{statusLabel(vendor.category)}</td>
                <td className="td">
                  <StatusBadge status={vendor.sla_status} />
                </td>
                <td className="td">{formatDate(vendor.renewal_date)}</td>
                <td className="td">
                  {vendor.contact_name}
                  <div className="text-xs text-slate-500">{vendor.contact_phone}</div>
                </td>
                <td className="td">{vendor.rating === null ? "-" : vendor.rating.toFixed(1)}</td>
                <td className="td">
                  {canWrite(user) && (
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => {
                        save.reset();
                        setEditing(vendor);
                      }}
                    >
                      Edit
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {vendors.data?.items.length === 0 && (
              <tr>
                <td className="td text-slate-500" colSpan={7}>
                  No vendors match these filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {vendors.data && <Pagination page={page} pageSize={PAGE_SIZE} total={vendors.data.total} onPageChange={setPage} />}

      <Modal
        title={editing ? `Edit ${editing.name}` : "Add vendor"}
        open={modalOpen}
        onClose={() => {
          setCreating(false);
          setEditing(null);
        }}
      >
        {modalOpen && (
          <VendorForm
            key={editing?.id ?? "new"}
            initial={initial}
            minRenewal={minRenewal}
            submitting={save.isPending}
            error={save.error}
            onSubmit={(value) => save.mutate(value)}
          />
        )}
      </Modal>
    </div>
  );
}
