import pytest


@pytest.mark.asyncio
async def test_get_profile(client, registered_user, auth_headers):
    res = await client.get("/profile", headers=auth_headers)

    assert res.status_code == 200
    body = res.json()
    assert body["username"] == registered_user["username"]
    assert body["email"] == registered_user["email"]
    assert body["name"] == registered_user["name"]
    assert "password" not in body
    assert "access_token" not in body


@pytest.mark.asyncio
async def test_get_profile_without_token(client):
    res = await client.get("/profile")
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_get_profile_invalid_token(client):
    res = await client.get(
        "/profile",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_update_profile(client, registered_user, auth_headers):
    new_data = {
        "email": "updated@example.com",
        "name": "Updated User",
    }
    res = await client.put("/profile", headers=auth_headers, json=new_data)
    assert res.status_code == 200

    body = res.json()
    assert body["username"] == registered_user["username"]
    assert body["email"] == new_data["email"]
    assert body["name"] == new_data["name"]

    get_res = await client.get("/profile", headers=auth_headers)
    assert get_res.status_code == 200
    assert get_res.json()["email"] == new_data["email"]


@pytest.mark.asyncio
@pytest.mark.parametrize("field, value, expected", [
    ("email", "not-an-email", (400, 422)),
    ("email", "", (400, 422)),
    ("name", "", (200, 400, 422)),
    ("name", "x" * 1000, (200, 400, 422)),
])
async def test_update_profile_invalid_data(client, auth_headers, field, value, expected):
    res = await client.put("/profile", headers=auth_headers, json={field: value})
    assert res.status_code in expected


@pytest.mark.asyncio
async def test_update_profile_without_token(client):
    res = await client.put("/profile", json={"name": "Hacker"})
    assert res.status_code == 401