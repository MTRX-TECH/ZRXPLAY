from fastapi.testclient import TestClient


def test_super_admin_controls_and_authorization(
    client: TestClient,
    super_admin_headers: dict[str, str],
    host_headers: dict[str, str],
):
    # Host cannot access admin endpoints
    assert client.get("/api/v1/admin/overview", headers=host_headers).status_code == 403

    # Super Admin can view overview, users, health, audit logs
    ov = client.get("/api/v1/admin/overview", headers=super_admin_headers)
    assert ov.status_code == 200
    assert ov.json()["total_hosts"] >= 1

    health = client.get("/api/v1/admin/system-health", headers=super_admin_headers)
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    users = client.get("/api/v1/admin/users", headers=super_admin_headers).json()
    host_user = next(u for u in users if u["role"] == "host")

    # Suspend Host -> Host can no longer access protected endpoints
    susp = client.patch(
        f"/api/v1/admin/users/{host_user['id']}/status",
        headers=super_admin_headers,
        json={"status": "suspended"},
    )
    assert susp.status_code == 200
    assert client.get("/api/v1/quizzes", headers=host_headers).status_code == 403

    # Reactivate Host
    react = client.patch(
        f"/api/v1/admin/users/{host_user['id']}/status",
        headers=super_admin_headers,
        json={"status": "active"},
    )
    assert react.status_code == 200
    assert client.get("/api/v1/quizzes", headers=host_headers).status_code == 200
