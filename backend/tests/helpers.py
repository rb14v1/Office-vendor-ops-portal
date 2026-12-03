import itertools
from datetime import date, datetime, timedelta, timezone

from app.security import hash_password

PASSWORD = "Passw0rd!"
_counter = itertools.count(1)


def today() -> date:
    return datetime.now(timezone.utc).date()


def month_bounds(months_back: int = 0) -> tuple[str, str]:
    t = today()
    total = t.year * 12 + t.month - 1 - months_back
    start = date(total // 12, total % 12 + 1, 1)
    nxt = date(start.year + (start.month // 12), start.month % 12 + 1, 1)
    return start.isoformat(), (nxt - timedelta(days=1)).isoformat()


def login_headers(client, email: str, password: str = PASSWORD) -> dict:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def insert_user(mongo_db, role: str, email: str | None = None, name: str | None = None) -> str:
    result = mongo_db.users.insert_one({
        "name": name or role.replace("_", " ").title(),
        "email": email or f"{role}@vendorops.in",
        "password_hash": hash_password(PASSWORD),
        "role": role,
        "created_at": datetime.now(timezone.utc),
    })
    return str(result.inserted_id)


def headers_for(client, mongo_db, role: str) -> dict:
    email = f"{role}@vendorops.in"
    insert_user(mongo_db, role, email)
    return login_headers(client, email)


def vendor_payload(**overrides) -> dict:
    payload = {
        "name": "Saffron Table Catering Pvt Ltd",
        "category": "catering",
        "sla_status": "active",
        "renewal_date": (today() + timedelta(days=365)).isoformat(),
        "contact_name": "Meera Iyer",
        "contact_phone": "9845011201",
        "contact_email": "meera@saffrontable.in",
        "rating": 4.5,
    }
    return payload | overrides


def create_vendor(client, headers: dict, **overrides) -> dict:
    response = client.post("/api/vendors", json=vendor_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def item_payload(vendor_id: str, **overrides) -> dict:
    payload = {
        "name": "Arabica Filter Coffee Powder 500g",
        "category": "coffee",
        "unit": "pack",
        "current_stock": 12,
        "min_threshold": 10,
        "unit_cost_inr": 425.0,
        "vendor_id": vendor_id,
    }
    return payload | overrides


def create_item(client, headers: dict, vendor_id: str, **overrides) -> dict:
    response = client.post("/api/items", json=item_payload(vendor_id, **overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def roster_payload(**overrides) -> dict:
    payload = {
        "employee_name": "Aditya Kulkarni",
        "employee_code": "EMP1042",
        "route_zone": "Whitefield",
        "shift": "late_night",
        "shift_start": "22:30",
        "pickup_point": "Prestige Tech Park Gate 2",
        "travel_date": today().isoformat(),
    }
    return payload | overrides


def create_roster(client, headers: dict, **overrides) -> dict:
    response = client.post("/api/rosters", json=roster_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def invoice_payload(vendor_id: str, number: str | None = None, **overrides) -> dict:
    start, end = month_bounds(0)
    payload = {
        "invoice_number": number or f"INV-T-{next(_counter):04d}",
        "vendor_id": vendor_id,
        "billing_period_start": start,
        "billing_period_end": end,
        "amount_inr": 50000.0,
        "due_date": (today() + timedelta(days=15)).isoformat(),
        "notes": None,
    }
    return payload | overrides


def create_invoice(client, headers: dict, vendor_id: str, number: str | None = None, **overrides) -> dict:
    response = client.post("/api/invoices", json=invoice_payload(vendor_id, number, **overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
