from tests.helpers import create_invoice, create_vendor, invoice_payload, month_bounds

ENDPOINT = "/api/invoices"


def test_ops_manager_creates_pending_invoice(client, ops_h):
    vendor = create_vendor(client, ops_h, name="Invoice Vendor Ltd")
    response = client.post(ENDPOINT, json=invoice_payload(vendor["id"], "INV-2026-0001"), headers=ops_h)
    assert response.status_code == 201
    body = response.json()
    assert body["payment_status"] == "pending"
    assert body["paid_on"] is None
    assert body["vendor_name"] == "Invoice Vendor Ltd"
    assert body["amount_inr"] == 50000.0
    assert body["is_overdue"] is False


def test_admin_creates_invoice(client, admin_h):
    vendor = create_vendor(client, admin_h)
    assert client.post(ENDPOINT, json=invoice_payload(vendor["id"]), headers=admin_h).status_code == 201


def test_amount_is_rounded_to_paise(client, ops_h):
    vendor = create_vendor(client, ops_h)
    body = create_invoice(client, ops_h, vendor["id"], amount_inr=1234.5678)
    assert body["amount_inr"] == 1234.57


def test_employee_cannot_create_invoice(client, ops_h, employee_h):
    vendor = create_vendor(client, ops_h)
    assert client.post(ENDPOINT, json=invoice_payload(vendor["id"]), headers=employee_h).status_code == 403


