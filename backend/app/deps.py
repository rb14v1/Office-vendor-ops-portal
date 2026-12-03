from typing import Any, Callable, Coroutine

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db import get_db, serialize, to_oid
from app.models.constants import Role
from app.security import decode_token

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict[str, Any]:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    doc = await db.users.find_one({"_id": to_oid(payload["sub"])})
    if doc is None:
        raise HTTPException(status_code=401, detail="User no longer exists")
    doc.pop("password_hash", None)
    return serialize(doc)


def require_roles(*roles: Role) -> Callable[..., Coroutine[Any, Any, dict[str, Any]]]:
    allowed = {role.value for role in roles}

    async def checker(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user["role"] not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return checker
