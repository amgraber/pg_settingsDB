from contextlib import asynccontextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings

pool: AsyncConnectionPool | None = None


async def init_pool():
    global pool
    pool = AsyncConnectionPool(
        conninfo=settings.database_url,
        min_size=2,
        max_size=10,
        kwargs={"row_factory": dict_row},
    )
    await pool.open()


async def close_pool():
    global pool
    if pool:
        await pool.close()
        pool = None


@asynccontextmanager
async def get_connection():
    if pool is None:
        raise RuntimeError("Database pool not initialized")
    async with pool.connection() as conn:
        yield conn


async def get_db():
    """FastAPI dependency that yields a database connection."""
    async with get_connection() as conn:
        yield conn
