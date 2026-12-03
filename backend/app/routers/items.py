from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.db import ensure_vendor, find_or_404, get_db, paginate, serialize, to_oid, utcnow
from app.deps import get_current_user, require_roles
from app.models.constants import ADMIN_ROLES, REQUEST_ROLES, WRITE_ROLES, ItemCategory
from app.schemas.item import ItemIn, ItemUpdate, RestockRequestIn
from app.services.inventory import decorate_items, suggested_restock_quantity

router = APIRouter(prefix="/items", tags=["supplies"])
restock_router = APIRouter(prefix="/restock-orders", tags=["supplies"])


@router.get("")
async def list_items(
    category: ItemCategory | None = None,
    low_stock: bool = False,
    vendor_id: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    query: dict[str, Any] = {}
    if category:
        query["category"] = category.value
    if low_stock:
        query["$expr"] = {"$lte": ["$current_stock", "$min_threshold"]}
    if vendor_id:
        query["vendor_id"] = to_oid(vendor_id)
    return await paginate(
        db.supply_items,
        query,
        page,
        page_size,
        [("name", 1), ("_id", 1)],
        decorate=lambda docs: decorate_items(db, docs),
    )


@router.post("", status_code=201)
async def create_item(
    body: ItemIn,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    vendor_oid = await ensure_vendor(db, body.vendor_id)
    now = utcnow()
    doc = body.model_dump(mode="json", exclude={"vendor_id"}) | {
        "vendor_id": vendor_oid,
        "on_order": 0,
        "created_at": now,
        "updated_at": now,
    }
    result = await db.supply_items.insert_one(doc)
    doc["_id"] = result.inserted_id
    return (await decorate_items(db, [doc]))[0]


@router.get("/{item_id}")
async def get_item(
    item_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    item = await find_or_404(db.supply_items, item_id, "Item")
    return (await decorate_items(db, [item]))[0]


@router.patch("/{item_id}")
async def update_item(
    item_id: str,
    body: ItemUpdate,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    item = await find_or_404(db.supply_items, item_id, "Item")
    changes = {k: v for k, v in body.model_dump(mode="json", exclude_unset=True).items() if v is not None}
    if "vendor_id" in changes:
        changes["vendor_id"] = await ensure_vendor(db, changes["vendor_id"])
    if changes:
        changes["updated_at"] = utcnow()
        await db.supply_items.update_one({"_id": item["_id"]}, {"$set": changes})
    updated = await find_or_404(db.supply_items, item_id, "Item")
    return (await decorate_items(db, [updated]))[0]


@router.delete("/{item_id}", status_code=204)
async def delete_item(
    item_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*ADMIN_ROLES)),
):
    item = await find_or_404(db.supply_items, item_id, "Item")
    if await db.restock_orders.count_documents({"item_id": item["_id"]}):
        raise HTTPException(status_code=409, detail="Item has restock history and cannot be deleted")
    await db.supply_items.delete_one({"_id": item["_id"]})
    return Response(status_code=204)


@router.post("/{item_id}/restock-requests", status_code=201)
async def raise_restock_request(
    item_id: str,
    body: RestockRequestIn | None = None,
    db: AsyncIOMotorDatabase = Depends(get_db),
    user: dict[str, Any] = Depends(require_roles(*REQUEST_ROLES)),
):
    item = await find_or_404(db.supply_items, item_id, "Item")
    quantity = body.quantity if body else suggested_restock_quantity(item)
    order = {
        "item_id": item["_id"],
        "vendor_id": item["vendor_id"],
        "quantity": quantity,
        "unit_cost_inr": item["unit_cost_inr"],
        "total_inr": round(quantity * item["unit_cost_inr"], 2),
        "status": "requested",
        "requested_by": to_oid(user["id"]),
        "requested_at": utcnow(),
        "received_at": None,
    }
    try:
        result = await db.restock_orders.insert_one(order)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="An open restock request already exists for this item")
    await db.supply_items.update_one({"_id": item["_id"]}, {"$inc": {"on_order": quantity}})
    order["_id"] = result.inserted_id
    return serialize(order)


@restock_router.get("")
async def list_restock_orders(
    status: str | None = Query(None, pattern="^(requested|received)$"),
    item_id: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    query: dict[str, Any] = {}
    if status:
        query["status"] = status
    if item_id:
        query["item_id"] = to_oid(item_id)
    return await paginate(db.restock_orders, query, page, page_size, [("requested_at", -1), ("_id", -1)])


@restock_router.post("/{order_id}/receive")
async def receive_restock_order(
    order_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    order = await find_or_404(db.restock_orders, order_id, "Restock order")
    result = await db.restock_orders.update_one(
        {"_id": order["_id"], "status": "requested"},
        {"$set": {"status": "received", "received_at": utcnow()}},
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=409, detail="Restock order has already been received")
    await db.supply_items.update_one(
        {"_id": order["item_id"]},
        {"$inc": {"current_stock": order["quantity"], "on_order": -order["quantity"]}},
    )
    return serialize(await db.restock_orders.find_one({"_id": order["_id"]}))
