import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import type { ReactElement } from "react";
import type { AuthState } from "../auth/AuthContext";
import { AuthContext } from "../auth/AuthContext";
import type { User } from "../api/types";
import InvoicesPage from "./InvoicesPage";
import RostersPage from "./RostersPage";
import SuppliesPage from "./SuppliesPage";

const emptyPage = { items: [], total: 0, page: 1, page_size: 10 };

vi.mock("../api/endpoints", () => ({
  vendorApi: {
    options: vi.fn().mockResolvedValue({
      items: [{ id: "v1", name: "Namma Cab Connect", category: "cab_transport" }],
      total: 1,
      page: 1,
      page_size: 100,
    }),
  },
  rosterApi: { list: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 }) },
  itemApi: { list: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 }) },
  restockApi: { list: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 100 }) },
  invoiceApi: { list: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 }) },
  analyticsApi: {
    summary: vi.fn().mockResolvedValue({
      total_billed_inr: 0,
      paid_inr: 0,
      outstanding_inr: 0,
      invoice_count: 0,
      overdue_invoices: 0,
      active_vendors: 0,
      expiring_vendors: 0,
      low_stock_items: 0,
      open_restock_requests: 0,
      open_rosters: 0,
    }),
  },
}));

const admin: User = { id: "1", name: "Asha Rao", email: "admin@vendorops.in", role: "admin", created_at: "2026-01-01" };

function renderPage(page: ReactElement) {
  const auth: AuthState = { user: admin, loading: false, setSession: vi.fn(), logout: vi.fn() };
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={queryClient}>
      <AuthContext.Provider value={auth}>
        <MemoryRouter>{page}</MemoryRouter>
      </AuthContext.Provider>
    </QueryClientProvider>
  );
}

async function open(buttonName: string) {
  await userEvent.click(await screen.findByRole("button", { name: buttonName }));
  return within(screen.getByRole("dialog"));
}

describe("New roster request form", () => {
  it("marks the required fields and leaves cab vendor and vehicle optional", async () => {
    renderPage(<RostersPage />);
    const dialog = await open("New roster request");
    for (const label of [
      "Employee name *",
      "Employee code *",
      "Route zone *",
      "Shift *",
      "Shift start *",
      "Travel date *",
      "Pickup point *",
    ]) {
      expect(dialog.getByLabelText(label)).toBeRequired();
    }
    expect(dialog.getByLabelText("Cab vendor (optional)")).not.toBeRequired();
    expect(dialog.getByLabelText("Vehicle number (optional)")).not.toBeRequired();
  });

  it("starts with no shift, time or date filled in", async () => {
    renderPage(<RostersPage />);
    const dialog = await open("New roster request");
    expect(dialog.getByLabelText("Shift *")).toHaveValue("");
    expect(dialog.getByLabelText("Shift start *")).toHaveValue("");
    expect(dialog.getByLabelText("Travel date *")).toHaveValue("");
  });

  it("blocks travel dates before today", async () => {
    renderPage(<RostersPage />);
    const dialog = await open("New roster request");
    const today = new Date().toISOString().slice(0, 10);
    expect(dialog.getByLabelText("Travel date *")).toHaveAttribute("min", today);
  });

  it("strips digits and symbols from the employee name as you type", async () => {
    renderPage(<RostersPage />);
    const dialog = await open("New roster request");
    const name = dialog.getByLabelText("Employee name *");
    await userEvent.type(name, "Aditya 2K!");
    expect(name).toHaveValue("Aditya K");
  });

  it("keeps only letters and digits in the employee code", async () => {
    renderPage(<RostersPage />);
    const dialog = await open("New roster request");
    const code = dialog.getByLabelText("Employee code *");
    await userEvent.type(code, "EMP-10 42");
    expect(code).toHaveValue("EMP1042");
  });

  it("strips symbols from the pickup point", async () => {
    renderPage(<RostersPage />);
    const dialog = await open("New roster request");
    const pickup = dialog.getByLabelText("Pickup point *");
    await userEvent.type(pickup, "Gate #2 Block B.");
    expect(pickup).toHaveValue("Gate 2 Block B");
  });
});

describe("Add supply item form", () => {
  it("marks every field as required", async () => {
    renderPage(<SuppliesPage />);
    const dialog = await open("Add item");
    for (const label of [
      "Item name *",
      "Category *",
      "Unit *",
      "Assigned vendor *",
      "Current stock *",
      "Reorder threshold *",
      "Unit cost (INR) *",
    ]) {
      expect(dialog.getByLabelText(label)).toBeRequired();
    }
  });

  it("starts with no numbers, category or vendor selected", async () => {
    renderPage(<SuppliesPage />);
    const dialog = await open("Add item");
    expect(dialog.getByLabelText("Current stock *")).toHaveValue(null);
    expect(dialog.getByLabelText("Category *")).toHaveValue("");
    expect(dialog.getByLabelText("Assigned vendor *")).toHaveValue("");
  });

  it("strips symbols from the item name as you type", async () => {
    renderPage(<SuppliesPage />);
    const dialog = await open("Add item");
    const name = dialog.getByLabelText("Item name *");
    await userEvent.type(name, "Hand & Wash Refill 1L");
    expect(name).toHaveValue("Hand Wash Refill 1L");
  });

  it("allows letters only in the unit", async () => {
    renderPage(<SuppliesPage />);
    const dialog = await open("Add item");
    const unit = dialog.getByLabelText("Unit *");
    await userEvent.type(unit, "pack1");
    expect(unit).toHaveValue("pack");
  });
});

describe("Log vendor invoice form", () => {
  it("marks every field except notes as required", async () => {
    renderPage(<InvoicesPage />);
    const dialog = await open("Log invoice");
    for (const label of [
      "Invoice number *",
      "Vendor *",
      "Billing period start *",
      "Billing period end *",
      "Amount (INR) *",
      "Due date *",
    ]) {
      expect(dialog.getByLabelText(label)).toBeRequired();
    }
    expect(dialog.getByLabelText("Notes (optional)")).not.toBeRequired();
  });

  it("starts with empty amount and dates instead of defaults", async () => {
    renderPage(<InvoicesPage />);
    const dialog = await open("Log invoice");
    expect(dialog.getByLabelText("Amount (INR) *")).toHaveValue(null);
    expect(dialog.getByLabelText("Billing period start *")).toHaveValue("");
    expect(dialog.getByLabelText("Due date *")).toHaveValue("");
  });

  it("strips characters outside letters, digits and / _ - from the invoice number", async () => {
    renderPage(<InvoicesPage />);
    const dialog = await open("Log invoice");
    const number = dialog.getByLabelText("Invoice number *");
    await userEvent.type(number, "INV#1 2");
    expect(number).toHaveValue("INV12");
  });

  it("keeps the billing period end on or after its start", async () => {
    renderPage(<InvoicesPage />);
    const dialog = await open("Log invoice");
    fireEvent.change(dialog.getByLabelText("Billing period start *"), { target: { value: "2026-12-01" } });
    expect(dialog.getByLabelText("Billing period end *")).toHaveAttribute("min", "2026-12-01");
  });
});
