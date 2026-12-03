import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db import find_or_404, get_db, paginate, serialize, today_iso, utcnow
from app.deps import get_current_user, require_roles
from app.models.constants import ADMIN_ROLES, WRITE_ROLES, SlaStatus, VendorCategory
from app.schemas.vendor import VendorIn, VendorUpdate

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("")
async def list_vendors(
    q: str | None = None,
    category: VendorCategory | None = None,
    sla_status: SlaStatus | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    query: dict[str, Any] = {}
    if q and q.strip():
        pattern = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"name": pattern}, {"contact_name": pattern}]
    if category:
        query["category"] = category.value
    if sla_status:
        query["sla_status"] = sla_status.value
    return await paginate(db.vendors, query, page, page_size, [("name", 1), ("_id", 1)])


@router.post("", status_code=201)
async def create_vendor(
    body: VendorIn,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    now = utcnow()
    doc = body.model_dump(mode="json") | {"created_at": now, "updated_at": now}
    result = await db.vendors.insert_one(doc)
    doc["_id"] = result.inserted_id
    return serialize(doc)


@router.get("/{vendor_id}")
async def get_vendor(
    vendor_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    vendor = await find_or_404(db.vendors, vendor_id, "Vendor")
    oid = vendor["_id"]
    invoices = await db.invoices.find({"vendor_id": oid}).sort("billing_period_start", -1).to_list(None)
    rosters = await db.rosters.find({"vendor_id": oid}).sort("travel_date", -1).limit(20).to_list(None)
    restock_orders = await db.restock_orders.find({"vendor_id": oid}).sort("requested_at", -1).limit(20).to_list(None)
    items = await db.supply_items.find({"vendor_id": oid}).sort("name", 1).to_list(None)
    return {
        "vendor": serialize(vendor),
        "invoices": [serialize(doc) for doc in invoices],
        "rosters": [serialize(doc) for doc in rosters],
        "restock_orders": [serialize(doc) for doc in restock_orders],
        "items": [serialize(doc) for doc in items],
        "total_billed_inr": round(sum(doc["amount_inr"] for doc in invoices), 2),
    }


@router.patch("/{vendor_id}")
async def update_vendor(
    vendor_id: str,
    body: VendorUpdate,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    vendor = await find_or_404(db.vendors, vendor_id, "Vendor")
    changes = {k: v for k, v in body.model_dump(mode="json", exclude_unset=True).items() if v is not None}
    new_renewal = changes.get("renewal_date")
    if new_renewal and new_renewal != vendor.get("renewal_date") and new_renewal < today_iso():
        raise HTTPException(status_code=422, detail="Renewal date cannot be in the past")
    if changes:
        changes["updated_at"] = utcnow()
        await db.vendors.update_one({"_id": vendor["_id"]}, {"$set": changes})
    return serialize(await db.vendors.find_one({"_id": vendor["_id"]}))


@router.delete("/{vendor_id}", status_code=204)
async def delete_vendor(
    vendor_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*ADMIN_ROLES)),
):
    vendor = await find_or_404(db.vendors, vendor_id, "Vendor")
    oid = vendor["_id"]
    linked = (
        await db.invoices.count_documents({"vendor_id": oid})
        + await db.supply_items.count_documents({"vendor_id": oid})
        + await db.rosters.count_documents({"vendor_id": oid})
    )
    if linked:
        raise HTTPException(
            status_code=409,
            detail="Vendor has linked invoices, supplies or rosters and cannot be deleted",
        )
    await db.vendors.delete_one({"_id": oid})
    return Response(status_code=204)
