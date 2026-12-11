from fastapi.testclient import TestClient

from app.avatars.catalog import DEFAULT_AVATAR_CONFIG


def test_avatar_catalog_presets_and_randomize(client: TestClient, host_headers: dict[str, str], published_quiz_id: str):
    assets = client.get("/api/v1/avatars/assets").json()
    assert len(assets) >= 60
    asset_ids = [a["asset_id"] for a in assets]
    assert len(set(asset_ids)) == len(asset_ids)

    presets = client.get("/api/v1/avatars/presets").json()
    assert len(presets) >= 6

    room = client.post(
        "/api/v1/rooms",
        headers=host_headers,
        json={"quiz_id": published_quiz_id, "archetype": "race"},
    ).json()
    join = client.post(
        "/api/v1/guest/join",
        json={"pin_code": room["pin_code"], "display_name": "AvatarPlayer"},
    ).json()
    g_headers = {"X-Guest-Token": join["guest_token"]}

    rand_cfg = client.post("/api/v1/avatars/randomize", headers=g_headers).json()["configuration"]
    assert rand_cfg["base_character"]

    # Save valid customized avatar
    custom = {**DEFAULT_AVATAR_CONFIG, "hairstyle": "hair_spiky", "clothing_color": "clothcol_emerald"}
    put_res = client.put(
        "/api/v1/avatars/configuration",
        headers=g_headers,
        json={"configuration": custom, "confirmed": True},
    )
    assert put_res.status_code == 200
    assert put_res.json()["configuration"]["hairstyle"] == "hair_spiky"

    # Reconnect restores saved avatar
    rec = client.post("/api/v1/guest/reconnect", json={"guest_token": join["guest_token"]}).json()
    assert rec["avatar"]["hairstyle"] == "hair_spiky"

    # Host leaderboard includes avatar
    lb = client.get(f"/api/v1/rooms/{room['id']}/leaderboard", headers=host_headers).json()
    assert lb["leaderboard"][0]["avatar"]["hairstyle"] == "hair_spiky"


def test_avatar_validation_rejects_locked_and_invalid_configs(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room = client.post(
        "/api/v1/rooms",
        headers=host_headers,
        json={"quiz_id": published_quiz_id, "archetype": "luck_speed"},
    ).json()
    join = client.post(
        "/api/v1/guest/join",
        json={"pin_code": room["pin_code"], "display_name": "LockedTester"},
    ).json()
    g_headers = {"X-Guest-Token": join["guest_token"]}

    # Locked legendary headwear cannot be equipped without unlock
    locked_cfg = {**DEFAULT_AVATAR_CONFIG, "headwear": "head_crown"}
    res_locked = client.put(
        "/api/v1/avatars/configuration",
        headers=g_headers,
        json={"configuration": locked_cfg},
    )
    assert res_locked.status_code == 403

    # Unknown asset ID rejected
    bad_cfg = {**DEFAULT_AVATAR_CONFIG, "hairstyle": "hair_nonexistent"}
    res_bad = client.put(
        "/api/v1/avatars/configuration",
        headers=g_headers,
        json={"configuration": bad_cfg},
    )
    assert res_bad.status_code == 400


def test_super_admin_svg_sanitization_and_asset_management(
    client: TestClient, super_admin_headers: dict[str, str]
):
    # Reject script injection in SVG upload
    malicious = client.post(
        "/api/v1/admin/avatars/assets",
        headers=super_admin_headers,
        json={
            "asset_id": "acc_bad_script",
            "category": "accessories",
            "display_name": "Bad SVG",
            "svg_content": '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        },
    )
    assert malicious.status_code == 400

    # Reject inline event handler
    event_svg = client.post(
        "/api/v1/admin/avatars/assets",
        headers=super_admin_headers,
        json={
            "asset_id": "acc_bad_onload",
            "category": "accessories",
            "display_name": "Bad Onload",
            "svg_content": '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><circle cx="10" cy="10" r="5"/></svg>',
        },
    )
    assert event_svg.status_code == 400

    # Valid clean SVG succeeds
    clean = client.post(
        "/api/v1/admin/avatars/assets",
        headers=super_admin_headers,
        json={
            "asset_id": "acc_star_pin",
            "category": "accessories",
            "display_name": "Star Pin",
            "rarity": "common",
            "svg_content": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><circle cx="50" cy="95" r="4" fill="#FBBF24"/></svg>',
        },
    )
    assert clean.status_code == 201

    # Toggle disable
    patch = client.patch(
        "/api/v1/admin/avatars/assets/acc_star_pin",
        headers=super_admin_headers,
        json={"enabled": False},
    )
    assert patch.status_code == 200
    assert patch.json()["enabled"] is False
