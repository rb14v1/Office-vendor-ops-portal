import pytest
from pydantic import ValidationError

from app.schemas.item import ItemIn
from app.schemas.roster import RosterIn
from tests.helpers import create_vendor, invoice_payload, item_payload, roster_payload, today
from datetime import timedelta

ITEMS = "/api/items"
ROSTERS = "/api/rosters"
INVOICES = "/api/invoices"

ITEM_REQUIRED = ["name", "category", "unit", "current_stock", "min_threshold", "unit_cost_inr", "vendor_id"]
ROSTER_REQUIRED = [
    "employee_name",
    "employee_code",
    "route_zone",
    "shift",
    "shift_start",
    "pickup_point",
    "travel_date",
]
INVOICE_REQUIRED = [
    "invoice_number",
    "vendor_id",
    "billing_period_start",
    "billing_period_end",
    "amount_inr",
    "due_date",
]


# Supply items

@pytest.mark.parametrize("field", ITEM_REQUIRED)
def test_item_fields_are_mandatory(client, ops_h, field):
    vendor = create_vendor(client, ops_h, category="pantry")
    payload = item_payload(vendor["id"])
    payload.pop(field)
    assert client.post(ITEMS, json=payload, headers=ops_h).status_code == 422


@pytest.mark.parametrize("field", ITEM_REQUIRED)
def test_item_fields_reject_null(client, ops_h, field):
    vendor = create_vendor(client, ops_h, category="pantry")
    payload = item_payload(vendor["id"])
    payload[field] = None
    assert client.post(ITEMS, json=payload, headers=ops_h).status_code == 422


@pytest.mark.parametrize(
    "name",
    ["Tea@Box", "Coffee & Milk", "Tea-Box", "Tea.Box", "Tea_Box", "Tea 2!", "Double  Space", "Café Blend"],
)
def test_item_name_rejects_symbols(name):
    with pytest.raises(ValidationError):
        ItemIn(**item_payload("64b000000000000000000000", name=name))


@pytest.mark.parametrize("name", ["Disposable Cups 200ml Pack of 100", "Hand Wash Refill 1L", "Tea Box"])
def test_item_name_accepts_letters_digits_spaces(name):
    assert ItemIn(**item_payload("64b000000000000000000000", name=name)).name == name


@pytest.mark.parametrize("unit", ["pack", "can", "bottle", "box"])
def test_item_unit_accepts_words(unit):
    assert ItemIn(**item_payload("64b000000000000000000000", unit=unit)).unit == unit


@pytest.mark.parametrize("unit", ["pack1", "500 ml", "box!", "1kg", "pk-2"])
def test_item_unit_rejects_digits_symbols_and_spaces(unit):
    with pytest.raises(ValidationError):
        ItemIn(**item_payload("64b000000000000000000000", unit=unit))


