from tests.helpers import create_invoice, create_item, create_roster, create_vendor, vendor_payload

ENDPOINT = "/api/vendors"


def test_ops_manager_creates_vendor(client, ops_h):
    response = client.post(ENDPOINT, json=vendor_payload(), headers=ops_h)
    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["category"] == "catering"
    assert body["sla_status"] == "active"
    assert body["renewal_date"] == vendor_payload()["renewal_date"]
    assert body["rating"] == 4.5
    assert "_id" not in body


def test_admin_creates_vendor(client, admin_h):
    assert client.post(ENDPOINT, json=vendor_payload(), headers=admin_h).status_code == 201


def test_sla_status_is_mandatory(client, ops_h):
    payload = vendor_payload()
    payload.pop("sla_status")
    assert client.post(ENDPOINT, json=payload, headers=ops_h).status_code == 422


def test_employee_cannot_create_vendor(client, employee_h):
    assert client.post(ENDPOINT, json=vendor_payload(), headers=employee_h).status_code == 403


def test_viewer_cannot_create_vendor(client, viewer_h):
    assert client.post(ENDPOINT, json=vendor_payload(), headers=viewer_h).status_code == 403


def test_create_vendor_requires_auth(client):
    assert client.post(ENDPOINT, json=vendor_payload()).status_code == 401


def test_create_vendor_rejects_unknown_category(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(category="laundry"), headers=ops_h).status_code == 422


def test_create_vendor_rejects_unknown_sla_status(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(sla_status="closed"), headers=ops_h).status_code == 422


def test_create_vendor_rejects_rating_above_five(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(rating=6), headers=ops_h).status_code == 422


def test_create_vendor_rejects_negative_rating(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(rating=-0.1), headers=ops_h).status_code == 422


def test_create_vendor_rejects_invalid_phone(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(contact_phone="call me"), headers=ops_h).status_code == 422


def test_create_vendor_rejects_invalid_contact_email(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(contact_email="meera@"), headers=ops_h).status_code == 422


def test_create_vendor_rejects_invalid_renewal_date(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(renewal_date="31-06-2027"), headers=ops_h).status_code == 422


def test_create_vendor_rejects_missing_required_field(client, ops_h):
    payload = vendor_payload()
    payload.pop("contact_name")
    assert client.post(ENDPOINT, json=payload, headers=ops_h).status_code == 422


def test_create_vendor_rejects_single_character_name(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(name="A"), headers=ops_h).status_code == 422


def test_list_vendors_returns_pagination_envelope(client, ops_h, viewer_h):
    for i in range(3):
        create_vendor(client, ops_h, name=f"Vendor Number {i}")
    response = client.get(ENDPOINT, headers=viewer_h)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["page"] == 1
    assert body["page_size"] == 20
    assert len(body["items"]) == 3


def test_list_vendors_requires_auth(client):
    assert client.get(ENDPOINT).status_code == 401


