import asyncio
import calendar
import random
from datetime import date, timedelta

from motor.motor_asyncio import AsyncIOMotorClient

from app.config import get_settings
from app.db import utcnow
from app.models.constants import COLLECTIONS
from app.models.indexes import ensure_indexes
from app.security import hash_password

DEMO_PASSWORD = "Demo@12345"

USERS = [
    ("Asha Rao", "admin@vendorops.in", "admin"),
    ("Rahul Menon", "ops@vendorops.in", "ops_manager"),
    ("Priya Nair", "employee@vendorops.in", "employee"),
    ("Kiran Shetty", "viewer@vendorops.in", "viewer"),
]

# name, category, sla_status, renewal offset days, contact, phone, email, rating
VENDORS = [
    ("Saffron Table Catering Pvt Ltd", "catering", "active", 210, "Meera Iyer", "9845011201", "meera@saffrontable.in", 4.5),
    ("Filter Coffee Hub Pvt Ltd", "pantry", "active", 95, "Suresh Gowda", "9880023412", "suresh@filtercoffeehub.in", 4.2),
    ("Brewline Pantry Supplies LLP", "pantry", "expiring_soon", 18, "Anita Desai", "9900045671", "anita@brewline.co.in", 3.8),
    ("Namma Cab Connect Pvt Ltd", "cab_transport", "active", 300, "Ravi Kumar", "9740088210", "ravi@nammacab.in", 4.1),
    ("Shuttlewise Transport Services", "cab_transport", "paused", 60, "Farhan Sheikh", "9886073344", "farhan@shuttlewise.in", 3.2),
    ("CleanCore Facility Services", "housekeeping", "active", 150, "Lakshmi Narayan", "8041235678", "lakshmi@cleancore.in", 4.4),
    ("Dhanvantari Hygiene Solutions", "housekeeping", "expiring_soon", 25, "Deepa Shenoy", "9035066120", "deepa@dhanvantari.in", 3.9),
    ("Techbridge IT Facility Pvt Ltd", "it_facility", "active", 400, "Vikram Joshi", "9844090217", "vikram@techbridge.in", 4.6),
    ("Mysuru Snacks and Beverages", "pantry", "active", 75, "Chandrika Rao", "9845077001", "chandrika@mysurusnacks.in", 4.0),
    ("Greenleaf Water Solutions", "pantry", "active", 200, "Imran Qureshi", "9945012009", "imran@greenleafwater.in", 4.3),
]

# name, category, unit, current_stock, min_threshold, unit_cost_inr, vendor index
ITEMS = [
    ("Arabica Filter Coffee Powder 500g", "coffee", "pack", 6, 10, 425.00, 1),
    ("Darjeeling Green Tea 100g", "tea", "box", 14, 8, 310.00, 1),
    ("Assorted Biscuits Family Pack", "snacks", "pack", 3, 12, 180.00, 8),
    ("Roasted Makhana 200g", "snacks", "pack", 0, 6, 240.00, 8),
    ("20L Mineral Water Can", "water", "can", 18, 20, 95.00, 9),
    ("Packaged Drinking Water 1L", "water", "bottle", 120, 60, 22.00, 9),
    ("Facial Tissue Box 100 Sheets", "tissues", "box", 9, 15, 65.00, 2),
    ("Toilet Paper Roll Pack of 10", "tissues", "pack", 25, 10, 340.00, 2),
    ("Floor Cleaner 5L", "cleaning", "can", 4, 5, 410.00, 5),
    ("Hand Wash Refill 1L", "cleaning", "bottle", 11, 6, 185.00, 6),
    ("Disposable Cups 200ml Pack of 100", "other", "pack", 2, 4, 150.00, 2),
]

EMPLOYEES = [
    ("Aditya Kulkarni", "EMP1042"), ("Sneha Pillai", "EMP1057"), ("Rohit Verma", "EMP1063"),
    ("Divya Menon", "EMP1078"), ("Mohammed Irfan", "EMP1081"), ("Pooja Hegde", "EMP1090"),
    ("Karthik Subramanian", "EMP1104"), ("Neha Agarwal", "EMP1117"), ("Suraj Patil", "EMP1122"),
    ("Ananya Bose", "EMP1135"),
]

ZONES = [
    ("Whitefield", "Prestige Tech Park Gate 2"),
    ("Koramangala", "Forum Mall Metro Exit"),
    ("Hebbal", "Embassy Golf Links Block B"),
    ("Electronic City", "Infosys Campus Gate 1"),
    ("Indiranagar", "100 Feet Road Bus Stop"),
]

SHIFT_STARTS = {"morning": "07:00", "general": "09:30", "evening": "17:30", "late_night": "22:30"}

AMOUNT_RANGES = {
    "catering": (80000, 180000),
    "pantry": (15000, 60000),
    "cab_transport": (250000, 600000),
    "housekeeping": (120000, 250000),
    "it_facility": (80000, 300000),
}


