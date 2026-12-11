from fastapi.testclient import TestClient


def test_public_registration_always_creates_host_role(client: TestClient):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@mtrxtech.com",
            "password": "StrongPassword123!",
            "display_name": "New Host",
            "role": "super_admin",  # Attempted privilege escalation should be ignored
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["role"] == "host"
    assert data["verification_token"] is not None

    ver = client.post("/api/v1/auth/verify-email", json={"token": data["verification_token"]})
    assert ver.status_code == 200

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email_verified"] is True


def test_login_and_password_reset_flow(client: TestClient):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "reset@mtrxtech.com",
            "password": "OldPassword123!",
            "display_name": "Reset Host",
        },
    )
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "reset@mtrxtech.com"})
    assert forgot.status_code == 200
    reset_token = forgot.json()["reset_token"]
    assert reset_token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword456!"},
    )
    assert reset.status_code == 200

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@mtrxtech.com", "password": "OldPassword123!"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@mtrxtech.com", "password": "NewPassword456!"},
    )
    assert new_login.status_code == 200


def test_login_rate_limiting(client: TestClient):
    for _ in range(10):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@mtrxtech.com", "password": "wrong"},
        )
        assert r.status_code == 401
    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit@mtrxtech.com", "password": "wrong"},
    )
    assert blocked.status_code == 429


def test_security_headers_and_api_robots_restriction(client: TestClient):
    res = client.get("/api/v1/rooms/archetypes")
    assert res.status_code == 200
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert "display-capture=()" in res.headers.get("permissions-policy", "")
    assert "frame-ancestors 'none'" in res.headers.get("content-security-policy", "")
    assert "noindex" in res.headers.get("x-robots-tag", "")
    assert "nosnippet" in res.headers.get("x-robots-tag", "")
