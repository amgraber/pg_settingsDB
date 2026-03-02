import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.settings import router as settings_router
from app.core.config import settings
from app.core.database import close_pool, get_connection, init_pool
from app.services.settings_service import ensure_audit_schema

logging.basicConfig(level=settings.log_level.upper())
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — initializing database pool")
    await init_pool()
    async with get_connection() as conn:
        await ensure_audit_schema(conn)
    logger.info("Audit schema ready")
    yield
    logger.info("Shutting down — closing database pool")
    await close_pool()


app = FastAPI(
    title="PostgreSQL Settings Manager",
    description="API for viewing and managing PostgreSQL configuration settings",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(settings_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
