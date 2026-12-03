from tests.helpers import create_roster, create_vendor, roster_payload

ENDPOINT = "/api/rosters"


def test_employee_creates_roster_in_requested_status(client, employee_h):
    response = client.post(ENDPOINT, json=roster_payload(), headers=employee_h)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "requested"
    assert body["vendor_id"] is None
    assert body["shift"] == "late_night"
    assert body["travel_date"] == roster_payload()["travel_date"]


def test_admin_and_ops_can_create_roster(client, admin_h, ops_h):
    assert client.post(ENDPOINT, json=roster_payload(), headers=admin_h).status_code == 201
    assert client.post(ENDPOINT, json=roster_payload(), headers=ops_h).status_code == 201


def test_viewer_cannot_create_roster(client, viewer_h):
    assert client.post(ENDPOINT, json=roster_payload(), headers=viewer_h).status_code == 403


def test_create_roster_requires_auth(client):
    assert client.post(ENDPOINT, json=roster_payload()).status_code == 401


def test_create_roster_rejects_unknown_shift(client, employee_h):
    assert client.post(ENDPOINT, json=roster_payload(shift="midnight"), headers=employee_h).status_code == 422


def test_create_roster_rejects_invalid_shift_start(client, employee_h):
    assert client.post(ENDPOINT, json=roster_payload(shift_start="25:00"), headers=employee_h).status_code == 422


def test_create_roster_rejects_minutes_out_of_range(client, employee_h):
    assert client.post(ENDPOINT, json=roster_payload(shift_start="22:75"), headers=employee_h).status_code == 422


def test_create_roster_rejects_bad_travel_date(client, employee_h):
    assert client.post(ENDPOINT, json=roster_payload(travel_date="tomorrow"), headers=employee_h).status_code == 422


def test_create_roster_rejects_short_pickup_point(client, employee_h):
    assert client.post(ENDPOINT, json=roster_payload(pickup_point="HQ"), headers=employee_h).status_code == 422


def test_create_roster_rejects_overlong_vehicle_number(client, employee_h):
    assert client.post(ENDPOINT, json=roster_payload(vehicle_no="X" * 21), headers=employee_h).status_code == 422


def test_create_roster_unknown_vendor_returns_404(client, employee_h):
    response = client.post(ENDPOINT, json=roster_payload(vendor_id="64b000000000000000000000"), headers=employee_h)
    assert response.status_code == 404


def test_create_roster_rejects_non_cab_vendor(client, ops_h, employee_h):
    pantry = create_vendor(client, ops_h, category="pantry")
    response = client.post(ENDPOINT, json=roster_payload(vendor_id=pantry["id"]), headers=employee_h)
    assert response.status_code == 422


def test_create_roster_accepts_cab_vendor(client, ops_h, employee_h):
    cab = create_vendor(client, ops_h, category="cab_transport", name="Cab Partner Ltd")
    body = create_roster(client, employee_h, vendor_id=cab["id"])
    assert body["vendor_id"] == cab["id"]
    assert body["status"] == "requested"


def test_list_rosters_returns_envelope(client, employee_h, viewer_h):
    create_roster(client, employee_h)
    body = client.get(ENDPOINT, headers=viewer_h).json()
    assert body["total"] == 1
    assert body["page"] == 1


def test_list_rosters_requires_auth(client):
    assert client.get(ENDPOINT).status_code == 401


def test_filter_rosters_by_date_range(client, employee_h, viewer_h):
    create_roster(client, employee_h, travel_date="2027-01-05")
    create_roster(client, employee_h, travel_date="2027-02-10")
    create_roster(client, employee_h, travel_date="2027-03-15")
    body = client.get(f"{ENDPOINT}?date_from=2027-02-01&date_to=2027-02-28", headers=viewer_h).json()
    assert body["total"] == 1
    assert body["items"][0]["travel_date"] == "2027-02-10"


def test_filter_rosters_date_from_only(client, employee_h, viewer_h):
    create_roster(client, employee_h, travel_date="2027-01-05")
    create_roster(client, employee_h, travel_date="2027-03-15")
    body = client.get(f"{ENDPOINT}?date_from=2027-02-01", headers=viewer_h).json()
    assert body["total"] == 1


def test_filter_rosters_date_to_only(client, employee_h, viewer_h):
    create_roster(client, employee_h, travel_date="2027-01-05")
    create_roster(client, employee_h, travel_date="2027-03-15")
    body = client.get(f"{ENDPOINT}?date_to=2027-02-01", headers=viewer_h).json()
    assert body["total"] == 1


def test_filter_rosters_rejects_inverted_date_range(client, viewer_h):
    response = client.get(f"{ENDPOINT}?date_from=2027-03-01&date_to=2027-02-01", headers=viewer_h)
    assert response.status_code == 422


def test_filter_rosters_by_shift(client, employee_h, viewer_h):
    create_roster(client, employee_h, shift="morning", shift_start="07:00")
    create_roster(client, employee_h, shift="late_night", shift_start="22:30")
    body = client.get(f"{ENDPOINT}?shift=morning", headers=viewer_h).json()
    assert [r["shift"] for r in body["items"]] == ["morning"]


def test_filter_rosters_by_status(client, employee_h, ops_h, viewer_h):
    first = create_roster(client, employee_h)
    create_roster(client, employee_h)
    client.patch(f"{ENDPOINT}/{first['id']}/status", json={"status": "cancelled"}, headers=ops_h)
    body = client.get(f"{ENDPOINT}?status=cancelled", headers=viewer_h).json()
    assert body["total"] == 1


