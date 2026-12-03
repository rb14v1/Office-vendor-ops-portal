import pytest

from app.db import serialize, to_oid
from app.models.constants import PaymentStatus, Role, RosterStatus
from app.services.errors import InvalidTransition
from app.services.inventory import stock_status, suggested_restock_quantity
from app.services.invoice import ensure_payment_transition, is_overdue
from app.services.roster import ensure_roster_transition


@pytest.mark.parametrize(
    "current_stock, min_threshold, expected",
    [(0, 0, "out_of_stock"), (0, 5, "out_of_stock"), (3, 5, "low_stock"), (5, 5, "low_stock"), (6, 5, "in_stock")],
)
def test_stock_status_boundaries(current_stock, min_threshold, expected):
    assert stock_status({"current_stock": current_stock, "min_threshold": min_threshold}) == expected


@pytest.mark.parametrize(
    "stock, threshold, on_order, expected",
    [(3, 10, 0, 17), (0, 5, 0, 10), (25, 10, 0, 1), (4, 10, 6, 10), (2, 10, 20, 1)],
)
def test_suggested_restock_quantity(stock, threshold, on_order, expected):
    item = {"current_stock": stock, "min_threshold": threshold, "on_order": on_order}
    assert suggested_restock_quantity(item) == expected


def test_suggested_quantity_without_on_order_field():
    assert suggested_restock_quantity({"current_stock": 0, "min_threshold": 4}) == 8


@pytest.mark.parametrize(
    "current, target",
    [
        (RosterStatus.requested, RosterStatus.assigned),
        (RosterStatus.requested, RosterStatus.cancelled),
        (RosterStatus.assigned, RosterStatus.completed),
        (RosterStatus.assigned, RosterStatus.cancelled),
    ],
)
def test_allowed_roster_transitions(current, target):
    ensure_roster_transition(current, target)


@pytest.mark.parametrize(
    "current, target",
    [
        (RosterStatus.requested, RosterStatus.completed),
        (RosterStatus.requested, RosterStatus.requested),
        (RosterStatus.assigned, RosterStatus.requested),
        (RosterStatus.completed, RosterStatus.cancelled),
        (RosterStatus.cancelled, RosterStatus.assigned),
    ],
)
def test_forbidden_roster_transitions(current, target):
    with pytest.raises(InvalidTransition):
        ensure_roster_transition(current, target)


@pytest.mark.parametrize("current, target", [("pending", "approved"), ("approved", "paid")])
def test_allowed_payment_transitions(current, target):
    ensure_payment_transition(current, target)


@pytest.mark.parametrize(
    "current, target",
    [("pending", "paid"), ("approved", "pending"), ("paid", "approved"), ("paid", "paid"), ("pending", "pending")],
)
def test_forbidden_payment_transitions(current, target):
    with pytest.raises(InvalidTransition):
        ensure_payment_transition(current, target)


def test_is_overdue_only_when_unpaid_and_past_due():
    assert is_overdue({"payment_status": "pending", "due_date": "2000-01-01"}, "2026-01-01") is True
    assert is_overdue({"payment_status": "approved", "due_date": "2000-01-01"}, "2026-01-01") is True
    assert is_overdue({"payment_status": "paid", "due_date": "2000-01-01"}, "2026-01-01") is False
    assert is_overdue({"payment_status": "pending", "due_date": "2999-01-01"}, "2026-01-01") is False


def test_is_overdue_not_triggered_on_due_day():
    assert is_overdue({"payment_status": "pending", "due_date": "2026-01-01"}, "2026-01-01") is False


def test_serialize_maps_id_and_object_ids():
    oid = to_oid("64b000000000000000000001")
    result = serialize({"_id": oid, "vendor_id": oid, "name": "Vendor"})
    assert result == {"id": "64b000000000000000000001", "vendor_id": "64b000000000000000000001", "name": "Vendor"}


def test_serialize_keeps_plain_values():
    assert serialize({"_id": to_oid("64b000000000000000000002"), "count": 3, "tags": ["a"]})["count"] == 3


def test_to_oid_rejects_garbage():
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as info:
        to_oid("zzz")
    assert info.value.status_code == 404


def test_enum_values_match_api_contract():
    assert {r.value for r in Role} == {"admin", "ops_manager", "employee", "viewer"}
    assert {p.value for p in PaymentStatus} == {"pending", "approved", "paid"}
    assert {s.value for s in RosterStatus} == {"requested", "assigned", "completed", "cancelled"}