def test_list_vendors_sorted_by_name(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Zeta Catering")
    create_vendor(client, ops_h, name="Alpha Catering")
    names = [v["name"] for v in client.get(ENDPOINT, headers=viewer_h).json()["items"]]
    assert names == sorted(names)


def test_filter_vendors_by_category(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Cab Vendor One", category="cab_transport")
    create_vendor(client, ops_h, name="Pantry Vendor One", category="pantry")
    body = client.get(f"{ENDPOINT}?category=cab_transport", headers=viewer_h).json()
    assert body["total"] == 1
    assert body["items"][0]["category"] == "cab_transport"


def test_filter_vendors_by_sla_status(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Paused Vendor", sla_status="paused")
    create_vendor(client, ops_h, name="Active Vendor", sla_status="active")
    body = client.get(f"{ENDPOINT}?sla_status=paused", headers=viewer_h).json()
    assert [v["name"] for v in body["items"]] == ["Paused Vendor"]


def test_filter_vendors_with_invalid_category_returns_422(client, viewer_h):
    assert client.get(f"{ENDPOINT}?category=unknown", headers=viewer_h).status_code == 422


def test_search_matches_vendor_name_case_insensitively(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Saffron Table Catering")
    create_vendor(client, ops_h, name="Techbridge IT Facility")
    body = client.get(f"{ENDPOINT}?q=saffron", headers=viewer_h).json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Saffron Table Catering"


def test_search_matches_contact_name(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Contact Test Vendor", contact_name="Vikram Joshi")
    body = client.get(f"{ENDPOINT}?q=vikram", headers=viewer_h).json()
    assert body["total"] == 1


def test_search_treats_regex_characters_literally(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Plain Vendor Name")
    response = client.get(f"{ENDPOINT}?q=(.*", headers=viewer_h)
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_blank_search_returns_all_vendors(client, ops_h, viewer_h):
    create_vendor(client, ops_h, name="Vendor One Name")
    create_vendor(client, ops_h, name="Vendor Two Name")
    assert client.get(f"{ENDPOINT}?q=%20%20", headers=viewer_h).json()["total"] == 2


def test_pagination_splits_results(client, ops_h, viewer_h):
    for i in range(5):
        create_vendor(client, ops_h, name=f"Paged Vendor {i}")
    page_one = client.get(f"{ENDPOINT}?page=1&page_size=2", headers=viewer_h).json()
    page_three = client.get(f"{ENDPOINT}?page=3&page_size=2", headers=viewer_h).json()
    assert len(page_one["items"]) == 2
    assert len(page_three["items"]) == 1
    assert page_one["total"] == 5
    assert {v["id"] for v in page_one["items"]}.isdisjoint({v["id"] for v in page_three["items"]})


def test_page_beyond_end_returns_empty_items(client, ops_h, viewer_h):
    create_vendor(client, ops_h)
    body = client.get(f"{ENDPOINT}?page=9&page_size=5", headers=viewer_h).json()
    assert body["items"] == []
    assert body["total"] == 1


def test_page_size_zero_is_rejected(client, viewer_h):
    assert client.get(f"{ENDPOINT}?page_size=0", headers=viewer_h).status_code == 422


def test_page_size_over_limit_is_rejected(client, viewer_h):
    assert client.get(f"{ENDPOINT}?page_size=101", headers=viewer_h).status_code == 422


def test_page_zero_is_rejected(client, viewer_h):
    assert client.get(f"{ENDPOINT}?page=0", headers=viewer_h).status_code == 422


def test_get_vendor_detail_includes_linked_records(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="cab_transport", name="Namma Cab Connect")
    create_invoice(client, ops_h, vendor["id"], amount_inr=1000.0)
    create_invoice(client, ops_h, vendor["id"], amount_inr=2500.5)
    create_roster(client, ops_h, employee_name="Linked Roster", vendor_id=vendor["id"])
    item_vendor = create_vendor(client, ops_h, name="Pantry Linked Vendor", category="pantry")
    create_item(client, ops_h, item_vendor["id"])

    response = client.get(f"{ENDPOINT}/{vendor['id']}", headers=viewer_h)
    assert response.status_code == 200
    body = response.json()
    assert body["vendor"]["id"] == vendor["id"]
    assert len(body["invoices"]) == 2
    assert len(body["rosters"]) == 1
    assert body["restock_orders"] == []
    assert body["items"] == []
    assert body["total_billed_inr"] == 3500.5


def test_vendor_detail_for_pantry_vendor_shows_items(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry", name="Pantry With Items")
    create_item(client, ops_h, vendor["id"], name="Tea Bags Box")
    body = client.get(f"{ENDPOINT}/{vendor['id']}", headers=viewer_h).json()
    assert [item["name"] for item in body["items"]] == ["Tea Bags Box"]


def test_vendor_detail_unknown_returns_404(client, viewer_h):
    assert client.get(f"{ENDPOINT}/64b000000000000000000000", headers=viewer_h).status_code == 404


def test_vendor_detail_invalid_id_returns_404(client, viewer_h):
    assert client.get(f"{ENDPOINT}/not-an-object-id", headers=viewer_h).status_code == 404


def test_vendor_detail_requires_auth(client, ops_h):
    vendor = create_vendor(client, ops_h)
    assert client.get(f"{ENDPOINT}/{vendor['id']}").status_code == 401


def test_patch_updates_only_supplied_fields(client, ops_h):
    vendor = create_vendor(client, ops_h, rating=4.0)
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"sla_status": "paused"}, headers=ops_h)
    assert response.status_code == 200
    body = response.json()
    assert body["sla_status"] == "paused"
    assert body["rating"] == 4.0
    assert body["name"] == vendor["name"]
    assert "updated_at" in body


def test_patch_with_empty_body_changes_nothing(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["name"] == vendor["name"]


def test_patch_ignores_explicit_nulls(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"name": None}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["name"] == vendor["name"]


def test_patch_rejects_out_of_range_rating(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"rating": 9}, headers=ops_h)
    assert response.status_code == 422


def test_patch_rejects_invalid_contact_email(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"contact_email": "bad"}, headers=ops_h)
    assert response.status_code == 422


def test_patch_unknown_vendor_returns_404(client, ops_h):
    response = client.patch(f"{ENDPOINT}/64b000000000000000000000", json={"rating": 3}, headers=ops_h)
    assert response.status_code == 404


def test_patch_requires_write_role(client, ops_h, employee_h):
    vendor = create_vendor(client, ops_h)
    assert client.patch(f"{ENDPOINT}/{vendor['id']}", json={"rating": 3}, headers=employee_h).status_code == 403


def test_delete_vendor_by_admin(client, ops_h, admin_h):
    vendor = create_vendor(client, ops_h)
    assert client.delete(f"{ENDPOINT}/{vendor['id']}", headers=admin_h).status_code == 204
    assert client.get(f"{ENDPOINT}/{vendor['id']}", headers=admin_h).status_code == 404


def test_ops_manager_cannot_delete_vendor(client, ops_h):
    vendor = create_vendor(client, ops_h)
    assert client.delete(f"{ENDPOINT}/{vendor['id']}", headers=ops_h).status_code == 403


def test_delete_blocked_when_invoices_linked(client, ops_h, admin_h):
    vendor = create_vendor(client, ops_h)
    create_invoice(client, ops_h, vendor["id"])
    assert client.delete(f"{ENDPOINT}/{vendor['id']}", headers=admin_h).status_code == 409


def test_delete_blocked_when_items_linked(client, ops_h, admin_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    create_item(client, ops_h, vendor["id"])
    assert client.delete(f"{ENDPOINT}/{vendor['id']}", headers=admin_h).status_code == 409


def test_delete_blocked_when_rosters_linked(client, ops_h, admin_h):
    vendor = create_vendor(client, ops_h, category="cab_transport")
    create_roster(client, ops_h, vendor_id=vendor["id"])
    assert client.delete(f"{ENDPOINT}/{vendor['id']}", headers=admin_h).status_code == 409


def test_delete_unknown_vendor_returns_404(client, admin_h):
    assert client.delete(f"{ENDPOINT}/64b000000000000000000000", headers=admin_h).status_code == 404
