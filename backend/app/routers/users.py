from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db import get_db, serialize, to_oid
from app.deps import require_roles
from app.models.constants import ADMIN_ROLES
from app.schemas.auth import RoleUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
async def list_users(db: AsyncIOMotorDatabase = Depends(get_db), _: dict[str, Any] = Depends(require_roles(*ADMIN_ROLES))):
    docs = await db.users.find({}, {"password_hash": 0}).sort("created_at", 1).to_list(None)
    return [serialize(doc) for doc in docs]


@router.patch("/{user_id}/role")
async def update_role(
    user_id: str,
    body: RoleUpdate,
    db: AsyncIOMotorDatabase = Depends(get_db),
    admin: dict[str, Any] = Depends(require_roles(*ADMIN_ROLES)),
):
    if user_id == admin["id"]:
        raise HTTPException(status_code=400, detail="You cannot change your own role")
    oid = to_oid(user_id)
    result = await db.users.update_one({"_id": oid}, {"$set": {"role": body.role.value}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return serialize(await db.users.find_one({"_id": oid}, {"password_hash": 0}))
