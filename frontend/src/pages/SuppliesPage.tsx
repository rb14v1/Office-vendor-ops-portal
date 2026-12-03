import { useState, type FormEvent } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { itemApi, restockApi, vendorApi } from "../api/endpoints";
import type { ItemCategory, SupplyItem, SupplyItemInput } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { canRequest, canWrite, isAdmin } from "../auth/permissions";
import ErrorBanner from "../components/ErrorBanner";
import Field from "../components/Field";
import Modal from "../components/Modal";
import Pagination from "../components/Pagination";
import StatusBadge from "../components/StatusBadge";
import { formatINR, statusLabel } from "../lib/format";
import { ALNUM_SPACE_PATTERN, NOT_ALNUM_SPACE, NOT_LETTER, stripDisallowed, UNIT_PATTERN } from "../lib/validation";

const CATEGORIES: ItemCategory[] = ["coffee", "tea", "snacks", "water", "tissues", "cleaning", "other"];
const PAGE_SIZE = 10;

type ItemFormValues = {
  name: string;
  category: ItemCategory | "";
  unit: string;
  vendor_id: string;
  current_stock: string;
  min_threshold: string;
  unit_cost_inr: string;
};

const emptyItem: ItemFormValues = {
  name: "",
  category: "",
  unit: "",
  vendor_id: "",
  current_stock: "",
  min_threshold: "",
  unit_cost_inr: "",
};

function ItemForm({
  initial,
  vendorOptions,
  submitting,
  error,
  onSubmit,
}: {
  initial: ItemFormValues;
  vendorOptions: { id: string; name: string }[];
  submitting: boolean;
  error: unknown;
  onSubmit: (value: SupplyItemInput) => void;
}) {
  const [form, setForm] = useState<ItemFormValues>(initial);
  const set = <K extends keyof ItemFormValues>(key: K, value: ItemFormValues[K]) => setForm((f) => ({ ...f, [key]: value }));

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onSubmit({
      name: form.name.trim(),
      category: form.category as ItemCategory,
      unit: form.unit,
      vendor_id: form.vendor_id,
      current_stock: Number(form.current_stock),
      min_threshold: Number(form.min_threshold),
      unit_cost_inr: Number(form.unit_cost_inr),
    });
  };

  return (
    <form onSubmit={handleSubmit} className="grid gap-4 md:grid-cols-2">
      <Field label="Item name *">
        <input
          className="input"
          required
          minLength={2}
          maxLength={120}
          pattern={ALNUM_SPACE_PATTERN}
          title="Letters, digits and single spaces only. No symbols."
          placeholder="e.g. Hand Wash Refill 1L"
          value={form.name}
          onChange={(e) => set("name", stripDisallowed(e.target.value, NOT_ALNUM_SPACE))}
        />
      </Field>
      <Field label="Category *">
        <select className="input" required value={form.category} onChange={(e) => set("category", e.target.value as ItemCategory)}>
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
      <Field label="Unit *">
        <input
          className="input"
          required
          maxLength={20}
          pattern={UNIT_PATTERN}
          title="Letters only, e.g. pack, can, box, bottle"
          placeholder="e.g. pack"
          value={form.unit}
          onChange={(e) => set("unit", stripDisallowed(e.target.value, NOT_LETTER))}
        />
      </Field>
      <Field label="Assigned vendor *">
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
      <Field label="Current stock *">
        <input type="number" min={0} step={1} className="input" required value={form.current_stock} onChange={(e) => set("current_stock", e.target.value)} />
      </Field>
      <Field label="Reorder threshold *">
        <input type="number" min={0} step={1} className="input" required value={form.min_threshold} onChange={(e) => set("min_threshold", e.target.value)} />
      </Field>
      <Field label="Unit cost (INR) *">
        <input type="number" min={0.01} step="0.01" className="input" required value={form.unit_cost_inr} onChange={(e) => set("unit_cost_inr", e.target.value)} />
      </Field>
      <div className="md:col-span-2">
        <ErrorBanner error={error} />
      </div>
      <div className="flex items-center justify-between md:col-span-2">
        <span className="text-xs text-slate-500">Fields marked * are required.</span>
        <button type="submit" className="btn-primary" disabled={submitting}>
          {submitting ? "Saving..." : "Save item"}
        </button>
      </div>
    </form>
  );
}

