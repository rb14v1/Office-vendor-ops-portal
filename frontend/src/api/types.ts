export type Role = "admin" | "ops_manager" | "employee" | "viewer";

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
  created_at: string;
}

export interface TokenOut {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export type VendorCategory = "catering" | "pantry" | "cab_transport" | "housekeeping" | "it_facility";
export type SlaStatus = "active" | "expiring_soon" | "paused";

export interface Vendor {
  id: string;
  name: string;
  category: VendorCategory;
  sla_status: SlaStatus;
  renewal_date: string;
  contact_name: string;
  contact_phone: string;
  contact_email: string;
  rating: number | null;
  created_at: string;
  updated_at?: string;
}

export interface VendorInput {
  name: string;
  category: VendorCategory;
  sla_status: SlaStatus;
  renewal_date: string;
  contact_name: string;
  contact_phone: string;
  contact_email: string;
  rating: number | null;
}

export interface VendorDetail {
  vendor: Vendor;
  invoices: Invoice[];
  rosters: Roster[];
  restock_orders: RestockOrder[];
  items: SupplyItem[];
  total_billed_inr: number;
}

export type ItemCategory = "coffee" | "tea" | "snacks" | "water" | "tissues" | "cleaning" | "other";
export type StockStatus = "in_stock" | "low_stock" | "out_of_stock";

export interface SupplyItem {
  id: string;
  name: string;
  category: ItemCategory;
  unit: string;
  current_stock: number;
  min_threshold: number;
  unit_cost_inr: number;
  vendor_id: string;
  vendor_name: string | null;
  on_order: number;
  stock_status: StockStatus;
  suggested_restock_quantity: number;
}

export interface SupplyItemInput {
  name: string;
  category: ItemCategory;
  unit: string;
  current_stock: number;
  min_threshold: number;
  unit_cost_inr: number;
  vendor_id: string;
}

export interface RestockOrder {
  id: string;
  item_id: string;
  vendor_id: string;
  quantity: number;
  unit_cost_inr: number;
  total_inr: number;
  status: "requested" | "received";
  requested_at: string;
  received_at: string | null;
}

export type Shift = "morning" | "general" | "evening" | "late_night";
export type RosterStatus = "requested" | "assigned" | "completed" | "cancelled";

export interface Roster {
  id: string;
  employee_name: string;
  employee_code: string;
  route_zone: string;
  shift: Shift;
  shift_start: string;
  pickup_point: string;
  travel_date: string;
  vendor_id: string | null;
  vehicle_no: string | null;
  status: RosterStatus;
}

export interface RosterInput {
  employee_name: string;
  employee_code: string;
  route_zone: string;
  shift: Shift;
  shift_start: string;
  pickup_point: string;
  travel_date: string;
  vendor_id?: string | null;
  vehicle_no?: string | null;
}

export type PaymentStatus = "pending" | "approved" | "paid";

export interface Invoice {
  id: string;
  invoice_number: string;
  vendor_id: string;
  vendor_name: string | null;
  billing_period_start: string;
  billing_period_end: string;
  amount_inr: number;
  due_date: string;
  payment_status: PaymentStatus;
  paid_on: string | null;
  notes: string | null;
  is_overdue: boolean;
}

export interface InvoiceInput {
  invoice_number: string;
  vendor_id: string;
  billing_period_start: string;
  billing_period_end: string;
  amount_inr: number;
  due_date: string;
  notes?: string | null;
}

export interface DashboardSummary {
  total_billed_inr: number;
  paid_inr: number;
  outstanding_inr: number;
  invoice_count: number;
  overdue_invoices: number;
  active_vendors: number;
  expiring_vendors: number;
  low_stock_items: number;
  open_restock_requests: number;
  open_rosters: number;
}

export interface CategorySpend {
  category: VendorCategory;
  total_inr: number;
  invoice_count: number;
}

export interface MonthlySpend {
  month: string;
  total_inr: number;
  invoice_count: number;
}

export interface VendorSpend {
  vendor_id: string;
  vendor_name: string;
  total_inr: number;
  invoice_count: number;
}

export interface PaymentBreakdown {
  payment_status: PaymentStatus;
  total_inr: number;
  invoice_count: number;
}
