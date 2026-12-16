"""Tests for event CRUD, validation, authentication rules, pagination and filters."""


# ------------------------------------------------------------------ Create

async def test_create_event_success(client, auth_headers, event_payload):
    response = await client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] >= 1
    assert body["title"] == "Python Workshop"
    assert body["max_capacity"] == 2


async def test_create_event_without_token_returns_401(client, event_payload):
    response = await client.post("/events", json=event_payload)
    assert response.status_code == 401


async def test_create_event_empty_title_returns_422(client, auth_headers, event_payload):
    event_payload["title"] = "   "  # only spaces: stripped to empty
    response = await client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 422


async def test_create_event_zero_capacity_returns_422(client, auth_headers, event_payload):
    event_payload["max_capacity"] = 0
    response = await client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 422


async def test_create_event_negative_capacity_returns_422(client, auth_headers, event_payload):
    event_payload["max_capacity"] = -5
    response = await client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 422


async def test_create_event_invalid_date_returns_422(client, auth_headers, event_payload):
    event_payload["event_date"] = "not-a-date"
    response = await client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 422


async def test_create_event_missing_required_field_returns_422(client, auth_headers, event_payload):
    del event_payload["location"]
    response = await client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 422


# -------------------------------------------------------------------- Read

async def test_list_events_is_public(client, event):
    response = await client.get("/events")  # no token
    assert response.status_code == 200
    assert [e["id"] for e in response.json()] == [event["id"]]


async def test_get_event_success(client, event):
    response = await client.get(f"/events/{event['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "Python Workshop"


async def test_get_event_not_found_returns_404(client):
    response = await client.get("/events/999")
    assert response.status_code == 404


# ------------------------------------------------------------------ Update

async def test_update_event_success(client, auth_headers, event, event_payload):
    event_payload["title"] = "Advanced Python"
    response = await client.put(f"/events/{event['id']}", json=event_payload, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Advanced Python"


async def test_update_event_not_found_returns_404(client, auth_headers, event_payload):
    response = await client.put("/events/999", json=event_payload, headers=auth_headers)
    assert response.status_code == 404


async def test_update_event_without_token_returns_401(client, event, event_payload):
    response = await client.put(f"/events/{event['id']}", json=event_payload)
    assert response.status_code == 401


async def test_update_event_invalid_data_returns_422(client, auth_headers, event, event_payload):
    event_payload["max_capacity"] = 0
    response = await client.put(f"/events/{event['id']}", json=event_payload, headers=auth_headers)
    assert response.status_code == 422


async def test_update_capacity_below_registrations_returns_409(
    client, auth_headers, event, event_payload, person
):
    for n in (1, 2):
        await client.post(f"/events/{event['id']}/registrations", json=person(n))
    event_payload["max_capacity"] = 1  # two people are already registered
    response = await client.put(f"/events/{event['id']}", json=event_payload, headers=auth_headers)
    assert response.status_code == 409


# ------------------------------------------------------------------ Delete

async def test_delete_event_success(client, auth_headers, event):
    response = await client.delete(f"/events/{event['id']}", headers=auth_headers)
    assert response.status_code == 204
    assert response.content == b""
    assert (await client.get(f"/events/{event['id']}")).status_code == 404


async def test_delete_event_not_found_returns_404(client, auth_headers):
    response = await client.delete("/events/999", headers=auth_headers)
    assert response.status_code == 404


async def test_delete_event_without_token_returns_401(client, event):
    response = await client.delete(f"/events/{event['id']}")
    assert response.status_code == 401


# -------------------------------------------------------------- Pagination

async def _create_events(client, headers, payload):
    """Create three events on consecutive days and return their titles in date order."""
    titles = []
    for day, title in ((20, "Python Workshop"), (21, "Team Building"), (22, "Product Launch")):
        body = {**payload, "title": title, "event_date": f"2026-12-{day}T10:00:00"}
        assert (await client.post("/events", json=body, headers=headers)).status_code == 201
        titles.append(title)
    return titles


async def test_pagination_limit_and_skip(client, auth_headers, event_payload):
    titles = await _create_events(client, auth_headers, event_payload)

    first_page = await client.get("/events", params={"skip": 0, "limit": 2})
    assert [e["title"] for e in first_page.json()] == titles[:2]

    second_page = await client.get("/events", params={"skip": 2, "limit": 2})
    assert [e["title"] for e in second_page.json()] == titles[2:]


async def test_pagination_invalid_limit_returns_422(client):
    assert (await client.get("/events", params={"limit": 0})).status_code == 422
    assert (await client.get("/events", params={"skip": -1})).status_code == 422


# --------------------------------------------------------------- Filtering

async def test_filter_by_title_is_case_insensitive(client, auth_headers, event_payload):
    await _create_events(client, auth_headers, event_payload)
    for term in ("python", "PYTHON", "work"):
        response = await client.get("/events", params={"title": term})
        assert [e["title"] for e in response.json()] == ["Python Workshop"]


async def test_filter_by_date(client, auth_headers, event_payload):
    await _create_events(client, auth_headers, event_payload)
    response = await client.get("/events", params={"date": "2026-12-21"})
    assert [e["title"] for e in response.json()] == ["Team Building"]
    assert (await client.get("/events", params={"date": "2030-01-01"})).json() == []


async def test_filter_by_title_and_date_together(client, auth_headers, event_payload):
    await _create_events(client, auth_headers, event_payload)
    match = await client.get("/events", params={"title": "python", "date": "2026-12-20"})
    assert len(match.json()) == 1
    no_match = await client.get("/events", params={"title": "python", "date": "2026-12-21"})
    assert no_match.json() == []


async def test_filter_with_invalid_date_returns_422(client):
    response = await client.get("/events", params={"date": "20-11-2026"})
    assert response.status_code == 422
