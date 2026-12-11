import json

from fastapi.testclient import TestClient


def test_multiplayer_duplicate_names_idempotency_and_ws_isolation(
    client: TestClient,
    host_headers: dict[str, str],
    published_quiz_id: str,
):
    room = client.post(
        "/api/v1/rooms",
        headers=host_headers,
        json={"quiz_id": published_quiz_id, "archetype": "race", "max_players": 10},
    ).json()
    room_id = room["id"]
    pin = room["pin_code"]
    host_token = host_headers["Authorization"].split(" ")[1]

    # Player 1 joins
    p1 = client.post("/api/v1/guest/join", json={"pin_code": pin, "display_name": "Nova"})
    assert p1.status_code == 201
    p1_tok = p1.json()["guest_token"]

    # Duplicate display name rejected
    dup = client.post("/api/v1/guest/join", json={"pin_code": pin, "display_name": "nova"})
    assert dup.status_code == 409

    # Player 2 joins
    p2 = client.post("/api/v1/guest/join", json={"pin_code": pin, "display_name": "Orion"})
    assert p2.status_code == 201

    # WebSocket isolation: Host receives question.host_view, Player receives question.player_view ONLY
    with client.websocket_connect(f"/ws/rooms/{room_id}?token={host_token}") as ws_host:
        conn_h = ws_host.receive_json()
        assert conn_h["event"] == "host.connected"

        with client.websocket_connect(f"/ws/rooms/{room_id}?guest_token={p1_tok}") as ws_player:
            conn_p = ws_player.receive_json()
            assert conn_p["event"] == "player.connected"

            # Start game triggers broadcasts
            start_res = client.post(f"/api/v1/rooms/{room_id}/start", headers=host_headers)
            assert start_res.status_code == 200

            h_evt1 = ws_host.receive_json()
            h_evt2 = ws_host.receive_json()
            assert {h_evt1["event"], h_evt2["event"]} == {"game.started", "question.host_view"}

            p_evt1 = ws_player.receive_json()
            p_evt2 = ws_player.receive_json()
            assert {p_evt1["event"], p_evt2["event"]} == {"game.started", "question.player_view"}
            p_dump = json.dumps([p_evt1, p_evt2])
            assert "correct_option_code" not in p_dump
            assert "Android" not in p_dump
            assert "Kotlin" not in p_dump

    # Duplicate submission prevention & idempotency
    ans1 = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": p1_tok},
        json={"option_code": "B", "idempotency_key": "idem-q1-p1"},
    )
    assert ans1.status_code == 200
    assert ans1.json()["is_correct"] is True

    # Same idempotency key returns idempotent response without double points
    ans_idem = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": p1_tok},
        json={"option_code": "B", "idempotency_key": "idem-q1-p1"},
    )
    assert ans_idem.status_code == 200
    assert ans_idem.json()["duplicate_idempotent"] is True

    # Different idempotency key for same round is rejected with 409
    ans_dup = client.post(
        "/api/v1/guest/answer",
        headers={"X-Guest-Token": p1_tok},
        json={"option_code": "A", "idempotency_key": "idem-q1-p1-second"},
    )
    assert ans_dup.status_code == 409

    # Reconnect works
    rec = client.post("/api/v1/guest/reconnect", json={"guest_token": p1_tok})
    assert rec.status_code == 200
    assert rec.json()["display_name"] == "Nova"
