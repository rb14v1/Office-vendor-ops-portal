from tests.helpers import create_invoice, create_item, create_vendor, item_payload

ITEMS = "/api/items"
ORDERS = "/api/restock-orders"


def test_create_item_returns_derived_fields(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=12, min_threshold=10)
    assert item["stock_status"] == "in_stock"
    assert item["on_order"] == 0
    assert item["vendor_name"] == vendor["name"]
    assert item["suggested_restock_quantity"] == 8


def test_create_item_by_employee_is_forbidden(client, ops_h, employee_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    response = client.post(ITEMS, json=item_payload(vendor["id"]), headers=employee_h)
    assert response.status_code == 403


def test_create_item_unknown_vendor_returns_404(client, ops_h):
    from tests.helpers import item_payload

    response = client.post(ITEMS, json=item_payload("64b000000000000000000000"), headers=ops_h)
    assert response.status_code == 404


def test_create_item_rejects_unknown_category(client, ops_h):
    from tests.helpers import item_payload

    vendor = create_vendor(client, ops_h, category="pantry")
    response = client.post(ITEMS, json=item_payload(vendor["id"], category="furniture"), headers=ops_h)
    assert response.status_code == 422


def test_create_item_rejects_negative_stock(client, ops_h):
    from tests.helpers import item_payload

    vendor = create_vendor(client, ops_h, category="pantry")
    assert client.post(ITEMS, json=item_payload(vendor["id"], current_stock=-1), headers=ops_h).status_code == 422


def test_create_item_rejects_zero_unit_cost(client, ops_h):
    from tests.helpers import item_payload

    vendor = create_vendor(client, ops_h, category="pantry")
    assert client.post(ITEMS, json=item_payload(vendor["id"], unit_cost_inr=0), headers=ops_h).status_code == 422


def test_create_item_rejects_missing_vendor(client, ops_h):
    from tests.helpers import item_payload

    payload = item_payload("x")
    payload.pop("vendor_id")
    assert client.post(ITEMS, json=payload, headers=ops_h).status_code == 422


def test_stock_status_out_of_stock_when_zero(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=0, min_threshold=5)
    assert item["stock_status"] == "out_of_stock"


def test_stock_status_low_when_at_threshold(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=10, min_threshold=10)
    assert item["stock_status"] == "low_stock"


def test_stock_status_in_stock_above_threshold(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=11, min_threshold=10)
    assert item["stock_status"] == "in_stock"


def test_list_items_low_stock_filter(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    create_item(client, ops_h, vendor["id"], name="Healthy Stock Item", current_stock=50, min_threshold=5)
    create_item(client, ops_h, vendor["id"], name="Running Low Item", current_stock=2, min_threshold=5)
    body = client.get(f"{ITEMS}?low_stock=true", headers=viewer_h).json()
    assert [i["name"] for i in body["items"]] == ["Running Low Item"]


def test_list_items_category_filter(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    create_item(client, ops_h, vendor["id"], name="Coffee Powder Pack", category="coffee")
    create_item(client, ops_h, vendor["id"], name="Green Tea Box", category="tea")
    body = client.get(f"{ITEMS}?category=tea", headers=viewer_h).json()
    assert body["total"] == 1
    assert body["items"][0]["category"] == "tea"


def test_list_items_vendor_filter(client, ops_h, viewer_h):
    v1 = create_vendor(client, ops_h, category="pantry", name="First Pantry Vendor")
    v2 = create_vendor(client, ops_h, category="pantry", name="Second Pantry Vendor")
    create_item(client, ops_h, v1["id"], name="Item For First")
    create_item(client, ops_h, v2["id"], name="Item For Second")
    body = client.get(f"{ITEMS}?vendor_id={v2['id']}", headers=viewer_h).json()
    assert [i["name"] for i in body["items"]] == ["Item For Second"]


def test_list_items_invalid_vendor_filter_returns_404(client, viewer_h):
    assert client.get(f"{ITEMS}?vendor_id=bogus", headers=viewer_h).status_code == 404


def test_list_items_pagination(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    for i in range(3):
        create_item(client, ops_h, vendor["id"], name=f"Paged Item {i}")
    body = client.get(f"{ITEMS}?page=2&page_size=2", headers=viewer_h).json()
    assert body["total"] == 3
    assert len(body["items"]) == 1


def test_list_items_requires_auth(client):
    assert client.get(ITEMS).status_code == 401


def test_get_item_detail(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    body = client.get(f"{ITEMS}/{item['id']}", headers=viewer_h).json()
    assert body["id"] == item["id"]
    assert body["vendor_name"] == vendor["name"]


def test_get_item_unknown_returns_404(client, viewer_h):
    assert client.get(f"{ITEMS}/64b000000000000000000000", headers=viewer_h).status_code == 404


def test_patch_item_stock_updates_status(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=20, min_threshold=5)
    response = client.patch(f"{ITEMS}/{item['id']}", json={"current_stock": 0}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["stock_status"] == "out_of_stock"


def test_patch_item_vendor_must_exist(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    response = client.patch(f"{ITEMS}/{item['id']}", json={"vendor_id": "64b000000000000000000000"}, headers=ops_h)
    assert response.status_code == 404


def test_patch_item_changes_vendor(client, ops_h):
    v1 = create_vendor(client, ops_h, category="pantry", name="Original Pantry Vendor")
    v2 = create_vendor(client, ops_h, category="pantry", name="Replacement Pantry Vendor")
    item = create_item(client, ops_h, v1["id"])
    body = client.patch(f"{ITEMS}/{item['id']}", json={"vendor_id": v2["id"]}, headers=ops_h).json()
    assert body["vendor_name"] == "Replacement Pantry Vendor"


def test_patch_item_unknown_returns_404(client, ops_h):
    assert client.patch(f"{ITEMS}/64b000000000000000000000", json={"unit": "box"}, headers=ops_h).status_code == 404


def test_patch_item_rejects_negative_threshold(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    assert client.patch(f"{ITEMS}/{item['id']}", json={"min_threshold": -2}, headers=ops_h).status_code == 422


def test_delete_item_by_admin(client, ops_h, admin_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    assert client.delete(f"{ITEMS}/{item['id']}", headers=admin_h).status_code == 204


def test_ops_manager_cannot_delete_item(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    assert client.delete(f"{ITEMS}/{item['id']}", headers=ops_h).status_code == 403


def test_delete_item_blocked_when_restock_history_exists(client, ops_h, admin_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 5}, headers=ops_h)
    assert client.delete(f"{ITEMS}/{item['id']}", headers=admin_h).status_code == 409


def test_raise_restock_uses_suggested_quantity_when_no_body(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=3, min_threshold=10, unit_cost_inr=65.0)
    response = client.post(f"{ITEMS}/{item['id']}/restock-requests", headers=ops_h)
    assert response.status_code == 201
    order = response.json()
    assert order["quantity"] == 17
    assert order["total_inr"] == 1105.0
    assert order["status"] == "requested"
    assert order["vendor_id"] == vendor["id"]


def test_raise_restock_with_explicit_quantity(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], unit_cost_inr=100.0)
    order = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 7}, headers=ops_h).json()
    assert order["quantity"] == 7
    assert order["total_inr"] == 700.0


def test_raise_restock_increments_on_order(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 9}, headers=ops_h)
    assert client.get(f"{ITEMS}/{item['id']}", headers=viewer_h).json()["on_order"] == 9


def test_duplicate_open_restock_request_conflicts(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    first = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 4}, headers=ops_h)
    second = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 4}, headers=ops_h)
    assert first.status_code == 201
    assert second.status_code == 409


def test_employee_can_raise_restock_request(client, ops_h, employee_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    assert client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 2}, headers=employee_h).status_code == 201


def test_viewer_cannot_raise_restock_request(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    assert client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 2}, headers=viewer_h).status_code == 403


