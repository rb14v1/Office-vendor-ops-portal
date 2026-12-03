import { api } from "./client";
import type {
  CategorySpend,
  DashboardSummary,
  Invoice,
  InvoiceInput,
  MonthlySpend,
  Page,
  PaymentBreakdown,
  PaymentStatus,
  Role,
  Roster,
  RosterInput,
  RosterStatus,
  RestockOrder,
  SupplyItem,
  SupplyItemInput,
  TokenOut,
  User,
  Vendor,
  VendorDetail,
  VendorInput,
  VendorSpend,
} from "./types";

type Params = Record<string, string | number | boolean | undefined>;

const get = <T>(url: string, params?: Params) => api.get<T>(url, { params }).then((r) => r.data);

const send = <T>(method: "post" | "patch" | "delete", url: string, body?: unknown) =>
  api.request<T>({ method, url, data: body }).then((r) => r.data);

export const authApi = {
  login: (email: string, password: string) => send<TokenOut>("post", "/auth/login", { email, password }),
  register: (name: string, email: string, password: string) =>
    send<TokenOut>("post", "/auth/register", { name, email, password }),
  me: () => get<User>("/auth/me"),
};

export const usersApi = {
  list: () => get<User[]>("/users"),
  updateRole: (id: string, role: Role) => send<User>("patch", `/users/${id}/role`, { role }),
};

export const vendorApi = {
  list: (params: Params) => get<Page<Vendor>>("/vendors", params),
  options: () => get<Page<Vendor>>("/vendors", { page_size: 100 }),
  detail: (id: string) => get<VendorDetail>(`/vendors/${id}`),
  create: (body: VendorInput) => send<Vendor>("post", "/vendors", body),
  update: (id: string, body: Partial<VendorInput>) => send<Vendor>("patch", `/vendors/${id}`, body),
  remove: (id: string) => send<void>("delete", `/vendors/${id}`),
};

export const itemApi = {
  list: (params: Params) => get<Page<SupplyItem>>("/items", params),
  create: (body: SupplyItemInput) => send<SupplyItem>("post", "/items", body),
  update: (id: string, body: Partial<SupplyItemInput>) => send<SupplyItem>("patch", `/items/${id}`, body),
  remove: (id: string) => send<void>("delete", `/items/${id}`),
  raiseRestock: (id: string, quantity?: number) =>
    send<RestockOrder>("post", `/items/${id}/restock-requests`, quantity ? { quantity } : undefined),
};

export const restockApi = {
  list: (params: Params) => get<Page<RestockOrder>>("/restock-orders", params),
  receive: (id: string) => send<RestockOrder>("post", `/restock-orders/${id}/receive`),
};

export const rosterApi = {
  list: (params: Params) => get<Page<Roster>>("/rosters", params),
  create: (body: RosterInput) => send<Roster>("post", "/rosters", body),
  updateStatus: (id: string, body: { status: RosterStatus; vendor_id?: string; vehicle_no?: string }) =>
    send<Roster>("patch", `/rosters/${id}/status`, body),
};

export const invoiceApi = {
  list: (params: Params) => get<Page<Invoice>>("/invoices", params),
  create: (body: InvoiceInput) => send<Invoice>("post", "/invoices", body),
  updateStatus: (id: string, payment_status: PaymentStatus) =>
    send<Invoice>("patch", `/invoices/${id}/status`, { payment_status }),
};

export const analyticsApi = {
  summary: () => get<DashboardSummary>("/analytics/summary"),
  byCategory: () => get<CategorySpend[]>("/analytics/spend-by-category"),
  monthly: (months: number) => get<MonthlySpend[]>("/analytics/monthly-trend", { months }),
  topVendors: (limit: number) => get<VendorSpend[]>("/analytics/top-vendors", { limit }),
  paymentStatus: () => get<PaymentBreakdown[]>("/analytics/payment-status"),
};
