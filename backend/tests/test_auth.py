import uuid


def test_register_and_login(client):
    email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    res = client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": email, "password": "password123"},
    )
    assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["user"]["email"] == email

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Alice 2", "email": email, "password": "password123"},
    )
    assert dup.status_code == 409

    # Login succeeds
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "password123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # /me succeeds with token
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_login_invalid_credentials_and_protected_route(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "wrong"},
    )
    assert res.status_code == 401

    me = client.get("/api/auth/me")
    assert me.status_code == 403
