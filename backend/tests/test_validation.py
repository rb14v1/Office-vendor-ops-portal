import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginIn, RegisterIn
from app.schemas.roster import RosterIn
from app.schemas.vendor import VendorIn, VendorUpdate
from tests.helpers import create_vendor, roster_payload, vendor_payload

VALID_NAMES = ["Ravi Kumar", "Asha", "Jo", "Mary Ann Lee"]
INVALID_NAMES = [
    "José Álvarez",
    "Anne-Marie",
    "D'Souza",
    "Ravi123",
    "R2D2",
    "Ravi@#1",
    "Ravi_Kumar",
    "Ravi.K",
    "Ravi  Kumar",
    " Ravi",
    "Ravi ",
    "Ravi\tKumar",
    "1234",
    "Ravi!",
    "A",
    "A" * 81,
]

VALID_EMAILS = [
    "ravi@vendorops.in",
    "ravi@vendorops.com",
    "ravi@vendorops.org",
    "RAVI@VENDOROPS.IN",
    "ravi@vendorops.Com",
    "anita@brewline.co.in",
    "ravi@a.b.com",
    "ravi.kumar+ops@vendorops.in",
]
INVALID_EMAILS = [
    "ravi@vendorops.xyz",
    "ravi@vendorops.net",
    "ravi@vendorops.co",
    "ravi@vendorops.inc",
    "ravi@vendorops.edu",
    "ravi@vendorops.uk",
    "ravi@vendorops.in.uk",
    "ravi@vendorops",
    "ravi@localhost",
    "ravi.vendorops.in",
    "ravi@@vendorops.in",
]


def register(**overrides):
    payload = {"name": "Ravi Kumar", "email": "ravi@vendorops.in", "password": "Secret123"} | overrides
    return RegisterIn(**payload)


@pytest.mark.parametrize("name", VALID_NAMES)
def test_register_accepts_letter_only_names(name):
    assert register(name=name).name == name


@pytest.mark.parametrize("name", INVALID_NAMES)
def test_register_rejects_names_with_digits_symbols_or_bad_spacing(name):
    with pytest.raises(ValidationError):
        register(name=name)


@pytest.mark.parametrize("email", VALID_EMAILS)
def test_register_accepts_in_com_org_domains(email):
    assert register(email=email).email.lower().endswith((".in", ".com", ".org"))


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_register_rejects_other_domains(email):
    with pytest.raises(ValidationError):
        register(email=email)


def test_domain_error_message_is_clear():
    with pytest.raises(ValidationError) as info:
        register(email="ravi@vendorops.xyz")
    assert "Email must end in .in, .com or .org" in str(info.value)


def test_name_error_message_is_clear():
    with pytest.raises(ValidationError) as info:
        register(name="Ravi123")
    assert "letters and single spaces only" in str(info.value)


@pytest.mark.parametrize("email", VALID_EMAILS)
def test_login_applies_same_email_rule(email):
    assert LoginIn(email=email, password="x").email


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_login_rejects_other_domains(email):
    with pytest.raises(ValidationError):
        LoginIn(email=email, password="x")


def test_vendor_contact_name_and_email_rules():
    base = vendor_payload()
    assert VendorIn(**base).contact_name == "Meera Iyer"
    with pytest.raises(ValidationError):
        VendorIn(**(base | {"contact_name": "Meera 2"}))
    with pytest.raises(ValidationError):
        VendorIn(**(base | {"contact_email": "meera@saffrontable.xyz"}))


def test_vendor_update_applies_rules_only_when_supplied():
    assert VendorUpdate().contact_email is None
    with pytest.raises(ValidationError):
        VendorUpdate(contact_email="meera@saffrontable.net")
    with pytest.raises(ValidationError):
        VendorUpdate(contact_name="Meera#")


@pytest.mark.parametrize("name", ["Techbridge IT Facility Pvt Ltd 2", "Pantry 24 Seven", "Office Tea 100"])
def test_vendor_name_accepts_letters_digits_and_single_spaces(name):
    assert VendorIn(**vendor_payload(name=name)).name == name


@pytest.mark.parametrize(
    "name",
    ["Mysuru Snacks & Beverages", "Tech@Bridge", "Vendor #1", "Fresh-Bite", "Dot.Co", "Under_Score", "Double  Space", "Trailing ", "Café Noir"],
)
def test_vendor_name_rejects_symbols_and_bad_spacing(name):
    with pytest.raises(ValidationError):
        VendorIn(**vendor_payload(name=name))


def test_roster_employee_name_rule():
    assert RosterIn(**roster_payload(employee_name="Aditya Kulkarni")).employee_name
    with pytest.raises(ValidationError):
        RosterIn(**roster_payload(employee_name="Aditya 42"))


# API-level checks: the rules must surface as 422 responses.

def test_register_api_rejects_digits_in_name(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ravi123", "email": "ravi@vendorops.in", "password": "Secret123"},
    )
    assert response.status_code == 422


def test_register_api_rejects_disallowed_domain(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ravi Kumar", "email": "ravi@vendorops.xyz", "password": "Secret123"},
    )
    assert response.status_code == 422
    assert "Email must end in .in, .com or .org" in str(response.json()["detail"])


def test_register_api_accepts_com_domain(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ravi Kumar", "email": "ravi@vendorops.com", "password": "Secret123"},
    )
    assert response.status_code == 201


def test_login_api_rejects_disallowed_domain(client):
    response = client.post("/api/auth/login", json={"email": "ravi@vendorops.net", "password": "x"})
    assert response.status_code == 422


def test_vendor_api_rejects_bad_contact_email(client, ops_h):
    response = client.post("/api/vendors", json=vendor_payload(contact_email="meera@saffrontable.xyz"), headers=ops_h)
    assert response.status_code == 422


def test_vendor_api_rejects_digits_in_contact_name(client, ops_h):
    response = client.post("/api/vendors", json=vendor_payload(contact_name="Meera 2"), headers=ops_h)
    assert response.status_code == 422


def test_vendor_patch_api_rejects_bad_contact_email(client, ops_h):
    vendor = create_vendor(client, ops_h)
    response = client.patch(f"/api/vendors/{vendor['id']}", json={"contact_email": "x@y.net"}, headers=ops_h)
    assert response.status_code == 422


def test_roster_api_rejects_digits_in_employee_name(client, employee_h):
    response = client.post("/api/rosters", json=roster_payload(employee_name="Aditya 42"), headers=employee_h)
    assert response.status_code == 422