def test_viewer_cannot_create_invoice(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    assert client.post(ENDPOINT, json=invoice_payload(vendor["id"]), headers=viewer_h).status_code == 403


def test_create_invoice_requires_auth(client, ops_h):
    vendor = create_vendor(client, ops_h)
    assert client.post(ENDPOINT, json=invoice_payload(vendor["id"])).status_code == 401


def test_duplicate_invoice_number_conflicts(client, ops_h):
    vendor = create_vendor(client, ops_h)
    create_invoice(client, ops_h, vendor["id"], number="INV-DUP-001")
    response = client.post(ENDPOINT, json=invoice_payload(vendor["id"], "INV-DUP-001"), headers=ops_h)
    assert response.status_code == 409


def test_create_invoice_unknown_vendor_returns_404(client, ops_h):
    response = client.post(ENDPOINT, json=invoice_payload("64b000000000000000000000"), headers=ops_h)
    assert response.status_code == 404


def test_create_invoice_rejects_invalid_number(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.post(ENDPOINT, json=invoice_payload(vendor["id"], "x"), headers=ops_h)
    assert response.status_code == 422


def test_create_invoice_rejects_number_with_spaces(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.post(ENDPOINT, json=invoice_payload(vendor["id"], "INV 2026"), headers=ops_h)
    assert response.status_code == 422


def test_create_invoice_rejects_period_end_before_start(client, ops_h):
    vendor = create_vendor(client, ops_h)
    start, end = month_bounds(0)
    response = client.post(
        ENDPOINT,
        json=invoice_payload(vendor["id"], billing_period_start=end, billing_period_end=start),
        headers=ops_h,
    )
    assert response.status_code == 422


def test_create_invoice_accepts_single_day_period(client, ops_h):
    vendor = create_vendor(client, ops_h)
    start, _ = month_bounds(0)
    response = client.post(
        ENDPOINT,
        json=invoice_payload(vendor["id"], billing_period_start=start, billing_period_end=start),
        headers=ops_h,
    )
    assert response.status_code == 201


def test_create_invoice_rejects_zero_amount(client, ops_h):
    vendor = create_vendor(client, ops_h)
    assert client.post(ENDPOINT, json=invoice_payload(vendor["id"], amount_inr=0), headers=ops_h).status_code == 422


def test_create_invoice_rejects_negative_amount(client, ops_h):
    vendor = create_vendor(client, ops_h)
    assert client.post(ENDPOINT, json=invoice_payload(vendor["id"], amount_inr=-5), headers=ops_h).status_code == 422


def test_create_invoice_rejects_amount_over_limit(client, ops_h):
    vendor = create_vendor(client, ops_h)
    assert client.post(ENDPOINT, json=invoice_payload(vendor["id"], amount_inr=1e9), headers=ops_h).status_code == 422


def test_create_invoice_rejects_missing_due_date(client, ops_h):
    vendor = create_vendor(client, ops_h)
    payload = invoice_payload(vendor["id"])
    payload.pop("due_date")
    assert client.post(ENDPOINT, json=payload, headers=ops_h).status_code == 422


def test_list_invoices_envelope(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    create_invoice(client, ops_h, vendor["id"])
    body = client.get(ENDPOINT, headers=viewer_h).json()
    assert body["total"] == 1
    assert len(body["items"]) == 1


def test_list_invoices_requires_auth(client):
    assert client.get(ENDPOINT).status_code == 401


def test_filter_invoices_by_payment_status(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    a = create_invoice(client, ops_h, vendor["id"])
    create_invoice(client, ops_h, vendor["id"])
    client.patch(f"{ENDPOINT}/{a['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    body = client.get(f"{ENDPOINT}?payment_status=approved", headers=viewer_h).json()
    assert body["total"] == 1
    assert body["items"][0]["payment_status"] == "approved"


def test_filter_invoices_by_vendor(client, ops_h, viewer_h):
    v1 = create_vendor(client, ops_h, name="Vendor Alpha Co")
    v2 = create_vendor(client, ops_h, name="Vendor Beta Co")
    create_invoice(client, ops_h, v1["id"])
    create_invoice(client, ops_h, v2["id"])
    body = client.get(f"{ENDPOINT}?vendor_id={v2['id']}", headers=viewer_h).json()
    assert body["total"] == 1
    assert body["items"][0]["vendor_name"] == "Vendor Beta Co"


def test_filter_invoices_rejects_unknown_status(client, viewer_h):
    assert client.get(f"{ENDPOINT}?payment_status=refunded", headers=viewer_h).status_code == 422


def test_overdue_filter_returns_only_unpaid_past_due(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    overdue = create_invoice(client, ops_h, vendor["id"], due_date="2000-01-15")
    create_invoice(client, ops_h, vendor["id"], due_date="2999-01-15")
    paid_past_due = create_invoice(client, ops_h, vendor["id"], due_date="2000-02-15")
    client.patch(f"{ENDPOINT}/{paid_past_due['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    client.patch(f"{ENDPOINT}/{paid_past_due['id']}/status", json={"payment_status": "paid"}, headers=ops_h)

    body = client.get(f"{ENDPOINT}?overdue=true", headers=viewer_h).json()
    assert [i["id"] for i in body["items"]] == [overdue["id"]]
    assert body["items"][0]["is_overdue"] is True


def test_overdue_combined_with_status_filter(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h)
    pending_late = create_invoice(client, ops_h, vendor["id"], due_date="2000-01-15")
    approved_late = create_invoice(client, ops_h, vendor["id"], due_date="2000-01-20")
    client.patch(f"{ENDPOINT}/{approved_late['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    body = client.get(f"{ENDPOINT}?overdue=true&payment_status=pending", headers=viewer_h).json()
    assert [i["id"] for i in body["items"]] == [pending_late["id"]]


def test_get_invoice_detail(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, name="Detail Invoice Vendor")
    invoice = create_invoice(client, ops_h, vendor["id"])
    body = client.get(f"{ENDPOINT}/{invoice['id']}", headers=viewer_h).json()
    assert body["id"] == invoice["id"]
    assert body["vendor_name"] == "Detail Invoice Vendor"


def test_get_invoice_unknown_returns_404(client, viewer_h):
    assert client.get(f"{ENDPOINT}/64b000000000000000000000", headers=viewer_h).status_code == 404


def test_patch_pending_invoice_amount_and_due_date(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"], amount_inr=1000.0)
    response = client.patch(
        f"{ENDPOINT}/{invoice['id']}", json={"amount_inr": 1500.456, "due_date": "2999-12-31"}, headers=ops_h
    )
    assert response.status_code == 200
    assert response.json()["amount_inr"] == 1500.46
    assert response.json()["due_date"] == "2999-12-31"


def test_patch_ignores_null_fields(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"], amount_inr=1000.0)
    response = client.patch(f"{ENDPOINT}/{invoice['id']}", json={"amount_inr": None, "notes": "Revised"}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["amount_inr"] == 1000.0
    assert response.json()["notes"] == "Revised"


def test_patch_approved_invoice_conflicts(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{invoice['id']}", json={"amount_inr": 10}, headers=ops_h)
    assert response.status_code == 409


def test_patch_rejects_zero_amount(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    assert client.patch(f"{ENDPOINT}/{invoice['id']}", json={"amount_inr": 0}, headers=ops_h).status_code == 422


def test_patch_unknown_invoice_returns_404(client, ops_h):
    assert client.patch(f"{ENDPOINT}/64b000000000000000000000", json={"notes": "x"}, headers=ops_h).status_code == 404


def test_pending_to_approved_is_allowed(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["payment_status"] == "approved"


def test_approved_to_paid_sets_paid_on(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "paid"}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["payment_status"] == "paid"
    assert response.json()["paid_on"] is not None


def test_pending_cannot_jump_to_paid(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "paid"}, headers=ops_h)
    assert response.status_code == 409


def test_paid_is_terminal(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "paid"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    assert response.status_code == 409


def test_approved_cannot_revert_to_pending(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "approved"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "pending"}, headers=ops_h)
    assert response.status_code == 409


def test_same_status_transition_is_rejected(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "pending"}, headers=ops_h)
    assert response.status_code == 409


def test_status_update_unknown_status_rejected(client, ops_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "refunded"}, headers=ops_h)
    assert response.status_code == 422


def test_status_update_unknown_invoice_returns_404(client, ops_h):
    response = client.patch(f"{ENDPOINT}/64b000000000000000000000/status", json={"payment_status": "approved"}, headers=ops_h)
    assert response.status_code == 404


def test_employee_cannot_change_payment_status(client, ops_h, employee_h):
    vendor = create_vendor(client, ops_h)
    invoice = create_invoice(client, ops_h, vendor["id"])
    response = client.patch(f"{ENDPOINT}/{invoice['id']}/status", json={"payment_status": "approved"}, headers=employee_h)
    assert response.status_code == 403
