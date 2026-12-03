import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import type { AuthState } from "../auth/AuthContext";
import { AuthContext } from "../auth/AuthContext";
import type { User } from "../api/types";
import VendorsPage from "./VendorsPage";
import { ALNUM_SPACE_PATTERN as VENDOR_NAME_PATTERN, LETTER_SPACE_PATTERN as PERSON_NAME_PATTERN, PHONE_PATTERN } from "../lib/validation";

vi.mock("../api/endpoints", () => ({
  vendorApi: {
    list: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 }),
    create: vi.fn(),
    update: vi.fn(),
  },
}));

const admin: User = { id: "1", name: "Asha Rao", email: "admin@vendorops.in", role: "admin", created_at: "2026-01-01" };

function renderPage() {
  const auth: AuthState = { user: admin, loading: false, setSession: vi.fn(), logout: vi.fn() };
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={queryClient}>
      <AuthContext.Provider value={auth}>
        <MemoryRouter>
          <VendorsPage />
        </MemoryRouter>
      </AuthContext.Provider>
    </QueryClientProvider>
  );
}

async function openAddForm() {
  renderPage();
  await userEvent.click(await screen.findByRole("button", { name: "Add vendor" }));
  return screen.getByRole("dialog");
}

const matches = (pattern: string, value: string) => new RegExp(`^(?:${pattern})$`).test(value);

describe("vendor form rules in the browser", () => {
  it("marks every vendor field as required", async () => {
    const dialog = within(await openAddForm());
    const labels = [
      "Vendor name *",
      "Category *",
      "SLA status *",
      "Contract renewal date *",
      "Primary contact name *",
      "Contact phone (10 digits) *",
      "Contact email (.in, .com or .org) *",
    ];
    for (const label of labels) {
      expect(dialog.getByLabelText(label)).toBeRequired();
    }
  });

  it("starts with no category or SLA status selected", async () => {
    const dialog = within(await openAddForm());
    expect(dialog.getByLabelText("Category *")).toHaveValue("");
    expect(dialog.getByLabelText("SLA status *")).toHaveValue("");
  });

  it("makes rating optional", async () => {
    const dialog = within(await openAddForm());
    const rating = dialog.getByLabelText("Rating (0 to 5, optional)");
    expect(rating).not.toBeRequired();
    expect(rating).toHaveValue(null);
  });

  it("strips digits and symbols from the primary contact name as you type", async () => {
    const dialog = within(await openAddForm());
    const contact = dialog.getByLabelText("Primary contact name *");
    await userEvent.type(contact, "Meera 2#Iyer!");
    expect(contact).toHaveValue("Meera Iyer");
  });

  it("strips symbols from the vendor name as you type", async () => {
    const dialog = within(await openAddForm());
    const name = dialog.getByLabelText("Vendor name *");
    await userEvent.type(name, "Mysuru Snacks & Bev.");
    expect(name).toHaveValue("Mysuru Snacks Bev");
  });

  it("blocks renewal dates before today", async () => {
    const dialog = within(await openAddForm());
    const today = new Date().toISOString().slice(0, 10);
    expect(dialog.getByLabelText("Contract renewal date *")).toHaveAttribute("min", today);
  });

  it("limits the phone field to 10 digits and strips non-digits as typed", async () => {
    const dialog = within(await openAddForm());
    const phone = dialog.getByLabelText("Contact phone (10 digits) *");
    expect(phone).toHaveAttribute("maxLength", "10");
    await userEvent.type(phone, "98-45a011201");
    expect(phone).toHaveValue("9845011201");
  });

  it("rates the vendor name field with a symbol-free pattern", async () => {
    const dialog = within(await openAddForm());
    expect(dialog.getByLabelText("Vendor name *")).toHaveAttribute("pattern", VENDOR_NAME_PATTERN);
  });
});

describe("browser patterns match the backend rules", () => {
  it("vendor name allows letters, digits and single spaces", () => {
    expect(matches(VENDOR_NAME_PATTERN, "Techbridge IT Facility Pvt Ltd 2")).toBe(true);
    expect(matches(VENDOR_NAME_PATTERN, "Café Noir")).toBe(false);
    expect(matches(VENDOR_NAME_PATTERN, "Mysuru Snacks & Beverages")).toBe(false);
    expect(matches(VENDOR_NAME_PATTERN, "Tech@Bridge")).toBe(false);
    expect(matches(VENDOR_NAME_PATTERN, "Double  Space")).toBe(false);
    expect(matches(VENDOR_NAME_PATTERN, "Fresh-Bite")).toBe(false);
  });

  it("contact name allows letters and single spaces only", () => {
    expect(matches(PERSON_NAME_PATTERN, "Meera Iyer")).toBe(true);
    expect(matches(PERSON_NAME_PATTERN, "Meera 2")).toBe(false);
    expect(matches(PERSON_NAME_PATTERN, "Anne-Marie")).toBe(false);
  });

  it("phone allows exactly 10 digits", () => {
    expect(matches(PHONE_PATTERN, "9845011201")).toBe(true);
    expect(matches(PHONE_PATTERN, "984501120")).toBe(false);
    expect(matches(PHONE_PATTERN, "98450112011")).toBe(false);
    expect(matches(PHONE_PATTERN, "+919845011201")).toBe(false);
  });
});
