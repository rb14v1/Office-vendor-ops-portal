from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.db import create_client, get_db
from app.models.indexes import ensure_indexes
from app.routers import analytics, auth, invoices, items, rosters, users, vendors
from app.services.errors import InvalidTransition


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    client = create_client(settings.mongo_url)
    app.state.mongo_client = client
    app.state.db = client[settings.mongo_db]
    await ensure_indexes(app.state.db)
    yield
    client.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(InvalidTransition)
    async def handle_invalid_transition(_, exc: InvalidTransition):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    for router in (
        auth.router,
        users.router,
        vendors.router,
        items.router,
        items.restock_router,
        rosters.router,
        invoices.router,
        analytics.router,
    ):
        app.include_router(router, prefix="/api")

    @app.get("/api/health", tags=["system"])
    async def health(db: AsyncIOMotorDatabase = Depends(get_db)):
        try:
            await db.command("ping")
        except PyMongoError:
            raise HTTPException(status_code=503, detail="Database unavailable")
        return {"status": "ok", "database": "up"}

    return app


app = create_app()
