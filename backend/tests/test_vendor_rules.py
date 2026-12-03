from datetime import timedelta

import pytest
from bson import ObjectId
from pydantic import ValidationError

from app.schemas.vendor import VendorIn
from tests.helpers import create_vendor, today, vendor_payload

ENDPOINT = "/api/vendors"
MANDATORY_FIELDS = [
    "name",
    "category",
    "sla_status",
    "renewal_date",
    "contact_name",
    "contact_phone",
    "contact_email",
]


@pytest.mark.parametrize("field", MANDATORY_FIELDS)
def test_every_vendor_field_is_mandatory_api(client, ops_h, field):
    payload = vendor_payload()
    payload.pop(field)
    assert client.post(ENDPOINT, json=payload, headers=ops_h).status_code == 422


@pytest.mark.parametrize("field", MANDATORY_FIELDS)
def test_every_vendor_field_rejects_null_api(client, ops_h, field):
    payload = vendor_payload(**{field: None})
    assert client.post(ENDPOINT, json=payload, headers=ops_h).status_code == 422


@pytest.mark.parametrize("field", ["name", "contact_name", "contact_phone", "contact_email", "renewal_date"])
def test_blank_text_and_date_fields_are_rejected(client, ops_h, field):
    assert client.post(ENDPOINT, json=vendor_payload(**{field: ""}), headers=ops_h).status_code == 422


def test_rating_is_optional_api(client, ops_h):
    payload = vendor_payload()
    payload.pop("rating")
    response = client.post(ENDPOINT, json=payload, headers=ops_h)
    assert response.status_code == 201
    assert response.json()["rating"] is None


def test_rating_null_is_accepted_api(client, ops_h):
    response = client.post(ENDPOINT, json=vendor_payload(rating=None), headers=ops_h)
    assert response.status_code == 201
    assert response.json()["rating"] is None


@pytest.mark.parametrize("rating", [0, 2.5, 5])
def test_rating_within_range_is_accepted(rating):
    assert VendorIn(**vendor_payload(rating=rating)).rating == rating


@pytest.mark.parametrize("rating", [-1, 5.1, 6])
def test_rating_out_of_range_is_rejected(rating):
    with pytest.raises(ValidationError):
        VendorIn(**vendor_payload(rating=rating))


@pytest.mark.parametrize("contact_name", ["Meera 2", "Meera#Iyer", "Meera-Iyer", "Meera.Iyer", "Meera Iyer!", "Meera  Iyer"])
def test_contact_name_rejects_digits_and_symbols(client, ops_h, contact_name):
    response = client.post(ENDPOINT, json=vendor_payload(contact_name=contact_name), headers=ops_h)
    assert response.status_code == 422


@pytest.mark.parametrize("phone", ["9845011201", "6000000000", "9999999999"])
def test_phone_accepts_exactly_ten_digits(phone):
    assert VendorIn(**vendor_payload(contact_phone=phone)).contact_phone == phone


@pytest.mark.parametrize(
    "phone",
    [
        "984501120",      # 9 digits
        "98450112011",    # 11 digits
        "+919845011201",  # country code
        "+91 9845011201",
        "984-501-120",
        "98450 11201",    # space
        "98450abcde",
        "",
        "           ",
    ],
)
def test_phone_rejects_anything_but_ten_digits(phone):
    with pytest.raises(ValidationError):
        VendorIn(**vendor_payload(contact_phone=phone))


def test_phone_error_message_is_clear():
    with pytest.raises(ValidationError) as info:
        VendorIn(**vendor_payload(contact_phone="12345"))
    assert "exactly 10 digits" in str(info.value)


def test_renewal_today_is_accepted():
    assert VendorIn(**vendor_payload(renewal_date=today().isoformat())).renewal_date == today()


def test_renewal_far_future_is_accepted():
    assert VendorIn(**vendor_payload(renewal_date=(today() + timedelta(days=3650)).isoformat()))


def test_renewal_yesterday_is_rejected():
    with pytest.raises(ValidationError) as info:
        VendorIn(**vendor_payload(renewal_date=(today() - timedelta(days=1)).isoformat()))
    assert "cannot be in the past" in str(info.value)


def test_renewal_long_past_is_rejected_api(client, ops_h):
    past = (today() - timedelta(days=400)).isoformat()
    assert client.post(ENDPOINT, json=vendor_payload(renewal_date=past), headers=ops_h).status_code == 422


def test_renewal_today_accepted_api(client, ops_h):
    response = client.post(ENDPOINT, json=vendor_payload(renewal_date=today().isoformat()), headers=ops_h)
    assert response.status_code == 201


def test_renewal_not_a_date_rejected_api(client, ops_h):
    assert client.post(ENDPOINT, json=vendor_payload(renewal_date="2026-13-40"), headers=ops_h).status_code == 422


def test_patch_renewal_to_past_date_is_rejected(client, ops_h):
    vendor = create_vendor(client, ops_h)
    past = (today() - timedelta(days=1)).isoformat()
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"renewal_date": past}, headers=ops_h)
    assert response.status_code == 422


def test_patch_renewal_to_future_date_is_accepted(client, ops_h):
    vendor = create_vendor(client, ops_h)
    future = (today() + timedelta(days=30)).isoformat()
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"renewal_date": future}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["renewal_date"] == future


def test_expired_vendor_can_still_be_edited_without_changing_renewal(client, ops_h, mongo_db):
    vendor = create_vendor(client, ops_h)
    yesterday = (today() - timedelta(days=1)).isoformat()
    mongo_db.vendors.update_one({"_id": ObjectId(vendor["id"])}, {"$set": {"renewal_date": yesterday}})

    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"rating": 3.5, "renewal_date": yesterday}, headers=ops_h)
    assert response.status_code == 200
    assert response.json()["rating"] == 3.5
    assert response.json()["renewal_date"] == yesterday


def test_patch_rejects_invalid_phone(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"contact_phone": "+919845011201"}, headers=ops_h)
    assert response.status_code == 422


def test_patch_rejects_symbols_in_vendor_name(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.patch(f"{ENDPOINT}/{vendor['id']}", json={"name": "Tech@Bridge"}, headers=ops_h)
    assert response.status_code == 422


def test_create_rejects_symbols_in_vendor_name_api(client, ops_h):
    response = client.post(ENDPOINT, json=vendor_payload(name="Mysuru Snacks & Beverages"), headers=ops_h)
    assert response.status_code == 422
