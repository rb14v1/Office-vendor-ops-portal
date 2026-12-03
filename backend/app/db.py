from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection, AsyncIOMotorDatabase


def create_client(url: str) -> AsyncIOMotorClient:
    return AsyncIOMotorClient(url, serverSelectionTimeoutMS=3000)


def get_db(request: Request) -> AsyncIOMotorDatabase:
    return request.app.state.db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def today_iso() -> str:
    return utcnow().date().isoformat()


def to_oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=404, detail="Resource not found")


def serialize(doc: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in doc.items():
        if key == "_id":
            out["id"] = str(value)
        elif isinstance(value, ObjectId):
            out[key] = str(value)
        else:
            out[key] = value
    return out


async def find_or_404(collection: AsyncIOMotorCollection, doc_id: str, label: str) -> dict[str, Any]:
    doc = await collection.find_one({"_id": to_oid(doc_id)})
    if doc is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return doc


async def ensure_vendor(db: AsyncIOMotorDatabase, vendor_id: str, category: str | None = None) -> ObjectId:
    oid = to_oid(vendor_id)
    vendor = await db.vendors.find_one({"_id": oid}, {"category": 1})
    if vendor is None:
        raise HTTPException(status_code=404, detail="Vendor not found")
    if category and vendor["category"] != category:
        raise HTTPException(status_code=422, detail=f"Vendor must be a {category.replace('_', ' ')} vendor")
    return oid


async def vendor_name_map(db: AsyncIOMotorDatabase, vendor_ids: list[ObjectId | None]) -> dict[ObjectId, str]:
    ids = list({vid for vid in vendor_ids if vid is not None})
    return {doc["_id"]: doc["name"] async for doc in db.vendors.find({"_id": {"$in": ids}}, {"name": 1})}


async def paginate(
    collection: AsyncIOMotorCollection,
    query: dict[str, Any],
    page: int,
    page_size: int,
    sort: list[tuple[str, int]],
    decorate: Callable[[list[dict[str, Any]]], Awaitable[list[dict[str, Any]]]] | None = None,
) -> dict[str, Any]:
    total = await collection.count_documents(query)
    docs = await collection.find(query).sort(sort).skip((page - 1) * page_size).limit(page_size).to_list(None)
    items = await decorate(docs) if decorate else [serialize(doc) for doc in docs]
    return {"items": items, "total": total, "page": page, "page_size": page_size}
