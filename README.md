# Office Vendor Ops Portal

Internal portal for office vendors (catering, pantry, cab/transport, housekeeping, IT/facility), pantry restocks, shift and cab rosters, and vendor invoices in INR. Built with FastAPI, MongoDB and React.

See [docs/architecture.md](docs/architecture.md) for the schema, indexes and state machines, and [docs/api.md](docs/api.md) for the endpoint list.

## Layout

```
office-vendor-ops-portal/
├── backend/          FastAPI app, seed script, pytest suite
├── frontend/         React + Vite + TypeScript UI, Vitest tests
├── infra/            Dockerfiles and nginx config
├── docs/             Architecture and API reference
├── .github/workflows CI (backend pytest, frontend test and build)
├── docker-compose.yml
└── .env.example
```

## 1. Configure

```bash
cp .env.example .env            # used by Docker Compose
cp .env.example backend/.env    # used when running the backend locally
```

Set `JWT_SECRET` to a random string of at least 32 characters.

## 2. Run MongoDB in Docker

```bash
docker compose up -d mongo
```

MongoDB listens on `localhost:27017`. Data persists in the `mongo_data` volume.

## 3. Run the backend locally

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows PowerShell or cmd
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements-dev.txt
python seed.py                    # drops and reloads demo data
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

## 4. Run the frontend locally

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` to `localhost:8000`.

## 5. Run everything in Docker

```bash
docker compose up -d --build           # mongo, backend, frontend
docker compose run --rm seed           # optional: load demo data
```

- Frontend: http://localhost:8080
- Backend: http://localhost:8000/api/health

## Demo accounts

Created by `seed.py`. Password for all: `Demo@12345`

| Email | Role | Can do |
| --- | --- | --- |
| admin@vendorops.in | admin | Everything, including user roles and deletes |
| ops@vendorops.in | ops_manager | Manage vendors, supplies, invoices, rosters |
| employee@vendorops.in | employee | Request cabs and restocks |
| viewer@vendorops.in | viewer | Read only |

## Tests

Backend (needs a running MongoDB; tests use `MONGO_TEST_DB`, default `office_vendor_ops_test`, and wipe it between tests):

```bash
cd backend
pytest
```

Frontend:

```bash
cd frontend
npm test
npm run build
```

Test coverage:

- **Validation:** name rules (letters and single spaces; rejects digits, symbols, hyphens, apostrophes, double spaces, edge spaces, one character, over 80 characters) and email domain rules (`.in`, `.com`, `.org` only; rejects `.xyz`, `.net`, `.co`, `.inc`, `.in.uk`), applied through registration, login, vendor and roster APIs
- **Auth and RBAC:** registration, duplicate email, login, token expiry, bad signature, deleted user, role matrix for every write route
- **Vendors:** CRUD, validation (category, rating, phone, email, dates), search with regex escaping, filters, pagination bounds, detail view, delete guard
- **Supplies:** derived stock status, low-stock filter, suggested quantity, one open restock per item, receive idempotency, history-guarded delete
- **Rosters:** date/shift/status filters, inverted range, cab-vendor enforcement, every allowed and forbidden transition
- **Invoices:** duplicate numbers, period validation, amount rounding, overdue filter, status machine, edit lock after approval
- **Analytics:** summary totals, category grouping, monthly window, top vendors, payment breakdown
- **Seed:** counts, idempotent reset, demo login, status coverage
- **Pure logic:** boundary cases for stock, restock quantity, transitions, overdue rules, serialisation
- **Frontend:** permission helpers, INR and date formatting, status badge, pagination, error extraction, protected routes, login form

## Verification checklist

Run after a fresh seed.

**API**

1. `GET /api/health` returns `{"status":"ok","database":"up"}`.
2. `POST /api/auth/login` with `ops@vendorops.in` returns a token.
3. `GET /api/analytics/summary` with that token shows `low_stock_items` of at least 3.
4. `POST /api/items/{id}/restock-requests` on an in-stock item returns 201. Repeat returns 409.
5. `POST /api/auth/login` with `viewer@vendorops.in`, then `POST /api/vendors` returns 403.
6. `PATCH /api/invoices/{id}/status` from `pending` to `paid` returns 409.

**UI**

1. Open http://localhost:5173 and sign in as `admin@vendorops.in`. The dashboard shows six KPI cards and two charts.
2. Vendors: search "Techbridge", filter by category `IT facility`, open a vendor and check linked invoices.
3. Supplies: filter "Low stock only". Click **Raise restock** on a low item. The button changes to **Restock requested**. Click **Mark received** in the open orders panel. Stock increases.
4. Rosters: sign in as `employee@vendorops.in`, submit a request. Sign in as `ops@vendorops.in`, assign a cab vendor, then complete it.
5. Invoices: approve a pending invoice, then mark it paid. The overdue filter lists unpaid invoices past their due date.
6. Users: sign in as admin, open **Users**, and change another user's role. Sign in as `viewer@vendorops.in` and confirm the Users link is absent and write buttons are hidden.

## Notes

- Dates are stored as `YYYY-MM-DD` strings. Amounts are INR rounded to two decimals.
- Person names (user name, vendor contact name, employee name) accept ASCII letters (A–Z, a–z) and single spaces only. Digits, accented letters, hyphens, apostrophes and other symbols are rejected.
- Vendor names accept ASCII letters, digits and single spaces. Symbols such as `&`, `.`, `-` and `@` are rejected, so write "Snacks and Beverages" rather than "Snacks & Beverages".
- Vendor forms require name, category, SLA status, renewal date, contact name, phone and email. Rating is optional; a vendor without one shows "-".
- The contact name and vendor name fields drop disallowed characters as you type. Repeated spaces collapse to one.
- Supply items: name (letters, digits, spaces), unit (letters only), and all of category, vendor, stock, reorder threshold and unit cost are required.
- Cab rosters: required are employee name (letters), employee code (letters and digits), route zone (letters), shift, shift start, travel date (today or later), and pickup point (letters, digits, spaces). Cab vendor and vehicle number are optional. Vehicle numbers allow letters, digits and hyphens.
- Vendor invoices: required are invoice number, vendor, billing period start and end, amount, and due date. Notes are optional. Invoice numbers allow letters, digits and `/ _ -`.
- Phone numbers are exactly 10 digits, with no spaces, hyphens or `+91`.
- Contract renewal dates must be today or later (UTC). Editing a vendor whose renewal date has already passed is allowed, as long as the date itself is not changed to another past date.
- Emails for registration, login and vendor contacts must end in `.in`, `.com` or `.org` (case-insensitive). `.co.in` passes because it ends in `.in`.
- Passwords are capped at 72 bytes because bcrypt ignores anything longer.
- The seed script drops the portal's collections before loading, so run it on a database you can reset.
