"""Asynchronous database connection and session configuration."""

import os
from collections.abc import AsyncGenerator

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

# Load variables from the .env file into the environment
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Check your .env file.")
if "+asyncpg" not in DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL must use the asyncpg driver, "
        "e.g. postgresql+asyncpg://user:password@localhost:5432/dbname"
    )

# The async engine manages non-blocking connections to PostgreSQL
engine = create_async_engine(DATABASE_URL)

# expire_on_commit=False keeps object attributes readable after a commit.
# Without it, accessing them would trigger an implicit (blocking) reload,
# which is not allowed in async code.
AsyncSessionLocal = async_sessionmaker(
    bind=engine, expire_on_commit=False, autoflush=False
)


class Base(DeclarativeBase):
    """Base class that all SQLAlchemy models inherit from."""


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: yield an async session and always close it."""
    async with AsyncSessionLocal() as session:
        yield session
