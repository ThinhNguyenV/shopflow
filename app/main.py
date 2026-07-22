from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from redis import Redis
from sqlalchemy import text

from app.core.config import settings
from app.core.db import SessionLocal, init_db
from app.modules.auth.router import router as auth_router
from app.modules.catalog.router import router as catalog_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(auth_router)
app.include_router(catalog_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    try:
        with SessionLocal() as db:
            db.execute(text("select 1"))

        redis = Redis.from_url(settings.redis_url)
        redis.ping()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="A required service is not healthy.",
        ) from exc

    return {"status": "ok", "database": "ok", "redis": "ok"}
