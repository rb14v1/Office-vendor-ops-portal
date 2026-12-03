from datetime import date
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase


def _month_key(today: date, months_back: int) -> str:
    total = today.year * 12 + today.month - 1 - months_back
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


async def summary(db: AsyncIOMotorDatabase, today: str) -> dict[str, Any]:
    totals = await db.invoices.aggregate([
        {
            "$group": {
                "_id": None,
                "billed": {"$sum": "$amount_inr"},
                "paid": {"$sum": {"$cond": [{"$eq": ["$payment_status", "paid"]}, "$amount_inr", 0]}},
                "outstanding": {"$sum": {"$cond": [{"$ne": ["$payment_status", "paid"]}, "$amount_inr", 0]}},
                "count": {"$sum": 1},
            }
        }
    ]).to_list(1)
    t = totals[0] if totals else {}
    return {
        "total_billed_inr": round(t.get("billed", 0.0), 2),
        "paid_inr": round(t.get("paid", 0.0), 2),
        "outstanding_inr": round(t.get("outstanding", 0.0), 2),
        "invoice_count": t.get("count", 0),
        "overdue_invoices": await db.invoices.count_documents(
            {"payment_status": {"$ne": "paid"}, "due_date": {"$lt": today}}
        ),
        "active_vendors": await db.vendors.count_documents({"sla_status": "active"}),
        "expiring_vendors": await db.vendors.count_documents({"sla_status": "expiring_soon"}),
        "low_stock_items": await db.supply_items.count_documents(
            {"$expr": {"$lte": ["$current_stock", "$min_threshold"]}}
        ),
        "open_restock_requests": await db.restock_orders.count_documents({"status": "requested"}),
        "open_rosters": await db.rosters.count_documents({"status": {"$in": ["requested", "assigned"]}}),
    }


async def spend_by_category(db: AsyncIOMotorDatabase) -> list[dict[str, Any]]:
    return await db.invoices.aggregate([
        {"$lookup": {"from": "vendors", "localField": "vendor_id", "foreignField": "_id", "as": "vendor"}},
        {"$unwind": "$vendor"},
        {
            "$group": {
                "_id": "$vendor.category",
                "total_inr": {"$sum": "$amount_inr"},
                "invoice_count": {"$sum": 1},
            }
        },
        {"$sort": {"total_inr": -1}},
        {
            "$project": {
                "_id": 0,
                "category": "$_id",
                "total_inr": {"$round": ["$total_inr", 2]},
                "invoice_count": 1,
            }
        },
    ]).to_list(None)


async def monthly_trend(db: AsyncIOMotorDatabase, today: date, months: int) -> list[dict[str, Any]]:
    start = f"{_month_key(today, months - 1)}-01"
    return await db.invoices.aggregate([
        {"$match": {"billing_period_start": {"$gte": start}}},
        {
            "$group": {
                "_id": {"$substr": ["$billing_period_start", 0, 7]},
                "total_inr": {"$sum": "$amount_inr"},
                "invoice_count": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
        {
            "$project": {
                "_id": 0,
                "month": "$_id",
                "total_inr": {"$round": ["$total_inr", 2]},
                "invoice_count": 1,
            }
        },
    ]).to_list(None)


async def spend_by_vendor(db: AsyncIOMotorDatabase, limit: int) -> list[dict[str, Any]]:
    return await db.invoices.aggregate([
        {"$group": {"_id": "$vendor_id", "total_inr": {"$sum": "$amount_inr"}, "invoice_count": {"$sum": 1}}},
        {"$sort": {"total_inr": -1}},
        {"$limit": limit},
        {"$lookup": {"from": "vendors", "localField": "_id", "foreignField": "_id", "as": "vendor"}},
        {"$unwind": "$vendor"},
        {
            "$project": {
                "_id": 0,
                "vendor_id": {"$toString": "$_id"},
                "vendor_name": "$vendor.name",
                "total_inr": {"$round": ["$total_inr", 2]},
                "invoice_count": 1,
            }
        },
    ]).to_list(None)


async def payment_breakdown(db: AsyncIOMotorDatabase) -> list[dict[str, Any]]:
    return await db.invoices.aggregate([
        {"$group": {"_id": "$payment_status", "total_inr": {"$sum": "$amount_inr"}, "invoice_count": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
        {
            "$project": {
                "_id": 0,
                "payment_status": "$_id",
                "total_inr": {"$round": ["$total_inr", 2]},
                "invoice_count": 1,
            }
        },
    ]).to_list(None)
