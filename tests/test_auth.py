"""Tests for user registration, login and token protection."""

USER = {"username": "alice", "password": "password123"}


async def test_register_user_success(client):
    response = await client.post("/auth/register", json=USER)
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "alice"
    assert "password" not in body and "hashed_password" not in body


async def test_register_duplicate_username_returns_409(client):
    await client.post("/auth/register", json=USER)
    response = await client.post("/auth/register", json=USER)
    assert response.status_code == 409


async def test_register_username_is_case_insensitive(client):
    await client.post("/auth/register", json=USER)
    response = await client.post(
        "/auth/register", json={"username": "ALICE", "password": "password123"}
    )
    assert response.status_code == 409


async def test_register_short_password_returns_422(client):
    response = await client.post(
        "/auth/register", json={"username": "alice", "password": "short"}
    )
    assert response.status_code == 422


async def test_register_invalid_username_returns_422(client):
    response = await client.post(
        "/auth/register", json={"username": "bad name!", "password": "password123"}
    )
    assert response.status_code == 422


async def test_login_success_returns_token(client):
    await client.post("/auth/register", json=USER)
    response = await client.post("/auth/login", data=USER)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


async def test_login_wrong_password_returns_401(client):
    await client.post("/auth/register", json=USER)
    response = await client.post(
        "/auth/login", data={"username": "alice", "password": "wrong-password"}
    )
    assert response.status_code == 401


async def test_login_unknown_user_returns_401(client):
    response = await client.post(
        "/auth/login", data={"username": "ghost", "password": "password123"}
    )
    assert response.status_code == 401


async def test_protected_route_with_invalid_token_returns_401(client, event_payload):
    response = await client.post(
        "/events", json=event_payload, headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401


async def test_public_route_needs_no_token(client):
    response = await client.get("/events")
    assert response.status_code == 200
