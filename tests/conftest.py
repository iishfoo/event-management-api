"""Shared pytest fixtures: isolated test database, HTTP client and auth helpers."""

import os

import pytest
import pytest_asyncio
from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

load_dotenv()

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not set. Add it to your .env file.")

# The tests drop and recreate every table, so refuse to touch a non-test database
if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to a database whose name ends with '_test'.")

import models  # noqa: E402,F401  (registers all tables on Base.metadata)
from db import Base, get_db  # noqa: E402
from main import app  # noqa: E402


@pytest_asyncio.fixture
async def client():
    """Provide an HTTP client wired to a fresh, empty test database."""
    # NullPool: every session opens its own connection, which avoids sharing
    # asyncpg connections between the separate event loops pytest creates.
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    async def override_get_db():
        """Replace the real database dependency with one that uses the test database."""
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http_client:
        yield http_client

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def auth_headers(client):
    """Register a user, log in and return the Authorization header."""
    credentials = {"username": "tester", "password": "password123"}
    await client.post("/auth/register", json=credentials)
    response = await client.post("/auth/login", data=credentials)
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def event_payload():
    """A valid request body for creating an event (capacity of 2)."""
    return {
        "title": "Python Workshop",
        "description": "Intro to FastAPI",
        "event_date": "2026-12-20T10:00:00",
        "location": "Conference Room A",
        "max_capacity": 2,
    }


@pytest_asyncio.fixture
async def event(client, auth_headers, event_payload):
    """Create one event through the API and return its JSON."""
    response = await client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def person():
    """Factory that builds a unique registration body for employee number n."""

    def _make(n: int) -> dict:
        return {"employee_name": f"Employee {n}", "employee_email": f"emp{n}@acme.com"}

    return _make