def test_item_name_rule_applies_on_patch(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    item = client.post(ITEMS, json=item_payload(vendor["id"]), headers=ops_h).json()
    assert client.patch(f"{ITEMS}/{item['id']}", json={"name": "Tea@Box"}, headers=ops_h).status_code == 422


def test_item_zero_stock_and_threshold_are_allowed(client, ops_h):
    vendor = create_vendor(client, ops_h, category="pantry")
    response = client.post(ITEMS, json=item_payload(vendor["id"], current_stock=0, min_threshold=0), headers=ops_h)
    assert response.status_code == 201


# Cab rosters

@pytest.mark.parametrize("field", ROSTER_REQUIRED)
def test_roster_fields_are_mandatory(client, employee_h, field):
    payload = roster_payload()
    payload.pop(field)
    assert client.post(ROSTERS, json=payload, headers=employee_h).status_code == 422


@pytest.mark.parametrize("field", ROSTER_REQUIRED)
def test_roster_fields_reject_null(client, employee_h, field):
    assert client.post(ROSTERS, json=roster_payload(**{field: None}), headers=employee_h).status_code == 422


def test_roster_cab_vendor_is_optional(client, employee_h):
    payload = roster_payload()
    payload.pop("vendor_id", None)
    assert client.post(ROSTERS, json=payload, headers=employee_h).status_code == 201


def test_roster_vehicle_number_is_optional(client, employee_h):
    payload = roster_payload()
    payload.pop("vehicle_no", None)
    assert client.post(ROSTERS, json=payload, headers=employee_h).status_code == 201


@pytest.mark.parametrize("code", ["EMP-1042", "EMP 1042", "EMP#1", "E"])
def test_employee_code_rejects_symbols_spaces_and_short_codes(code):
    with pytest.raises(ValidationError):
        RosterIn(**roster_payload(employee_code=code))


def test_employee_code_accepts_letters_and_digits():
    assert RosterIn(**roster_payload(employee_code="EMP1042")).employee_code == "EMP1042"


@pytest.mark.parametrize("zone", ["Zone 2", "Electronic-City", "Hebbal!", "A"])
def test_route_zone_rejects_digits_and_symbols(zone):
    with pytest.raises(ValidationError):
        RosterIn(**roster_payload(route_zone=zone))


def test_route_zone_accepts_multi_word_names():
    assert RosterIn(**roster_payload(route_zone="Electronic City")).route_zone == "Electronic City"


@pytest.mark.parametrize("pickup", ["Gate #2, Block B", "Forum Mall (Metro)", "ab", "Gate 2."])
def test_pickup_point_rejects_symbols_and_short_values(pickup):
    with pytest.raises(ValidationError):
        RosterIn(**roster_payload(pickup_point=pickup))


def test_pickup_point_accepts_letters_digits_spaces():
    assert RosterIn(**roster_payload(pickup_point="Prestige Tech Park Gate 2")).pickup_point


@pytest.mark.parametrize("vehicle", ["KA 01 AB 1234", "KA@01", "KA/01", "-KA01"])
def test_vehicle_number_rejects_spaces_and_symbols(vehicle):
    with pytest.raises(ValidationError):
        RosterIn(**roster_payload(vehicle_no=vehicle))


def test_vehicle_number_accepts_hyphenated_plate():
    assert RosterIn(**roster_payload(vehicle_no="KA-01-AB-1234")).vehicle_no == "KA-01-AB-1234"


def test_roster_travel_date_yesterday_rejected(client, employee_h):
    yesterday = (today() - timedelta(days=1)).isoformat()
    assert client.post(ROSTERS, json=roster_payload(travel_date=yesterday), headers=employee_h).status_code == 422


def test_roster_travel_date_today_accepted(client, employee_h):
    assert client.post(ROSTERS, json=roster_payload(travel_date=today().isoformat()), headers=employee_h).status_code == 201


def test_roster_shift_start_must_be_a_time(client, employee_h):
    assert client.post(ROSTERS, json=roster_payload(shift_start="9pm"), headers=employee_h).status_code == 422


# Vendor invoices

@pytest.mark.parametrize("field", INVOICE_REQUIRED)
def test_invoice_fields_are_mandatory(client, ops_h, field):
    vendor = create_vendor(client, ops_h)
    payload = invoice_payload(vendor["id"])
    payload.pop(field)
    assert client.post(INVOICES, json=payload, headers=ops_h).status_code == 422


@pytest.mark.parametrize("field", INVOICE_REQUIRED)
def test_invoice_fields_reject_null(client, ops_h, field):
    vendor = create_vendor(client, ops_h)
    payload = invoice_payload(vendor["id"])
    payload[field] = None
    assert client.post(INVOICES, json=payload, headers=ops_h).status_code == 422


def test_invoice_notes_are_optional(client, ops_h):
    vendor = create_vendor(client, ops_h)
    payload = invoice_payload(vendor["id"])
    payload.pop("notes", None)
    assert client.post(INVOICES, json=payload, headers=ops_h).status_code == 201


@pytest.mark.parametrize("number", ["INV#1", "INV 1", "INV.1", "INV,1"])
def test_invoice_number_rejects_symbols_and_spaces(client, ops_h, number):
    vendor = create_vendor(client, ops_h)
    assert client.post(INVOICES, json=invoice_payload(vendor["id"], number), headers=ops_h).status_code == 422
