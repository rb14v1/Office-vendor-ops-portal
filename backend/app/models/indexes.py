from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, IndexModel


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.users.create_indexes([
        IndexModel([("email", ASCENDING)], unique=True, name="uniq_user_email"),
    ])
    await db.vendors.create_indexes([
        IndexModel([("name", ASCENDING)], name="vendor_name"),
        IndexModel([("category", ASCENDING), ("sla_status", ASCENDING)], name="vendor_category_sla"),
        IndexModel([("renewal_date", ASCENDING)], name="vendor_renewal"),
    ])
    await db.supply_items.create_indexes([
        IndexModel([("category", ASCENDING)], name="item_category"),
        IndexModel([("vendor_id", ASCENDING)], name="item_vendor"),
        IndexModel([("current_stock", ASCENDING), ("min_threshold", ASCENDING)], name="item_stock_level"),
    ])
    await db.restock_orders.create_indexes([
        IndexModel([("item_id", ASCENDING), ("status", ASCENDING)], name="restock_item_status"),
        IndexModel(
            [("item_id", ASCENDING)],
            unique=True,
            partialFilterExpression={"status": "requested"},
            name="uniq_open_restock_per_item",
        ),
    ])
    await db.rosters.create_indexes([
        IndexModel([("travel_date", ASCENDING), ("status", ASCENDING)], name="roster_date_status"),
        IndexModel([("shift", ASCENDING), ("travel_date", ASCENDING)], name="roster_shift_date"),
        IndexModel([("vendor_id", ASCENDING)], name="roster_vendor"),
    ])
    await db.invoices.create_indexes([
        IndexModel([("invoice_number", ASCENDING)], unique=True, name="uniq_invoice_number"),
        IndexModel([("vendor_id", ASCENDING)], name="invoice_vendor"),
        IndexModel([("payment_status", ASCENDING), ("due_date", ASCENDING)], name="invoice_status_due"),
        IndexModel([("billing_period_start", ASCENDING)], name="invoice_period"),
    ])
