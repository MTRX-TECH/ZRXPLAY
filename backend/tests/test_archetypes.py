from fastapi.testclient import TestClient


def _setup_match(
    client: TestClient,
    host_headers: dict[str, str],
    quiz_id: str,
    archetype: str,
    player_names: list[str],
):
    room = client.post(
        "/api/v1/rooms",
        headers=host_headers,
        json={"quiz_id": quiz_id, "archetype": archetype},
    ).json()
    tokens = {}
    pids = {}
    for name in player_names:
        j = client.post(
            "/api/v1/guest/join",
            json={"pin_code": room["pin_code"], "display_name": name},
        ).json()
        tokens[name] = j["guest_token"]
        pids[name] = j["participant_id"]
    start = client.post(f"/api/v1/rooms/{room['id']}/start", headers=host_headers)
    assert start.status_code == 200
    return room["id"], tokens, pids


def test_archetype_luck_speed_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "luck_speed", ["P1", "P2"]
    )
    ans = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["P1"]},
        json={"option_code": "B"},
    )
    assert ans.status_code == 200
    assert ans.json()["personal_state"]["pending_chests"] == 1

    chest = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["P1"]},
        json={"action": "open_chest", "payload": {"slot": 1}},
    )
    assert chest.status_code == 200
    assert chest.json()["personal_state"]["gold"] >= 50
    reveal = chest.json()["personal_state"]["last_chest_reveal"]
    assert reveal["chosen_slot"] == 1
    assert len(reveal["all_slots"]) == 3

    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200
    assert end.json()["status"] == "COMPLETED"
    assert end.json()["leaderboard"][0]["final_score"] > 0


def test_archetype_sabotage_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, pids = _setup_match(
        client, host_headers, published_quiz_id, "sabotage", ["Attacker", "Defender"]
    )
    client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Attacker"]},
        json={"option_code": "B"},
    )
    client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Defender"]},
        json={"option_code": "B"},
    )

    shield = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Defender"]},
        json={"action": "activate_shield"},
    )
    assert shield.status_code == 200
    assert shield.json()["personal_state"]["shield_rounds"] == 2

    drain = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Attacker"]},
        json={"action": "drain_resources", "payload": {"target_participant_id": pids["Defender"]}},
    )
    assert drain.status_code == 200
    assert drain.json()["result"]["blocked_by_shield"] is True

    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200
    assert end.json()["status"] == "COMPLETED"


def test_archetype_race_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "race", ["Racer1", "Racer2"]
    )
    r1 = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Racer1"]},
        json={"option_code": "B"},
    ).json()
    r2 = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Racer2"]},
        json={"option_code": "A"},
    ).json()
    assert r1["personal_state"]["distance"] > 0
    assert r2["personal_state"]["distance"] == 0

    nitro = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Racer1"]},
        json={"action": "use_nitro"},
    )
    assert nitro.status_code == 200

    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200
    assert end.json()["leaderboard"][0]["display_name"] == "Racer1"


def test_archetype_strategy_defense_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "strategy_defense", ["Commander"]
    )
    client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Commander"]},
        json={"option_code": "B"},
    )
    build = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Commander"]},
        json={"action": "build_tower", "payload": {"tower_type": "laser"}},
    )
    assert build.status_code == 200
    assert len(build.json()["personal_state"]["towers"]) == 1

    adv = client.post(f"/api/v1/rooms/{room_id}/advance", headers=host_headers)
    assert adv.status_code == 200

    state = client.get(
        "/api/v1/guest/room-state", headers={"X-Guest-Token": tokens["Commander"]}
    ).json()
    assert state["personal_state"]["wave"] == 1
    assert state["personal_state"]["enemies_defeated"] == 1

    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200
    assert end.json()["status"] == "COMPLETED"


def test_archetype_economy_idle_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "economy_idle", ["Barista"]
    )
    client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Barista"]},
        json={"option_code": "B"},
    )
    upg = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Barista"]},
        json={"action": "buy_upgrade", "payload": {"upgrade_key": "espresso_unit"}},
    )
    assert upg.status_code == 200
    assert upg.json()["personal_state"]["production_per_round"] == 55

    client.post(f"/api/v1/rooms/{room_id}/advance", headers=host_headers)
    state = client.get(
        "/api/v1/guest/room-state", headers={"X-Guest-Token": tokens["Barista"]}
    ).json()
    assert state["personal_state"]["total_produced"] >= 55

    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200
    assert end.json()["status"] == "COMPLETED"


def test_archetype_mystery_escape_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "mystery_escape", ["Detective"]
    )
    ans = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Detective"]},
        json={"option_code": "B"},
    ).json()
    assert ans["personal_state"]["clues"] >= 1
    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200
    assert end.json()["status"] == "COMPLETED"


def test_archetype_survival_challenge_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "survival_challenge", ["Ranger"]
    )
    client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Ranger"]},
        json={"option_code": "B"},
    )
    up = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Ranger"]},
        json={"action": "upgrade_shelter"},
    )
    assert up.status_code == 200
    assert up.json()["personal_state"]["shelter"] == 2
    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200


def test_archetype_space_expedition_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "space_expedition", ["Astronaut"]
    )
    client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Astronaut"]},
        json={"option_code": "B"},
    )
    warp = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Astronaut"]},
        json={"action": "warp_jump"},
    )
    assert warp.status_code == 200
    assert warp.json()["personal_state"]["planets_explored"] == 1
    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200


def test_archetype_last_player_standing_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "last_player_standing", ["Survivor"]
    )
    wrong = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": tokens["Survivor"]},
        json={"option_code": "A"},
    )
    assert wrong.status_code == 200
    assert wrong.json()["personal_state"]["lives"] == 2
    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200


def test_archetype_team_quest_full_match(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    room_id, tokens, _ = _setup_match(
        client, host_headers, published_quiz_id, "team_quest", ["Hero"]
    )
    team = client.post(
        "/api/v1/guest/action",
        headers={"X-Guest-Token": tokens["Hero"]},
        json={"action": "join_team", "payload": {"team": "Cobalt"}},
    )
    assert team.status_code == 200
    assert team.json()["personal_state"]["team"] == "Cobalt"
    end = client.post(f"/api/v1/rooms/{room_id}/end", headers=host_headers)
    assert end.status_code == 200
