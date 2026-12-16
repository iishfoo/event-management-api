"""Tests for event registrations and their business rules."""


async def test_register_success(client, event, person):
    response = await client.post(f"/events/{event['id']}/registrations", json=person(1))
    assert response.status_code == 201
    body = response.json()
    assert body["event_id"] == event["id"]
    assert body["employee_email"] == "emp1@acme.com"


async def test_register_duplicate_returns_409(client, event, person):
    url = f"/events/{event['id']}/registrations"
    assert (await client.post(url, json=person(1))).status_code == 201
    assert (await client.post(url, json=person(1))).status_code == 409


async def test_register_duplicate_email_is_case_insensitive(client, event):
    url = f"/events/{event['id']}/registrations"
    await client.post(url, json={"employee_name": "Ali", "employee_email": "ali@acme.com"})
    response = await client.post(
        url, json={"employee_name": "Ali Again", "employee_email": "ALI@Acme.com"}
    )
    assert response.status_code == 409


async def test_register_same_employee_in_different_events_is_allowed(
    client, auth_headers, event, event_payload, person
):
    second = await client.post("/events", json=event_payload, headers=auth_headers)
    second_id = second.json()["id"]
    assert (await client.post(f"/events/{event['id']}/registrations", json=person(1))).status_code == 201
    assert (await client.post(f"/events/{second_id}/registrations", json=person(1))).status_code == 201


async def test_register_over_capacity_returns_409(client, event, person):
    url = f"/events/{event['id']}/registrations"  # capacity is 2
    assert (await client.post(url, json=person(1))).status_code == 201
    assert (await client.post(url, json=person(2))).status_code == 201
    full = await client.post(url, json=person(3))
    assert full.status_code == 409
    assert "capacity" in full.json()["detail"].lower()


async def test_cancel_frees_a_seat(client, event, person):
    url = f"/events/{event['id']}/registrations"
    first = (await client.post(url, json=person(1))).json()
    await client.post(url, json=person(2))
    assert (await client.post(url, json=person(3))).status_code == 409
    assert (await client.delete(f"/registrations/{first['id']}")).status_code == 204
    assert (await client.post(url, json=person(3))).status_code == 201


async def test_register_for_missing_event_returns_404(client, person):
    response = await client.post("/events/999/registrations", json=person(1))
    assert response.status_code == 404


async def test_register_invalid_email_returns_422(client, event):
    response = await client.post(
        f"/events/{event['id']}/registrations",
        json={"employee_name": "Ali", "employee_email": "not-an-email"},
    )
    assert response.status_code == 422


async def test_register_missing_name_returns_422(client, event):
    response = await client.post(
        f"/events/{event['id']}/registrations", json={"employee_email": "ali@acme.com"}
    )
    assert response.status_code == 422


async def test_register_empty_name_returns_422(client, event):
    response = await client.post(
        f"/events/{event['id']}/registrations",
        json={"employee_name": "  ", "employee_email": "ali@acme.com"},
    )
    assert response.status_code == 422


async def test_list_registrations(client, event, person):
    url = f"/events/{event['id']}/registrations"
    await client.post(url, json=person(1))
    await client.post(url, json=person(2))
    response = await client.get(url)
    assert response.status_code == 200
    assert [r["employee_email"] for r in response.json()] == ["emp1@acme.com", "emp2@acme.com"]


async def test_list_registrations_pagination(client, event, person):
    url = f"/events/{event['id']}/registrations"
    await client.post(url, json=person(1))
    await client.post(url, json=person(2))
    first = await client.get(url, params={"limit": 1})
    second = await client.get(url, params={"skip": 1, "limit": 1})
    assert [r["employee_email"] for r in first.json()] == ["emp1@acme.com"]
    assert [r["employee_email"] for r in second.json()] == ["emp2@acme.com"]


async def test_list_registrations_of_missing_event_returns_404(client):
    assert (await client.get("/events/999/registrations")).status_code == 404


async def test_cancel_registration_success(client, event, person):
    created = (await client.post(f"/events/{event['id']}/registrations", json=person(1))).json()
    response = await client.delete(f"/registrations/{created['id']}")
    assert response.status_code == 204
    assert (await client.get(f"/events/{event['id']}/registrations")).json() == []


async def test_cancel_missing_registration_returns_404(client):
    assert (await client.delete("/registrations/999")).status_code == 404


async def test_deleting_event_removes_its_registrations(client, auth_headers, event, person):
    created = (await client.post(f"/events/{event['id']}/registrations", json=person(1))).json()
    await client.delete(f"/events/{event['id']}", headers=auth_headers)
    assert (await client.get(f"/events/{event['id']}/registrations")).status_code == 404
    assert (await client.delete(f"/registrations/{created['id']}")).status_code == 404
