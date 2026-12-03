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
import {
  ALNUM_SPACE_PATTERN,
  EMPLOYEE_CODE_PATTERN,
  LETTER_SPACE_PATTERN,
  NOT_ALNUM,
  NOT_ALNUM_SPACE,
  NOT_LETTER_SPACE,
  NOT_VEHICLE,
  stripDisallowed,
  todayIso,
  VEHICLE_PATTERN,
} from "../lib/validation";

const SHIFTS: Shift[] = ["morning", "general", "evening", "late_night"];
const STATUSES: RosterStatus[] = ["requested", "assigned", "completed", "cancelled"];
const PAGE_SIZE = 10;

type RosterFormValues = {
  employee_name: string;
  employee_code: string;
  route_zone: string;
  shift: Shift | "";
  shift_start: string;
  pickup_point: string;
  travel_date: string;
  vendor_id: string;
  vehicle_no: string;
};

const emptyRoster: RosterFormValues = {
  employee_name: "",
  employee_code: "",
  route_zone: "",
  shift: "",
  shift_start: "",
  pickup_point: "",
  travel_date: "",
  vendor_id: "",
  vehicle_no: "",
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
  const [form, setForm] = useState<RosterFormValues>(emptyRoster);
  const set = <K extends keyof RosterFormValues>(key: K, value: RosterFormValues[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onSubmit({
      employee_name: form.employee_name.trim(),
      employee_code: form.employee_code,
      route_zone: form.route_zone.trim(),
      shift: form.shift as Shift,
      shift_start: form.shift_start,
      pickup_point: form.pickup_point.trim(),
      travel_date: form.travel_date,
      vendor_id: form.vendor_id || null,
      vehicle_no: form.vehicle_no || null,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="grid gap-4 md:grid-cols-2">
      <Field label="Employee name *">
        <input
          className="input"
          required
          minLength={2}
          maxLength={80}
          pattern={LETTER_SPACE_PATTERN}
          title="Letters and single spaces only. No digits or symbols."
          value={form.employee_name}
          onChange={(e) => set("employee_name", stripDisallowed(e.target.value, NOT_LETTER_SPACE))}
        />
      </Field>
      <Field label="Employee code *">
        <input
          className="input"
          required
          minLength={2}
          maxLength={20}
          pattern={EMPLOYEE_CODE_PATTERN}
          title="2 to 20 letters or digits. No spaces or symbols."
          value={form.employee_code}
          onChange={(e) => set("employee_code", stripDisallowed(e.target.value, NOT_ALNUM))}
        />
      </Field>
      <Field label="Route zone *">
        <input
          className="input"
          required
          minLength={2}
          maxLength={60}
          pattern={LETTER_SPACE_PATTERN}
          title="Letters and single spaces only."
          value={form.route_zone}
          onChange={(e) => set("route_zone", stripDisallowed(e.target.value, NOT_LETTER_SPACE))}
        />
      </Field>
      <Field label="Shift *">
        <select className="input" required value={form.shift} onChange={(e) => set("shift", e.target.value as Shift)}>
          <option value="" disabled>
            Select a shift
          </option>
          {SHIFTS.map((s) => (
            <option key={s} value={s}>
              {statusLabel(s)}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Shift start *">
        <input type="time" className="input" required value={form.shift_start} onChange={(e) => set("shift_start", e.target.value)} />
      </Field>
      <Field label="Travel date *">
        <input
          type="date"
          className="input"
          required
          min={todayIso()}
          title={`Pick ${todayIso()} or a later date`}
          value={form.travel_date}
          onChange={(e) => set("travel_date", e.target.value)}
        />
      </Field>
      <div className="md:col-span-2">
        <Field label="Pickup point *">
          <input
            className="input"
            required
            minLength={3}
            maxLength={150}
            pattern={ALNUM_SPACE_PATTERN}
            title="Letters, digits and single spaces only. No symbols."
            value={form.pickup_point}
            onChange={(e) => set("pickup_point", stripDisallowed(e.target.value, NOT_ALNUM_SPACE))}
          />
        </Field>
      </div>
      <Field label="Cab vendor (optional)">
        <select className="input" value={form.vendor_id} onChange={(e) => set("vendor_id", e.target.value)}>
          <option value="">Not yet assigned</option>
          {cabVendors.map((v) => (
            <option key={v.id} value={v.id}>
              {v.name}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Vehicle number (optional)">
        <input
          className="input"
          maxLength={20}
          pattern={VEHICLE_PATTERN}
          title="Letters, digits and hyphens only, e.g. KA-01-AB-1234"
          value={form.vehicle_no}
          onChange={(e) => set("vehicle_no", stripDisallowed(e.target.value, NOT_VEHICLE))}
        />
      </Field>
      <div className="md:col-span-2">
        <ErrorBanner error={error} />
      </div>
      <div className="flex items-center justify-between md:col-span-2">
        <span className="text-xs text-slate-500">Fields marked * are required.</span>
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