def test_raise_restock_rejects_zero_quantity(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    assert client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 0}, headers=ops_h).status_code == 422


def test_raise_restock_rejects_quantity_over_limit(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    assert client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 10001}, headers=ops_h).status_code == 422


def test_raise_restock_unknown_item_returns_404(client, ops_h):
    assert client.post(f"{ITEMS}/64b000000000000000000000/restock-requests", headers=ops_h).status_code == 404


def test_receive_order_increases_stock_and_clears_on_order(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=2, min_threshold=10)
    order = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 8}, headers=ops_h).json()
    received = client.post(f"{ORDERS}/{order['id']}/receive", headers=ops_h)
    assert received.status_code == 200
    assert received.json()["status"] == "received"
    assert received.json()["received_at"] is not None
    updated = client.get(f"{ITEMS}/{item['id']}", headers=viewer_h).json()
    assert updated["current_stock"] == 10
    assert updated["on_order"] == 0
    assert updated["stock_status"] == "low_stock"


def test_receive_order_twice_conflicts(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"], current_stock=0)
    order = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 5}, headers=ops_h).json()
    assert client.post(f"{ORDERS}/{order['id']}/receive", headers=ops_h).status_code == 200
    assert client.post(f"{ORDERS}/{order['id']}/receive", headers=ops_h).status_code == 409


