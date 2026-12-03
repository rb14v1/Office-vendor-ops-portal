from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db import serialize, vendor_name_map
from app.models.constants import PaymentStatus as P
from app.services.errors import InvalidTransition

ALLOWED_TRANSITIONS = {
    P.pending: {P.approved},
    P.approved: {P.paid},
    P.paid: set(),
}


def ensure_payment_transition(current: str, target: str) -> None:
    if P(target) not in ALLOWED_TRANSITIONS[P(current)]:
        raise InvalidTransition(f"Cannot move invoice from {current} to {target}")


def is_overdue(invoice: dict[str, Any], today: str) -> bool:
    return invoice["payment_status"] != P.paid and invoice["due_date"] < today


async def decorate_invoices(
    db: AsyncIOMotorDatabase, docs: list[dict[str, Any]], today: str
) -> list[dict[str, Any]]:
    names = await vendor_name_map(db, [doc.get("vendor_id") for doc in docs])
    return [
        {
            **serialize(doc),
            "vendor_name": names.get(doc.get("vendor_id")),
            "is_overdue": is_overdue(doc, today),
        }
        for doc in docs
    ]