def test_filter_rosters_combined_filters(client, employee_h, viewer_h):
    create_roster(client, employee_h, shift="evening", shift_start="17:30", travel_date="2027-04-01")
    create_roster(client, employee_h, shift="evening", shift_start="17:30", travel_date="2027-06-01")
    create_roster(client, employee_h, shift="morning", shift_start="07:00", travel_date="2027-04-01")
    body = client.get(f"{ENDPOINT}?shift=evening&date_from=2027-04-01&date_to=2027-04-30", headers=viewer_h).json()
    assert body["total"] == 1


def test_filter_rosters_rejects_unknown_status(client, viewer_h):
    assert client.get(f"{ENDPOINT}?status=unknown", headers=viewer_h).status_code == 422


def test_get_roster_detail(client, employee_h):
    roster = create_roster(client, employee_h)
    assert client.get(f"{ENDPOINT}/{roster['id']}", headers=employee_h).json()["id"] == roster["id"]


def test_get_roster_unknown_returns_404(client, employee_h):
    assert client.get(f"{ENDPOINT}/64b000000000000000000000", headers=employee_h).status_code == 404


def test_assign_requested_roster_with_vendor(client, ops_h, employee_h):
    cab = create_vendor(client, ops_h, category="cab_transport", name="Assign Cab Partner")
    roster = create_roster(client, employee_h)
    response = client.patch(
        f"{ENDPOINT}/{roster['id']}/status",
        json={"status": "assigned", "vendor_id": cab["id"], "vehicle_no": "KA-05-MN-4421"},
        headers=ops_h,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "assigned"
    assert body["vendor_id"] == cab["id"]
    assert body["vehicle_no"] == "KA-05-MN-4421"


def test_assign_without_any_vendor_is_unprocessable(client, ops_h, employee_h):
    roster = create_roster(client, employee_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "assigned"}, headers=ops_h)
    assert response.status_code == 422


def test_assign_with_non_cab_vendor_is_unprocessable(client, ops_h, employee_h):
    pantry = create_vendor(client, ops_h, category="pantry")
    roster = create_roster(client, employee_h)
    response = client.patch(
        f"{ENDPOINT}/{roster['id']}/status", json={"status": "assigned", "vendor_id": pantry["id"]}, headers=ops_h
    )
    assert response.status_code == 422


def test_assign_with_unknown_vendor_returns_404(client, ops_h, employee_h):
    roster = create_roster(client, employee_h)
    response = client.patch(
        f"{ENDPOINT}/{roster['id']}/status",
        json={"status": "assigned", "vendor_id": "64b000000000000000000000"},
        headers=ops_h,
    )
    assert response.status_code == 404


def test_assign_uses_vendor_already_on_roster(client, ops_h, employee_h):
    cab = create_vendor(client, ops_h, category="cab_transport", name="Preset Cab Partner")
    roster = create_roster(client, employee_h, vendor_id=cab["id"])
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "assigned"}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["vendor_id"] == cab["id"]


def test_complete_assigned_roster(client, ops_h, employee_h):
    cab = create_vendor(client, ops_h, category="cab_transport", name="Complete Cab Partner")
    roster = create_roster(client, employee_h, vendor_id=cab["id"])
    client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "assigned"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "completed"}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_cancel_requested_roster(client, ops_h, employee_h):
    roster = create_roster(client, employee_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "cancelled"}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cancel_assigned_roster(client, ops_h, employee_h):
    cab = create_vendor(client, ops_h, category="cab_transport", name="Cancel Cab Partner")
    roster = create_roster(client, employee_h, vendor_id=cab["id"])
    client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "assigned"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "cancelled"}, headers=ops_h)
    assert response.status_code == 200


def test_requested_cannot_jump_to_completed(client, ops_h, employee_h):
    roster = create_roster(client, employee_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "completed"}, headers=ops_h)
    assert response.status_code == 409


def test_completed_roster_is_terminal(client, ops_h, employee_h):
    cab = create_vendor(client, ops_h, category="cab_transport", name="Terminal Cab Partner")
    roster = create_roster(client, employee_h, vendor_id=cab["id"])
    client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "assigned"}, headers=ops_h)
    client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "completed"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "cancelled"}, headers=ops_h)
    assert response.status_code == 409


def test_cancelled_roster_cannot_be_reassigned(client, ops_h, employee_h):
    cab = create_vendor(client, ops_h, category="cab_transport", name="Reassign Cab Partner")
    roster = create_roster(client, employee_h, vendor_id=cab["id"])
    client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "cancelled"}, headers=ops_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "assigned"}, headers=ops_h)
    assert response.status_code == 409


def test_status_update_unknown_status_is_rejected(client, ops_h, employee_h):
    roster = create_roster(client, employee_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "lost"}, headers=ops_h)
    assert response.status_code == 422


def test_status_update_unknown_roster_returns_404(client, ops_h):
    response = client.patch(f"{ENDPOINT}/64b000000000000000000000/status", json={"status": "cancelled"}, headers=ops_h)
    assert response.status_code == 404


def test_employee_cannot_update_roster_status(client, employee_h):
    roster = create_roster(client, employee_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "cancelled"}, headers=employee_h)
    assert response.status_code == 403


def test_viewer_cannot_update_roster_status(client, employee_h, viewer_h):
    roster = create_roster(client, employee_h)
    response = client.patch(f"{ENDPOINT}/{roster['id']}/status", json={"status": "cancelled"}, headers=viewer_h)
    assert response.status_code == 403
