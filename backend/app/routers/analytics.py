from typing import Any

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db import get_db, today_iso, utcnow
from app.deps import get_current_user
from app.services import analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
async def get_summary(db: AsyncIOMotorDatabase = Depends(get_db), _: dict[str, Any] = Depends(get_current_user)):
    return await analytics.summary(db, today_iso())


@router.get("/spend-by-category")
async def spend_by_category(db: AsyncIOMotorDatabase = Depends(get_db), _: dict[str, Any] = Depends(get_current_user)):
    return await analytics.spend_by_category(db)


@router.get("/monthly-trend")
async def monthly_trend(
    months: int = Query(12, ge=1, le=36),
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    return await analytics.monthly_trend(db, utcnow().date(), months)


@router.get("/top-vendors")
async def top_vendors(
    limit: int = Query(5, ge=1, le=50),
    db: AsyncIOMotorDatabase = Depends(get_db),
    _: dict[str, Any] = Depends(get_current_user),
):
    return await analytics.spend_by_vendor(db, limit)


@router.get("/payment-status")
async def payment_status(db: AsyncIOMotorDatabase = Depends(get_db), _: dict[str, Any] = Depends(get_current_user)):
    return await analytics.payment_breakdown(db)
