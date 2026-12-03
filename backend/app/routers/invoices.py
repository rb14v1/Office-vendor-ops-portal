from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.db import ensure_vendor, find_or_404, get_db, paginate, to_oid, today_iso, utcnow
from app.deps import get_current_user, require_roles
from app.models.constants import WRITE_ROLES, PaymentStatus
from app.schemas.invoice import InvoiceIn, InvoiceUpdate, PaymentStatusIn
from app.services.invoice import decorate_invoices, ensure_payment_transition

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("")
async def list_invoices(
    vendor_id: str | None = None,
    payment_status: PaymentStatus | None = None,
    overdue: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    today = today_iso()
    conditions: list[dict[str, Any]] = []
    if vendor_id:
        conditions.append({"vendor_id": to_oid(vendor_id)})
    if payment_status:
        conditions.append({"payment_status": payment_status.value})
    if overdue:
        conditions.append({"payment_status": {"$ne": PaymentStatus.paid.value}})
        conditions.append({"due_date": {"$lt": today}})
    query = {"$and": conditions} if conditions else {}
    return await paginate(
        db.invoices,
        query,
        page,
        page_size,
        [("due_date", 1), ("_id", 1)],
        decorate=lambda docs: decorate_invoices(db, docs, today),
    )


@router.post("", status_code=201)
async def create_invoice(
    body: InvoiceIn,
    db: AsyncIOMotorDatabase = Depends(get_db),
    user: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    vendor_oid = await ensure_vendor(db, body.vendor_id)
    now = utcnow()
    doc = body.model_dump(mode="json", exclude={"vendor_id"}) | {
        "vendor_id": vendor_oid,
        "payment_status": PaymentStatus.pending.value,
        "paid_on": None,
        "created_by": to_oid(user["id"]),
        "created_at": now,
        "updated_at": now,
    }
    doc["amount_inr"] = round(body.amount_inr, 2)
    try:
        result = await db.invoices.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Invoice number already exists")
    doc["_id"] = result.inserted_id
    return (await decorate_invoices(db, [doc], today_iso()))[0]


@router.get("/{invoice_id}")
async def get_invoice(
    invoice_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    invoice = await find_or_404(db.invoices, invoice_id, "Invoice")
    return (await decorate_invoices(db, [invoice], today_iso()))[0]


@router.patch("/{invoice_id}")
async def update_invoice(
    invoice_id: str,
    body: InvoiceUpdate,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    invoice = await find_or_404(db.invoices, invoice_id, "Invoice")
    if invoice["payment_status"] != PaymentStatus.pending.value:
        raise HTTPException(status_code=409, detail="Only pending invoices can be edited")
    changes = {k: v for k, v in body.model_dump(mode="json", exclude_unset=True).items() if v is not None}
    if "amount_inr" in changes:
        changes["amount_inr"] = round(changes["amount_inr"], 2)
    if changes:
        changes["updated_at"] = utcnow()
        await db.invoices.update_one({"_id": invoice["_id"]}, {"$set": changes})
    updated = await find_or_404(db.invoices, invoice_id, "Invoice")
    return (await decorate_invoices(db, [updated], today_iso()))[0]


@router.patch("/{invoice_id}/status")
async def update_payment_status(
    invoice_id: str,
    body: PaymentStatusIn,
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(require_roles(*WRITE_ROLES)),
):
    invoice = await find_or_404(db.invoices, invoice_id, "Invoice")
    current = invoice["payment_status"]
    target = body.payment_status.value
    ensure_payment_transition(current, target)
    changes = {
        "payment_status": target,
        "paid_on": today_iso() if target == PaymentStatus.paid.value else None,
        "updated_at": utcnow(),
    }
    result = await db.invoices.update_one({"_id": invoice["_id"], "payment_status": current}, {"$set": changes})
    if result.matched_count == 0:
        raise HTTPException(status_code=409, detail="Invoice was modified concurrently, please retry")
    updated = await find_or_404(db.invoices, invoice_id, "Invoice")
    return (await decorate_invoices(db, [updated], today_iso()))[0]
