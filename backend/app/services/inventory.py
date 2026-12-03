from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db import serialize, vendor_name_map


def stock_status(item: dict[str, Any]) -> str:
    if item["current_stock"] == 0:
        return "out_of_stock"
    if item["current_stock"] <= item["min_threshold"]:
        return "low_stock"
    return "in_stock"


def suggested_restock_quantity(item: dict[str, Any]) -> int:
    target = item["min_threshold"] * 2
    return max(target - item["current_stock"] - item.get("on_order", 0), 1)


async def decorate_items(db: AsyncIOMotorDatabase, docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    names = await vendor_name_map(db, [doc.get("vendor_id") for doc in docs])
    return [
        {
            **serialize(doc),
            "vendor_name": names.get(doc.get("vendor_id")),
            "stock_status": stock_status(doc),
            "suggested_restock_quantity": suggested_restock_quantity(doc),
        }
        for doc in docs
    ]
