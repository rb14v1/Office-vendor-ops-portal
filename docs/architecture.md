# Architecture and Schema

## Stack

- Backend: FastAPI, Motor (async MongoDB driver), Pydantic v2, PyJWT, bcrypt
- Frontend: React 18, Vite, TypeScript, Tailwind CSS, TanStack Query, Axios, Recharts
- Database: MongoDB 7 (Docker locally, `mongo:7` service in compose)

## Folder map

| Path | Responsibility |
| --- | --- |
| `backend/app/main.py` | App factory, CORS, router registration, health check, error mapping |
| `backend/app/config.py` | `Settings` loaded from `.env` |
| `backend/app/db.py` | Motor client, ObjectId helpers, pagination, serialisation |
| `backend/app/security.py` | bcrypt hashing, JWT encode/decode |
| `backend/app/deps.py` | `get_current_user`, `require_roles` RBAC dependency |
| `backend/app/models/constants.py` | Enums (roles, categories, statuses) and role groups |
| `backend/app/models/indexes.py` | Collection indexes, created at startup |
| `backend/app/schemas/` | Pydantic v2 request models per domain |
| `backend/app/services/` | Business rules: stock status, restock quantity, state machines, aggregation pipelines |
| `backend/app/routers/` | HTTP routes per domain |
| `backend/seed.py` | Demo data in INR with fixed random seed |
| `backend/tests/` | pytest suite against a real MongoDB `*_test` database |
| `frontend/src/api/` | Axios client, typed endpoints, shared types |
| `frontend/src/auth/` | Auth context, protected routes, role helpers |
| `frontend/src/pages/` | One file per screen |
| `frontend/src/components/` | Shared UI pieces |
| `infra/` | Dockerfiles and nginx config |

## MongoDB collections

| Collection | Key fields | Notes |
| --- | --- | --- |
| `users` | `email`, `name`, `password_hash`, `role` | Email stored lowercase |
| `vendors` | `name`, `category`, `sla_status`, `renewal_date`, `contact_*`, `rating` | `renewal_date` is `YYYY-MM-DD` string |
| `supply_items` | `name`, `category`, `unit`, `current_stock`, `min_threshold`, `unit_cost_inr`, `vendor_id`, `on_order` | `on_order` mirrors the single open restock request |
| `restock_orders` | `item_id`, `vendor_id`, `quantity`, `total_inr`, `status`, `requested_at`, `received_at` | One open request per item enforced by a partial unique index |
| `rosters` | `employee_name`, `employee_code`, `route_zone`, `shift`, `shift_start`, `pickup_point`, `travel_date`, `vendor_id`, `vehicle_no`, `status` | `vendor_id` must reference a `cab_transport` vendor |
| `invoices` | `invoice_number`, `vendor_id`, `billing_period_start/end`, `amount_inr`, `due_date`, `payment_status`, `paid_on` | Amounts rounded to 2 dp |

Dates are stored as ISO `YYYY-MM-DD` strings. Lexical order matches date order, so range filters and `$substr` month grouping need no conversion.

## Indexes

| Collection | Index | Purpose |
| --- | --- | --- |
| `users` | unique `email` | Login lookup, duplicate prevention |
| `vendors` | `name`; `category + sla_status`; `renewal_date` | Search sort, filters, renewal alerts |
| `supply_items` | `category`; `vendor_id`; `current_stock + min_threshold` | Filters and low-stock `$expr` |
| `restock_orders` | `item_id + status`; unique `item_id` partial on `status: requested` | Single open request per item |
| `rosters` | `travel_date + status`; `shift + travel_date`; `vendor_id` | Date, shift and status filters |
| `invoices` | unique `invoice_number`; `vendor_id`; `payment_status + due_date`; `billing_period_start` | Duplicate prevention, overdue query, monthly trend |

## State machines

- Roster: `requested -> assigned -> completed`; `requested` or `assigned -> cancelled`. Assignment needs a cab vendor.
- Invoice: `pending -> approved -> paid`. `paid` is terminal. Only `pending` invoices accept edits.
- Restock: `requested -> received`. Receiving atomically sets status with a guard, then increments stock and decrements `on_order`.

Invalid transitions return 409. Concurrent updates are guarded by filtering on the current status in `update_one`.

## Aggregation pipelines

- `analytics/summary`: `$group` over invoices for billed, paid and outstanding totals; `count_documents` for overdue, vendor SLA, low stock, open restocks and open rosters.
- `analytics/spend-by-category`: `$lookup` vendors, `$unwind`, `$group` by category, `$round`.
- `analytics/monthly-trend`: `$match` on a lookback window, `$group` by `$substr` of the billing start, `$sort`.
- `analytics/top-vendors`: `$group` by vendor, `$sort`, `$limit`, `$lookup` name.
- `analytics/payment-status`: `$group` by payment status.

## Roles

| Role | Read | Create vendors/items/invoices, change status, receive restocks | Raise restock, create rosters | Delete, manage users |
| --- | --- | --- | --- | --- |
| `admin` | yes | yes | yes | yes |
| `ops_manager` | yes | yes | yes | no |
| `employee` | yes | no | yes | no |
| `viewer` | yes | no | no | no |

New self-registrations receive `viewer`. An admin changes roles and cannot change their own.
