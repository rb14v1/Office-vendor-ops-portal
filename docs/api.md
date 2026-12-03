# API Reference

Base path: `/api`. Interactive docs: `http://localhost:8000/docs`.

Authenticated routes need `Authorization: Bearer <token>`. List endpoints return `{items, total, page, page_size}` unless noted.

## System

| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| GET | `/health` | none | Pings MongoDB. 503 when unreachable. |

## Auth and users

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| POST | `/auth/register` | none | Creates `viewer`. Returns `{access_token, token_type, user}`. 409 on duplicate email. |
| POST | `/auth/login` | none | 401 on bad credentials. |
| GET | `/auth/me` | any signed-in | Current user. |
| GET | `/users` | admin | No password hashes returned. |
| PATCH | `/users/{id}/role` | admin | 400 when changing own role. |

## Vendors

| Method | Path | Roles | Query or body |
| --- | --- | --- | --- |
| GET | `/vendors` | any | `q`, `category`, `sla_status`, `page`, `page_size` (max 100) |
| POST | `/vendors` | admin, ops_manager | Vendor body. Returns 201. |
| GET | `/vendors/{id}` | any | Includes `invoices`, `rosters`, `restock_orders`, `items`, `total_billed_inr`. |
| PATCH | `/vendors/{id}` | admin, ops_manager | Partial update. |
| DELETE | `/vendors/{id}` | admin | 409 when invoices, items or rosters reference the vendor. |

## Supplies and restocks

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| GET | `/items` | any | `category`, `low_stock=true`, `vendor_id`. Each item carries `stock_status`, `suggested_restock_quantity`, `vendor_name`. |
| POST | `/items` | admin, ops_manager | 404 when vendor missing. |
| GET | `/items/{id}` | any | |
| PATCH | `/items/{id}` | admin, ops_manager | |
| DELETE | `/items/{id}` | admin | 409 when restock history exists. |
| POST | `/items/{id}/restock-requests` | admin, ops_manager, employee | Optional body `{quantity}`. Default is the suggested quantity. 409 when a request is already open. |
| GET | `/restock-orders` | any | `status`, `item_id` |
| POST | `/restock-orders/{id}/receive` | admin, ops_manager | Adds stock, clears `on_order`. 409 if already received. |

## Cab rosters

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| GET | `/rosters` | any | `date_from`, `date_to`, `shift`, `status`. 422 when `date_from > date_to`. |
| POST | `/rosters` | admin, ops_manager, employee | Starts `requested`. `vendor_id` optional, must be cab/transport. |
| GET | `/rosters/{id}` | any | |
| PATCH | `/rosters/{id}/status` | admin, ops_manager | Body `{status, vendor_id?, vehicle_no?}`. 422 when assigning without a cab vendor. 409 on invalid transition. |

## Invoices

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| GET | `/invoices` | any | `vendor_id`, `payment_status`, `overdue=true`. Each item carries `is_overdue`. |
| POST | `/invoices` | admin, ops_manager | 409 on duplicate number. 422 when period end precedes start. |
| GET | `/invoices/{id}` | any | |
| PATCH | `/invoices/{id}` | admin, ops_manager | Only while `pending`. 409 otherwise. |
| PATCH | `/invoices/{id}/status` | admin, ops_manager | Body `{payment_status}`. Sets `paid_on` on `paid`. 409 on invalid transition. |

## Analytics

| Method | Path | Roles | Response |
| --- | --- | --- | --- |
| GET | `/analytics/summary` | any | KPI object: billed, paid, outstanding, overdue, active and expiring vendors, low stock, open restocks, open rosters |
| GET | `/analytics/spend-by-category` | any | `[{category, total_inr, invoice_count}]` |
| GET | `/analytics/monthly-trend?months=12` | any | `[{month, total_inr, invoice_count}]`, `months` 1 to 36 |
| GET | `/analytics/top-vendors?limit=5` | any | `[{vendor_id, vendor_name, total_inr, invoice_count}]` |
| GET | `/analytics/payment-status` | any | `[{payment_status, total_inr, invoice_count}]` |

## Error format

FastAPI default: `{"detail": "<message>"}`. Validation errors return 422 with a list under `detail`.
