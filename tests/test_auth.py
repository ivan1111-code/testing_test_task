import pytest


@pytest.mark.asyncio
async def test_register_success(client, user_payload):
    res = await client.post("/register", json=user_payload)

    assert res.status_code == 201
    body = res.json()
    assert "access_token" in body
    assert isinstance(body["access_token"], str)
    assert len(body["access_token"]) > 0
    assert body.get("token_type", "").lower() in ("bearer", "")


@pytest.mark.asyncio
async def test_register_duplicate_username(client, registered_user, user_payload):
    res = await client.post("/register", json=user_payload)
    assert res.status_code in (400, 409)
    body = res.json()
    assert "detail" in body or "message" in body


@pytest.mark.asyncio
async def test_login_success(client, registered_user):
    res = await client.post(
        "/login",
        json={
            "username": registered_user["username"],
            "password": registered_user["password"],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert "access_token" in body
    assert isinstance(body["access_token"], str)


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"username": "nonexistent", "password": "wrong"},
    {"username": "", "password": ""},
    {"username": "testuser", "password": ""},
])
async def test_login_invalid_credentials(client, payload):
    res = await client.post("/login", json=payload)
    assert res.status_code in (400, 401)