export default function SuppliesPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [category, setCategory] = useState("");
  const [lowStockOnly, setLowStockOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState<SupplyItem | null>(null);
  const [actionError, setActionError] = useState<unknown>(null);

  const params = {
    category: category || undefined,
    low_stock: lowStockOnly || undefined,
    page,
    page_size: PAGE_SIZE,
  };

  const items = useQuery({ queryKey: ["items", params], queryFn: () => itemApi.list(params), placeholderData: keepPreviousData });
  const vendors = useQuery({ queryKey: ["vendors", "options"], queryFn: vendorApi.options });
  const openOrders = useQuery({
    queryKey: ["restock-orders", "requested"],
    queryFn: () => restockApi.list({ status: "requested", page_size: 100 }),
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["items"] });
    queryClient.invalidateQueries({ queryKey: ["restock-orders"] });
    queryClient.invalidateQueries({ queryKey: ["analytics"] });
  };

  const raise = useMutation({
    mutationFn: (id: string) => itemApi.raiseRestock(id),
    onSuccess: () => {
      setActionError(null);
      invalidate();
    },
    onError: (error) => setActionError(error),
  });

  const receive = useMutation({
    mutationFn: (id: string) => restockApi.receive(id),
    onSuccess: () => {
      setActionError(null);
      invalidate();
    },
    onError: (error) => setActionError(error),
  });

  const save = useMutation({
    mutationFn: (value: SupplyItemInput) => (editing ? itemApi.update(editing.id, value) : itemApi.create(value)),
    onSuccess: () => {
      setCreating(false);
      setEditing(null);
      invalidate();
    },
  });

  const remove = useMutation({
    mutationFn: (id: string) => itemApi.remove(id),
    onSuccess: () => {
      setActionError(null);
      invalidate();
    },
    onError: (error) => setActionError(error),
  });

  const vendorOptions = vendors.data?.items.map((v) => ({ id: v.id, name: v.name })) ?? [];
  const modalOpen = creating || editing !== null;
  const initial: ItemFormValues = editing
    ? {
        name: editing.name,
        category: editing.category,
        unit: editing.unit,
        vendor_id: editing.vendor_id,
        current_stock: String(editing.current_stock),
        min_threshold: String(editing.min_threshold),
        unit_cost_inr: String(editing.unit_cost_inr),
      }
    : emptyItem;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="page-title">Pantry and office supplies</h1>
        {canWrite(user) && (
          <button
            type="button"
            className="btn-primary"
            onClick={() => {
              save.reset();
              setCreating(true);
            }}
          >
            Add item
          </button>
        )}
      </div>

      <div className="card flex flex-wrap items-end gap-4">
        <Field label="Category">
          <select
            className="input w-48"
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All categories</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {statusLabel(c)}
              </option>
            ))}
          </select>
        </Field>
        <label className="flex items-center gap-2 pb-2 text-sm">
          <input
            type="checkbox"
            checked={lowStockOnly}
            onChange={(e) => {
              setLowStockOnly(e.target.checked);
              setPage(1);
            }}
          />
          Low stock only
        </label>
      </div>

      <ErrorBanner error={items.error ?? actionError} />

      <div className="card overflow-x-auto p-0">
        <table className="min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="th">Item</th>
              <th className="th">Stock</th>
              <th className="th">Status</th>
              <th className="th">On order</th>
              <th className="th text-right">Unit cost</th>
              <th className="th">Vendor</th>
              <th className="th">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {items.data?.items.map((item) => (
              <tr key={item.id}>
                <td className="td font-medium">
                  {item.name}
                  <div className="text-xs text-slate-500">{statusLabel(item.category)}</div>
                </td>
                <td className="td">
                  {item.current_stock} / min {item.min_threshold} {item.unit}
                </td>
                <td className="td">
                  <StatusBadge status={item.stock_status} />
                </td>
                <td className="td">{item.on_order > 0 ? `${item.on_order} ${item.unit}` : "-"}</td>
                <td className="td text-right">{formatINR(item.unit_cost_inr)}</td>
                <td className="td">{item.vendor_name ?? "-"}</td>
                <td className="td">
                  <div className="flex flex-wrap gap-2">
                    {canRequest(user) && (
                      <button
                        type="button"
                        className="btn-primary"
                        disabled={item.on_order > 0 || raise.isPending}
                        onClick={() => raise.mutate(item.id)}
                      >
                        {item.on_order > 0 ? "Restock requested" : "Raise restock"}
                      </button>
                    )}
                    {canWrite(user) && (
                      <button
                        type="button"
                        className="btn-secondary"
                        onClick={() => {
                          save.reset();
                          setEditing(item);
                        }}
                      >
                        Edit
                      </button>
                    )}
                    {isAdmin(user) && (
                      <button type="button" className="btn-danger" onClick={() => remove.mutate(item.id)}>
                        Delete
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
            {items.data?.items.length === 0 && (
              <tr>
                <td className="td text-slate-500" colSpan={7}>
                  No items match these filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {items.data && <Pagination page={page} pageSize={PAGE_SIZE} total={items.data.total} onPageChange={setPage} />}

      <section className="card">
        <h2 className="mb-3 text-sm font-semibold text-slate-700">Open restock orders</h2>
        <ul className="divide-y divide-slate-100">
          {openOrders.data?.items.map((order) => (
            <li key={order.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
              <span>
                {order.quantity} units · {formatINR(order.total_inr)} · requested {new Date(order.requested_at).toLocaleDateString("en-IN")}
              </span>
              {canWrite(user) && (
                <button type="button" className="btn-secondary" disabled={receive.isPending} onClick={() => receive.mutate(order.id)}>
                  Mark received
                </button>
              )}
            </li>
          ))}
          {openOrders.data?.items.length === 0 && <li className="py-3 text-sm text-slate-500">No open restock orders.</li>}
        </ul>
      </section>

      <Modal
        title={editing ? `Edit ${editing.name}` : "Add supply item"}
        open={modalOpen}
        onClose={() => {
          setCreating(false);
          setEditing(null);
        }}
      >
        {modalOpen && (
          <ItemForm
            key={editing?.id ?? "new"}
            initial={initial}
            vendorOptions={vendorOptions}
            submitting={save.isPending}
            error={save.error}
            onSubmit={(value) => save.mutate(value)}
          />
        )}
      </Modal>
    </div>
  );
}
