import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize("payload, expected", [
    ({}, (400, 422)),
    ({"username": "u"}, (400, 422)),
    ({"username": "u", "password": "p"}, (400, 422)),
    ({"username": "u", "password": "p", "email": "bad", "name": "n"}, (400, 422)),
    ({"username": "u" * 500, "password": "p", "email": "a@b.c", "name": "n"}, (201, 400, 422)),
])
async def test_register_invalid_payload(client, payload, expected):
    res = await client.post("/register", json=payload)
    assert res.status_code in expected


@pytest.mark.asyncio
async def test_register_sql_injection_username(client, user_payload):
    payload = {**user_payload, "username": "admin' OR '1'='1"}
    res = await client.post("/register", json=payload)
    assert res.status_code in (201, 400, 422)


@pytest.mark.asyncio
async def test_profile_method_not_allowed(client, auth_headers):
    res = await client.patch("/profile", headers=auth_headers, json={})
    assert res.status_code in (404, 405)