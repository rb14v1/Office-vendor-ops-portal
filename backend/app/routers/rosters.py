from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db import ensure_vendor, find_or_404, get_db, paginate, serialize, to_oid, utcnow
from app.deps import get_current_user, require_roles
from app.models.constants import REQUEST_ROLES, WRITE_ROLES, RosterStatus, Shift, VendorCategory
from app.schemas.roster import RosterIn, RosterStatusIn
from app.services.roster import ensure_roster_transition

router = APIRouter(prefix="/rosters", tags=["rosters"])


@router.get("")
async def list_rosters(
    date_from: date | None = None,
    date_to: date | None = None,
    shift: Shift | None = None,
    status: RosterStatus | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from must be on or before date_to")
    conditions: list[dict[str, Any]] = []
    if date_from:
        conditions.append({"travel_date": {"$gte": date_from.isoformat()}})
    if date_to:
        conditions.append({"travel_date": {"$lte": date_to.isoformat()}})
    if shift:
        conditions.append({"shift": shift.value})
    if status:
        conditions.append({"status": status.value})
    query = {"$and": conditions} if conditions else {}
    return await paginate(
        db.rosters, query, page, page_size, [("travel_date", 1), ("shift_start", 1), ("_id", 1)]
    )


@router.post("", status_code=201)
async def create_roster(
    body: RosterIn,
    db: AsyncIOMotorDatabase = Depends(get_db),
    user: dict[str, Any] = Depends(require_roles(*REQUEST_ROLES)),
):
    vendor_oid = None
    if body.vendor_id:
        vendor_oid = await ensure_vendor(db, body.vendor_id, VendorCategory.cab_transport)
    now = utcnow()
    doc = body.model_dump(mode="json", exclude={"vendor_id"}) | {
        "vendor_id": vendor_oid,
        "status": RosterStatus.requested.value,
        "created_by": to_oid(user["id"]),
        "created_at": now,
        "updated_at": now,
    }
    result = await db.rosters.insert_one(doc)
    doc["_id"] = result.inserted_id
    return serialize(doc)


@router.get("/{roster_id}")
async def get_roster(
    roster_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    return serialize(await find_or_404(db.rosters, roster_id, "Roster"))


@router.patch("/{roster_id}/status")
async def update_roster_status(
    roster_id: str,
    body: RosterStatusIn,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    roster = await find_or_404(db.rosters, roster_id, "Roster")
    current = roster["status"]
    ensure_roster_transition(current, body.status.value)

    vendor_oid = roster.get("vendor_id")
    if body.vendor_id:
        vendor_oid = await ensure_vendor(db, body.vendor_id, VendorCategory.cab_transport)
    if body.status == RosterStatus.assigned and vendor_oid is None:
        raise HTTPException(status_code=422, detail="A cab/transport vendor is required to assign a roster")

    changes: dict[str, Any] = {"status": body.status.value, "vendor_id": vendor_oid, "updated_at": utcnow()}
    if body.vehicle_no is not None:
        changes["vehicle_no"] = body.vehicle_no
    result = await db.rosters.update_one({"_id": roster["_id"], "status": current}, {"$set": changes})
    if result.matched_count == 0:
        raise HTTPException(status_code=409, detail="Roster was modified concurrently, please retry")
    return serialize(await db.rosters.find_one({"_id": roster["_id"]}))
