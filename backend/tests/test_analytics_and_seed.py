import asyncio

from tests.helpers import create_invoice, create_item, create_roster, create_vendor, month_bounds

ANALYTICS = "/api/analytics"


def test_summary_empty_database_returns_zeros(client, viewer_h):
    body = client.get(f"{ANALYTICS}/summary", headers=viewer_h).json()
    assert body["total_billed_inr"] == 0
    assert body["paid_inr"] == 0
    assert body["outstanding_inr"] == 0
    assert body["invoice_count"] == 0
    assert body["overdue_invoices"] == 0
    assert body["low_stock_items"] == 0
    assert body["open_rosters"] == 0


def test_summary_totals_split_paid_and_outstanding(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    paid = create_invoice(client, ops_h, vendor["id"], amount_inr=10000.0)
    create_invoice(client, ops_h, vendor["id"], amount_inr=2500.5)
    client.patch(f"/api/invoices/{paid['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    client.patch(f"/api/invoices/{paid['id']}/status", json={"payment_status": "paid"}, headers=ops_h)

    body = client.get(f"{ANALYTICS}/summary", headers=viewer_h).json()
    assert body["total_billed_inr"] == 12500.5
    assert body["paid_inr"] == 10000.0
    assert body["outstanding_inr"] == 2500.5
    assert body["invoice_count"] == 2


def test_summary_counts_overdue_invoices(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    create_invoice(client, ops_h, vendor["id"], due_date="2000-01-01")
    create_invoice(client, ops_h, vendor["id"], due_date="2999-01-01")
    assert client.get(f"{ANALYTICS}/summary", headers=viewer_h).json()["overdue_invoices"] == 1


def test_summary_counts_vendor_sla_states(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Active Vendor One", sla_status="active")
    create_vendor(client, ops_h, name="Active Vendor Two", sla_status="active")
    create_vendor(client, ops_h, name="Expiring Vendor One", sla_status="expiring_soon")
    body = client.get(f"{ANALYTICS}/summary", headers=viewer_h).json()
    assert body["active_vendors"] == 2
    assert body["expiring_vendors"] == 1


def test_summary_counts_low_stock_and_open_restocks(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    low = create_item(client, ops_h, vendor["id"], name="Low Stock Summary Item", current_stock=1, min_threshold=5)
    create_item(client, ops_h, vendor["id"], name="Healthy Summary Item", current_stock=50, min_threshold=5)
    client.post(f"/api/items/{low['id']}/restock-requests", json={"quantity": 10}, headers=ops_h)
    body = client.get(f"{ANALYTICS}/summary", headers=viewer_h).json()
    assert body["low_stock_items"] == 1
    assert body["open_restock_requests"] == 1


def test_summary_counts_open_rosters_only(client, employee_h, ops_h, viewer_h):
    open_roster = create_roster(client, employee_h)
    cancelled = create_roster(client, employee_h)
    client.patch(f"/api/rosters/{cancelled['id']}/status", json={"status": "cancelled"}, headers=ops_h)
    assert open_roster["status"] == "requested"
    assert client.get(f"{ANALYTICS}/summary", headers=viewer_h).json()["open_rosters"] == 1


def test_spend_by_category_groups_across_vendors(client, ops_h, viewer_h):
    pantry_a = create_vendor(client, ops_h, category="pantry", name="Pantry Group A")
    pantry_b = create_vendor(client, ops_h, category="pantry", name="Pantry Group B")
    catering = create_vendor(client, ops_h, category="catering", name="Catering Group")
    create_invoice(client, ops_h, pantry_a["id"], amount_inr=1000.0)
    create_invoice(client, ops_h, pantry_b["id"], amount_inr=500.25)
    create_invoice(client, ops_h, catering["id"], amount_inr=9000.0)
    rows = client.get(f"{ANALYTICS}/spend-by-category", headers=viewer_h).json()
    by_category = {row["category"]: row for row in rows}
    assert by_category["pantry"]["total_inr"] == 1500.25
    assert by_category["pantry"]["invoice_count"] == 2
    assert by_category["catering"]["total_inr"] == 9000.0
    assert rows[0]["category"] == "catering"


def test_spend_by_category_empty(client, viewer_h):
    assert client.get(f"{ANALYTICS}/spend-by-category", headers=viewer_h).json() == []


def test_monthly_trend_groups_by_billing_month(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    start_now, end_now = month_bounds(0)
    start_prev, end_prev = month_bounds(1)
    create_invoice(client, ops_h, vendor["id"], amount_inr=700.0, billing_period_start=start_now, billing_period_end=end_now)
    create_invoice(client, ops_h, vendor["id"], amount_inr=300.0, billing_period_start=start_now, billing_period_end=end_now)
    create_invoice(client, ops_h, vendor["id"], amount_inr=400.0, billing_period_start=start_prev, billing_period_end=end_prev)
    rows = client.get(f"{ANALYTICS}/monthly-trend?months=3", headers=viewer_h).json()
    assert [row["month"] for row in rows] == sorted(row["month"] for row in rows)
    totals = {row["month"]: row for row in rows}
    assert totals[start_now[:7]]["total_inr"] == 1000.0
    assert totals[start_now[:7]]["invoice_count"] == 2
    assert totals[start_prev[:7]]["total_inr"] == 400.0


def test_monthly_trend_excludes_months_outside_window(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    old_start, old_end = month_bounds(6)
    create_invoice(client, ops_h, vendor["id"], billing_period_start=old_start, billing_period_end=old_end)
    rows = client.get(f"{ANALYTICS}/monthly-trend?months=2", headers=viewer_h).json()
    assert all(row["month"] != old_start[:7] for row in rows)


def test_monthly_trend_rejects_zero_months(client, viewer_h):
    assert client.get(f"{ANALYTICS}/monthly-trend?months=0", headers=viewer_h).status_code == 422


def test_monthly_trend_rejects_over_36_months(client, viewer_h):
    assert client.get(f"{ANALYTICS}/monthly-trend?months=37", headers=viewer_h).status_code == 422


def test_top_vendors_sorted_and_limited(client, ops_h, viewer_h):
    small = create_vendor(client, ops_h, name="Small Spend Vendor")
    big = create_vendor(client, ops_h, name="Big Spend Vendor")
    mid = create_vendor(client, ops_h, name="Mid Spend Vendor")
    create_invoice(client, ops_h, small["id"], amount_inr=100.0)
    create_invoice(client, ops_h, big["id"], amount_inr=5000.0)
    create_invoice(client, ops_h, mid["id"], amount_inr=2000.0)
    rows = client.get(f"{ANALYTICS}/top-vendors?limit=2", headers=viewer_h).json()
    assert [row["vendor_name"] for row in rows] == ["Big Spend Vendor", "Mid Spend Vendor"]
    assert rows[0]["vendor_id"] == big["id"]


def test_top_vendors_rejects_zero_limit(client, viewer_h):
    assert client.get(f"{ANALYTICS}/top-vendors?limit=0", headers=viewer_h).status_code == 422


def test_payment_status_breakdown(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    a = create_invoice(client, ops_h, vendor["id"], amount_inr=100.0)
    create_invoice(client, ops_h, vendor["id"], amount_inr=200.0)
    client.patch(f"/api/invoices/{a['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    rows = {row["payment_status"]: row for row in client.get(f"{ANALYTICS}/payment-status", headers=viewer_h).json()}
    assert rows["approved"]["total_inr"] == 100.0
    assert rows["pending"]["total_inr"] == 200.0
    assert rows["pending"]["invoice_count"] == 1


def test_analytics_requires_auth(client):
    for path in ("summary", "spend-by-category", "monthly-trend", "top-vendors", "payment-status"):
        assert client.get(f"{ANALYTICS}/{path}").status_code == 401


def test_seed_populates_demo_dataset(client, mongo_db):
    from seed import main as run_seed

    asyncio.run(run_seed(reset=True))
    assert mongo_db.users.count_documents({}) == 4
    assert mongo_db.vendors.count_documents({}) == 10
    assert mongo_db.supply_items.count_documents({}) == 11
    assert mongo_db.rosters.count_documents({}) == 18
    assert mongo_db.invoices.count_documents({}) == 60
    assert mongo_db.restock_orders.count_documents({"status": "requested"}) == 1
    assert mongo_db.supply_items.count_documents({"$expr": {"$lte": ["$current_stock", "$min_threshold"]}}) >= 3
    assert mongo_db.invoices.count_documents({"amount_inr": {"$gt": 0}}) == 60


def test_seed_is_idempotent_on_reset(client, mongo_db):
    from seed import main as run_seed

    asyncio.run(run_seed(reset=True))
    asyncio.run(run_seed(reset=True))
    assert mongo_db.vendors.count_documents({}) == 10
    assert mongo_db.users.count_documents({"email": "admin@vendorops.in"}) == 1


def test_seed_demo_accounts_can_log_in(client, mongo_db):
    from seed import DEMO_PASSWORD, main as run_seed

    asyncio.run(run_seed(reset=True))
    response = client.post("/api/auth/login", json={"email": "ops@vendorops.in", "password": DEMO_PASSWORD})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "ops_manager"


def test_seed_invoices_span_expected_statuses(client, mongo_db):
    from seed import main as run_seed

    asyncio.run(run_seed(reset=True))
    statuses = set(mongo_db.invoices.distinct("payment_status"))
    assert statuses == {"pending", "approved", "paid"}
