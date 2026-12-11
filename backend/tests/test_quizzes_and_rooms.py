from fastapi.testclient import TestClient


def test_quiz_studio_lifecycle_and_immutable_snapshot(
    client: TestClient, host_headers: dict[str, str], published_quiz_id: str
):
    # Create a room from the published quiz
    room_res = client.post(
        "/api/v1/rooms",
        headers=host_headers,
        json={"quiz_id": published_quiz_id, "archetype": "race"},
    )
    assert room_res.status_code == 201
    room = room_res.json()
    assert len(room["pin_code"]) == 6
    assert room["status"] == "WAITING"

    # Join a player and start the game
    join = client.post(
        "/api/v1/guest/join",
        json={"pin_code": room["pin_code"], "display_name": "SnapshotPlayer"},
    )
    assert join.status_code == 201
    start = client.post(f"/api/v1/rooms/{room['id']}/start", headers=host_headers)
    assert start.status_code == 200
    original_q1 = start.json()["current_question"]["question_text"]

    # Edit the quiz title & delete/add questions AFTER room started
    client.patch(
        f"/api/v1/quizzes/{published_quiz_id}",
        headers=host_headers,
        json={"title": "Edited Title Mid-Game"},
    )
    # Active room MUST still retain the immutable snapshot question
    room_after = client.get(f"/api/v1/rooms/{room['id']}", headers=host_headers).json()
    assert room_after["quiz_title"] == "Android & Cloud Basics"
    assert room_after["current_question"]["question_text"] == original_q1

    # Duplicate & archive work
    dup = client.post(f"/api/v1/quizzes/{published_quiz_id}/duplicate", headers=host_headers)
    assert dup.status_code == 201
    dup_id = dup.json()["id"]
    arch = client.post(f"/api/v1/quizzes/{dup_id}/archive", headers=host_headers)
    assert arch.status_code == 200
    assert arch.json()["status"] == "archived"

    # Deleting a quiz used by a room is blocked with 409; deleting unused duplicate succeeds
    del_used = client.delete(f"/api/v1/quizzes/{published_quiz_id}", headers=host_headers)
    assert del_used.status_code == 409
    del_dup = client.delete(f"/api/v1/quizzes/{dup_id}", headers=host_headers)
    assert del_dup.status_code == 200


def test_bulk_text_import_questions(client: TestClient, host_headers: dict[str, str]):
    quiz_res = client.post(
        "/api/v1/quizzes",
        headers=host_headers,
        json={"title": "Imported Science Quiz", "subject": "Science"},
    )
    assert quiz_res.status_code == 201
    quiz_id = quiz_res.json()["id"]

    raw_text = """
1. What is the chemical symbol for Water?
A. O2
B. H2O *
C. CO2
D. NaCl
Explanation: Water is composed of two hydrogen atoms and one oxygen atom.

Q2) Which planet is closest to the Sun?
A) Venus
B) Mars
C) Mercury
D) Earth
Answer: C
"""
    imp = client.post(
        f"/api/v1/quizzes/{quiz_id}/questions/import-text",
        headers=host_headers,
        json={"raw_text": raw_text},
    )
    assert imp.status_code == 201
    data = imp.json()
    assert data["imported_count"] == 2
    assert len(data["questions"]) == 2
    q1_correct = [o["option_code"] for o in data["questions"][0]["options"] if o["is_correct"]]
    q2_correct = [o["option_code"] for o in data["questions"][1]["options"] if o["is_correct"]]
    assert q1_correct == ["B"]
    assert q2_correct == ["C"]
