import json

from fastapi.testclient import TestClient


def test_critical_host_player_data_isolation(
    client: TestClient,
    host_headers: dict[str, str],
    host2_headers: dict[str, str],
    published_quiz_id: str,
):
    # Host 1 creates room
    room = client.post(
        "/api/v1/rooms",
        headers=host_headers,
        json={"quiz_id": published_quiz_id, "archetype": "luck_speed"},
    ).json()
    room_id = room["id"]
    pin = room["pin_code"]

    # Player 1 & Player 2 join
    p1 = client.post("/api/v1/guest/join", json={"pin_code": pin, "display_name": "Alice"}).json()
    p2 = client.post("/api/v1/guest/join", json={"pin_code": pin, "display_name": "Bob"}).json()
    p1_headers = {"X-Guest-Token": p1["guest_token"]}
    p2_headers = {"X-Guest-Token": p2["guest_token"]}

    # Start game
    start = client.post(f"/api/v1/rooms/{room_id}/start", headers=host_headers)
    assert start.status_code == 200

    # Clear any cookies set during host fixture registration so p1_headers is tested in isolation
    client.cookies.clear()

    # 1. Player cannot access Host endpoints
    assert client.get(f"/api/v1/rooms/{room_id}", headers=p1_headers).status_code == 401
    assert client.get("/api/v1/quizzes", headers=p1_headers).status_code == 401

    # 2. Player cannot access Super Admin endpoints
    assert client.get("/api/v1/admin/overview", headers=p1_headers).status_code == 401

    # 3, 4, 5, 6. Player room-state MUST NOT contain question_text, option text, correct_option_code, or leaderboard
    p1_state = client.get("/api/v1/guest/room-state", headers=p1_headers).json()
    raw_dump = json.dumps(p1_state)
    assert "Android" not in raw_dump
    assert "Kotlin" not in raw_dump
    assert "Python" not in raw_dump
    assert "correct_option_code" not in raw_dump
    assert "explanation" not in raw_dump
    assert "leaderboard" not in raw_dump
    assert p1_state["current_question"]["available_option_codes"] == ["A", "B", "C", "D"]

    # 7. Player cannot inspect another player's private game state (opponents list has only id + name)
    opponents = client.get("/api/v1/guest/opponents", headers=p1_headers).json()
    assert len(opponents) == 1
    assert set(opponents[0].keys()) == {"participant_id", "display_name"}

    # 8. Player cannot manipulate scores (extra fields ignored / no score endpoint)
    ans = client.post(
        "/api/v1/guest/answer",
        headers=p1_headers,
        json={"option_code": "B", "score": 999999},
    )
    assert ans.status_code == 200
    assert ans.json()["points_awarded"] <= 1500

    # 9. Host 2 cannot use Host 1's quiz to create a room
    room2 = client.post(
        "/api/v1/rooms",
        headers=host2_headers,
        json={"quiz_id": published_quiz_id, "archetype": "race"},
    )
    # 10. Host 2 cannot access Host 1's private quizzes or rooms
    assert room2.status_code == 403
    assert client.get(f"/api/v1/quizzes/{published_quiz_id}", headers=host2_headers).status_code == 403
    assert client.get(f"/api/v1/rooms/{room_id}", headers=host2_headers).status_code == 403
    assert p2_headers is not None
