from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.db import get_db, serialize, utcnow
from app.deps import get_current_user
from app.models.constants import Role
from app.schemas.auth import LoginIn, RegisterIn
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def public_user(doc: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in serialize(doc).items() if key != "password_hash"}


def token_response(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "access_token": create_access_token(user["id"], user["role"]),
        "token_type": "bearer",
        "user": user,
    }


@router.post("/register", status_code=201)
async def register(body: RegisterIn, db: AsyncIOMotorDatabase = Depends(get_db)):
    doc = {
        "name": body.name.strip(),
        "email": body.email.lower(),
        "password_hash": hash_password(body.password),
        "role": Role.viewer.value,
        "created_at": utcnow(),
    }
    try:
        result = await db.users.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Email already registered")
    doc["_id"] = result.inserted_id
    return token_response(public_user(doc))


@router.post("/login")
async def login(body: LoginIn, db: AsyncIOMotorDatabase = Depends(get_db)):
    doc = await db.users.find_one({"email": body.email.lower()})
    if doc is None or not verify_password(body.password, doc["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return token_response(public_user(doc))


@router.get("/me")
async def me(user: dict[str, Any] = Depends(get_current_user)):
    return user