def test_receive_unknown_order_returns_404(client, ops_h):
    assert client.post(f"{ORDERS}/64b000000000000000000000/receive", headers=ops_h).status_code == 404


def test_receive_requires_write_role(client, ops_h, employee_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    order = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 5}, headers=ops_h).json()
    assert client.post(f"{ORDERS}/{order['id']}/receive", headers=employee_h).status_code == 403


def test_new_request_allowed_after_previous_received(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = create_item(client, ops_h, vendor["id"])
    first = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 5}, headers=ops_h).json()
    client.post(f"{ORDERS}/{first['id']}/receive", headers=ops_h)
    second = client.post(f"{ITEMS}/{item['id']}/restock-requests", json={"quantity": 3}, headers=ops_h)
    assert second.status_code == 201


def test_list_restock_orders_filters_by_status(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    a = create_item(client, ops_h, vendor["id"], name="Item Alpha")
    b = create_item(client, ops_h, vendor["id"], name="Item Beta")
    first = client.post(f"{ITEMS}/{a['id']}/restock-requests", json={"quantity": 1}, headers=ops_h).json()
    client.post(f"{ITEMS}/{b['id']}/restock-requests", json={"quantity": 1}, headers=ops_h)
    client.post(f"{ORDERS}/{first['id']}/receive", headers=ops_h)
    requested = client.get(f"{ORDERS}?status=requested", headers=viewer_h).json()
    received = client.get(f"{ORDERS}?status=received", headers=viewer_h).json()
    assert requested["total"] == 1
    assert received["total"] == 1


def test_list_restock_orders_filters_by_item(client, ops_h, viewer_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    a = create_item(client, ops_h, vendor["id"], name="Filter Item A")
    b = create_item(client, ops_h, vendor["id"], name="Filter Item B")
    client.post(f"{ITEMS}/{a['id']}/restock-requests", json={"quantity": 1}, headers=ops_h)
    client.post(f"{ITEMS}/{b['id']}/restock-requests", json={"quantity": 2}, headers=ops_h)
    body = client.get(f"{ORDERS}?item_id={b['id']}", headers=viewer_h).json()
    assert body["total"] == 1
    assert body["items"][0]["quantity"] == 2


def test_list_restock_orders_rejects_unknown_status(client, viewer_h):
    assert client.get(f"{ORDERS}?status=shipped", headers=viewer_h).status_code == 422


def test_list_restock_orders_requires_auth(client):
    assert client.get(ORDERS).status_code == 401


def test_invoice_helper_is_available_for_item_vendor_checks(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    create_invoice(client, ops_h, vendor["id"])
    assert client.get(f"/api/vendors/{vendor['id']}", headers=ops_h).json()["total_billed_inr"] == 50000.0
