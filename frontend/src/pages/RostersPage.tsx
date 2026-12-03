import { useState, type FormEvent } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { rosterApi, vendorApi } from "../api/endpoints";
import type { Roster, RosterInput, RosterStatus, Shift } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { canRequest, canWrite } from "../auth/permissions";
import ErrorBanner from "../components/ErrorBanner";
import Field from "../components/Field";
import Modal from "../components/Modal";
import Pagination from "../components/Pagination";
import StatusBadge from "../components/StatusBadge";
import { formatDate, statusLabel } from "../lib/format";

const SHIFTS: Shift[] = ["morning", "general", "evening", "late_night"];
const STATUSES: RosterStatus[] = ["requested", "assigned", "completed", "cancelled"];
const PAGE_SIZE = 10;

const emptyRoster: RosterInput = {
  employee_name: "",
  employee_code: "",
  route_zone: "",
  shift: "late_night",
  shift_start: "22:30",
  pickup_point: "",
  travel_date: new Date().toISOString().slice(0, 10),
  vendor_id: null,
  vehicle_no: null,
};

function RosterForm({
  cabVendors,
  submitting,
  error,
  onSubmit,
}: {
  cabVendors: { id: string; name: string }[];
  submitting: boolean;
  error: unknown;
  onSubmit: (value: RosterInput) => void;
}) {
  const [form, setForm] = useState<RosterInput>(emptyRoster);
  const set = <K extends keyof RosterInput>(key: K, value: RosterInput[K]) => setForm((f) => ({ ...f, [key]: value }));
  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onSubmit({ ...form, vendor_id: form.vendor_id || null, vehicle_no: form.vehicle_no || null });
  };

  return (
    <form onSubmit={handleSubmit} className="grid gap-4 md:grid-cols-2">
      <Field label="Employee name">
        <input className="input" minLength={2} required value={form.employee_name} onChange={(e) => set("employee_name", e.target.value)} />
      </Field>
      <Field label="Employee code">
        <input className="input" minLength={2} required value={form.employee_code} onChange={(e) => set("employee_code", e.target.value)} />
      </Field>
      <Field label="Route zone">
        <input className="input" minLength={2} required value={form.route_zone} onChange={(e) => set("route_zone", e.target.value)} />
      </Field>
      <Field label="Shift">
        <select className="input" value={form.shift} onChange={(e) => set("shift", e.target.value as Shift)}>
          {SHIFTS.map((s) => (
            <option key={s} value={s}>
              {statusLabel(s)}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Shift start">
        <input type="time" className="input" required value={form.shift_start} onChange={(e) => set("shift_start", e.target.value)} />
      </Field>
      <Field label="Travel date">
        <input type="date" className="input" required value={form.travel_date} onChange={(e) => set("travel_date", e.target.value)} />
      </Field>
      <div className="md:col-span-2">
        <Field label="Pickup point">
          <input className="input" minLength={3} required value={form.pickup_point} onChange={(e) => set("pickup_point", e.target.value)} />
        </Field>
      </div>
      <Field label="Preferred cab vendor (optional)">
        <select className="input" value={form.vendor_id ?? ""} onChange={(e) => set("vendor_id", e.target.value || null)}>
          <option value="">Not yet assigned</option>
          {cabVendors.map((v) => (
            <option key={v.id} value={v.id}>
              {v.name}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Vehicle number (optional)">
        <input className="input" maxLength={20} value={form.vehicle_no ?? ""} onChange={(e) => set("vehicle_no", e.target.value)} />
      </Field>
      <div className="md:col-span-2">
        <ErrorBanner error={error} />
      </div>
      <div className="flex justify-end md:col-span-2">
        <button type="submit" className="btn-primary" disabled={submitting}>
          {submitting ? "Submitting..." : "Submit request"}
        </button>
      </div>
    </form>
  );
}

function RosterRowActions({
  roster,
  cabVendors,
  onUpdate,
  busy,
}: {
  roster: Roster;
  cabVendors: { id: string; name: string }[];
  onUpdate: (body: { status: RosterStatus; vendor_id?: string }) => void;
  busy: boolean;
}) {
  const [vendorId, setVendorId] = useState("");
  if (roster.status === "requested") {
    return (
      <div className="flex flex-wrap items-center gap-2">
        <select className="input w-44" aria-label="Assign cab vendor" value={vendorId} onChange={(e) => setVendorId(e.target.value)}>
          <option value="">Choose vendor</option>
          {cabVendors.map((v) => (
            <option key={v.id} value={v.id}>
              {v.name}
            </option>
          ))}
        </select>
        <button type="button" className="btn-primary" disabled={busy || !vendorId} onClick={() => onUpdate({ status: "assigned", vendor_id: vendorId })}>
          Assign
        </button>
        <button type="button" className="btn-secondary" disabled={busy} onClick={() => onUpdate({ status: "cancelled" })}>
          Cancel
        </button>
      </div>
    );
  }
  if (roster.status === "assigned") {
    return (
      <div className="flex gap-2">
        <button type="button" className="btn-primary" disabled={busy} onClick={() => onUpdate({ status: "completed" })}>
          Complete
        </button>
        <button type="button" className="btn-secondary" disabled={busy} onClick={() => onUpdate({ status: "cancelled" })}>
          Cancel
        </button>
      </div>
    );
  }
  return <span className="text-xs text-slate-500">No actions</span>;
}

export default function RostersPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [shift, setShift] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);

  const params = {
    date_from: dateFrom || undefined,
    date_to: dateTo || undefined,
    shift: shift || undefined,
    status: status || undefined,
    page,
    page_size: PAGE_SIZE,
  };

  const rosters = useQuery({ queryKey: ["rosters", params], queryFn: () => rosterApi.list(params), placeholderData: keepPreviousData });
  const vendors = useQuery({ queryKey: ["vendors", "options"], queryFn: vendorApi.options });
  const cabVendors = (vendors.data?.items ?? []).filter((v) => v.category === "cab_transport").map((v) => ({ id: v.id, name: v.name }));

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["rosters"] });
    queryClient.invalidateQueries({ queryKey: ["analytics"] });
  };

  const create = useMutation({
    mutationFn: (value: RosterInput) => rosterApi.create(value),
    onSuccess: () => {
      setCreating(false);
      invalidate();
    },
  });

  const update = useMutation({
    mutationFn: ({ id, body }: { id: string; body: { status: RosterStatus; vendor_id?: string } }) =>
      rosterApi.updateStatus(id, body),
    onSuccess: invalidate,
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="page-title">Cab and shift rosters</h1>
        {canRequest(user) && (
          <button
            type="button"
            className="btn-primary"
            onClick={() => {
              create.reset();
              setCreating(true);
            }}
          >
            New roster request
          </button>
        )}
      </div>

      <div className="card grid gap-3 md:grid-cols-4">
        <Field label="From date">
          <input type="date" className="input" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1); }} />
        </Field>
        <Field label="To date">
          <input type="date" className="input" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1); }} />
        </Field>
        <Field label="Shift">
          <select className="input" value={shift} onChange={(e) => { setShift(e.target.value); setPage(1); }}>
            <option value="">All shifts</option>
            {SHIFTS.map((s) => (
              <option key={s} value={s}>
                {statusLabel(s)}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Status">
          <select className="input" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {statusLabel(s)}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <ErrorBanner error={rosters.error ?? update.error} />

      <div className="card overflow-x-auto p-0">
        <table className="min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="th">Date</th>
              <th className="th">Shift</th>
              <th className="th">Employee</th>
              <th className="th">Route and pickup</th>
              <th className="th">Vendor and vehicle</th>
              <th className="th">Status</th>
              <th className="th">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rosters.data?.items.map((roster) => {
              const vendorName = cabVendors.find((v) => v.id === roster.vendor_id)?.name ?? "Unassigned";
              return (
                <tr key={roster.id}>
                  <td className="td">{formatDate(roster.travel_date)}</td>
                  <td className="td">
                    {statusLabel(roster.shift)}
                    <div className="text-xs text-slate-500">{roster.shift_start}</div>
                  </td>
                  <td className="td">
                    {roster.employee_name}
                    <div className="text-xs text-slate-500">{roster.employee_code}</div>
                  </td>
                  <td className="td">
                    {roster.route_zone}
                    <div className="text-xs text-slate-500">{roster.pickup_point}</div>
                  </td>
                  <td className="td">
                    {vendorName}
                    <div className="text-xs text-slate-500">{roster.vehicle_no ?? "No vehicle yet"}</div>
                  </td>
                  <td className="td">
                    <StatusBadge status={roster.status} />
                  </td>
                  <td className="td">
                    {canWrite(user) ? (
                      <RosterRowActions
                        roster={roster}
                        cabVendors={cabVendors}
                        busy={update.isPending}
                        onUpdate={(body) => update.mutate({ id: roster.id, body })}
                      />
                    ) : (
                      <span className="text-xs text-slate-500">View only</span>
                    )}
                  </td>
                </tr>
              );
            })}
            {rosters.data?.items.length === 0 && (
              <tr>
                <td className="td text-slate-500" colSpan={7}>
                  No rosters match these filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {rosters.data && <Pagination page={page} pageSize={PAGE_SIZE} total={rosters.data.total} onPageChange={setPage} />}

      <Modal title="New roster request" open={creating} onClose={() => setCreating(false)}>
        {creating && (
          <RosterForm
            cabVendors={cabVendors}
            submitting={create.isPending}
            error={create.error}
            onSubmit={(value) => create.mutate(value)}
          />
        )}
      </Modal>
    </div>
  );
}