def month_start(today: date, months_back: int) -> date:
    total = today.year * 12 + today.month - 1 - months_back
    return date(total // 12, total % 12 + 1, 1)


def build_rosters(today: date, cab_ids: list, employee_id, count: int = 18) -> list[dict]:
    docs = []
    for i in range(count):
        name, code = EMPLOYEES[i % len(EMPLOYEES)]
        zone, pickup = ZONES[i % len(ZONES)]
        shift = random.choice(list(SHIFT_STARTS))
        travel = today + timedelta(days=random.randint(-4, 5))
        if travel < today:
            status = random.choice(["completed", "completed", "cancelled"])
        else:
            status = random.choice(["requested", "assigned", "assigned", "cancelled"])
        assigned = status in ("assigned", "completed")
        docs.append({
            "employee_name": name,
            "employee_code": code,
            "route_zone": zone,
            "shift": shift,
            "shift_start": SHIFT_STARTS[shift],
            "pickup_point": pickup,
            "travel_date": travel.isoformat(),
            "vendor_id": random.choice(cab_ids) if assigned else None,
            "vehicle_no": f"KA-01-AB-{1000 + i}" if assigned else None,
            "status": status,
            "created_by": employee_id,
            "created_at": utcnow(),
            "updated_at": utcnow(),
        })
    return docs


def build_invoices(today: date, vendor_ids: list, vendor_categories: list, user_id) -> list[dict]:
    docs = []
    for vi, (vendor_id, category) in enumerate(zip(vendor_ids, vendor_categories)):
        low, high = AMOUNT_RANGES[category]
        for back in range(6):
            start = month_start(today, back)
            end = date(start.year, start.month, calendar.monthrange(start.year, start.month)[1])
            due = end + timedelta(days=15)
            if back >= 2:
                status, paid_on = "paid", (due - timedelta(days=5)).isoformat()
            elif back == 1:
                status, paid_on = "approved", None
            else:
                status, paid_on = "pending", None
            docs.append({
                "invoice_number": f"INV-{start.year}{start.month:02d}-{vi + 1:02d}",
                "vendor_id": vendor_id,
                "billing_period_start": start.isoformat(),
                "billing_period_end": end.isoformat(),
                "amount_inr": round(random.uniform(low, high), 2),
                "due_date": due.isoformat(),
                "payment_status": status,
                "paid_on": paid_on,
                "notes": None,
                "created_by": user_id,
                "created_at": utcnow(),
                "updated_at": utcnow(),
            })
    return docs


async def main(reset: bool = True) -> None:
    settings = get_settings()
    client = AsyncIOMotorClient(settings.mongo_url, serverSelectionTimeoutMS=5000)
    db = client[settings.mongo_db]
    if reset:
        for name in COLLECTIONS:
            await db.drop_collection(name)
    await ensure_indexes(db)
    random.seed(42)
    today = utcnow().date()

    user_ids = {}
    for name, email, role in USERS:
        result = await db.users.insert_one({
            "name": name,
            "email": email,
            "password_hash": hash_password(DEMO_PASSWORD),
            "role": role,
            "created_at": utcnow(),
        })
        user_ids[role] = result.inserted_id

    vendor_ids, vendor_categories = [], []
    for name, category, sla, offset, contact, phone, email, rating in VENDORS:
        result = await db.vendors.insert_one({
            "name": name,
            "category": category,
            "sla_status": sla,
            "renewal_date": (today + timedelta(days=offset)).isoformat(),
            "contact_name": contact,
            "contact_phone": phone,
            "contact_email": email,
            "rating": rating,
            "created_at": utcnow(),
            "updated_at": utcnow(),
        })
        vendor_ids.append(result.inserted_id)
        vendor_categories.append(category)

    item_ids = []
    for name, category, unit, stock, threshold, cost, vi in ITEMS:
        result = await db.supply_items.insert_one({
            "name": name,
            "category": category,
            "unit": unit,
            "current_stock": stock,
            "min_threshold": threshold,
            "unit_cost_inr": cost,
            "vendor_id": vendor_ids[vi],
            "on_order": 0,
            "created_at": utcnow(),
            "updated_at": utcnow(),
        })
        item_ids.append(result.inserted_id)

    tissue_id = item_ids[6]
    await db.restock_orders.insert_one({
        "item_id": tissue_id,
        "vendor_id": vendor_ids[2],
        "quantity": 20,
        "unit_cost_inr": 65.00,
        "total_inr": 1300.00,
        "status": "requested",
        "requested_by": user_ids["ops_manager"],
        "requested_at": utcnow(),
        "received_at": None,
    })
    await db.supply_items.update_one({"_id": tissue_id}, {"$set": {"on_order": 20}})

    cab_ids = [vendor_ids[3], vendor_ids[4]]
    rosters = build_rosters(today, cab_ids, user_ids["employee"])
    await db.rosters.insert_many(rosters)

    invoices = build_invoices(today, vendor_ids, vendor_categories, user_ids["ops_manager"])
    await db.invoices.insert_many(invoices)

    print(
        f"Seeded {len(USERS)} users, {len(VENDORS)} vendors, {len(ITEMS)} supply items, "
        f"1 open restock order, {len(rosters)} rosters, {len(invoices)} invoices into '{settings.mongo_db}'."
    )
    print(f"Demo logins use password: {DEMO_PASSWORD}")
    client.close()


if __name__ == "__main__":
    asyncio.run(main(reset=True))
