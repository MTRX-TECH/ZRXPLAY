import uuid
from datetime import timedelta, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import utcnow
from app.database.models import (
    GameParticipant,
    GameResult,
    GameReward,
    GameRoom,
    GameRound,
    PlayerAnswer,
    PlayerGameState,
)
from app.game_engine.core.answer_validator import validate_option_submission
from app.game_engine.core.base_archetype import ArchetypeActionError
from app.game_engine.core.leaderboard_service import build_host_leaderboard
from app.game_engine.core.registry import get_archetype_engine
from app.game_engine.core.scoring_engine import calculate_question_score

VALID_TRANSITIONS: dict[str, set[str]] = {
    "CREATED": {"WAITING", "EXPIRED"},
    "WAITING": {"STARTING", "ACTIVE", "COMPLETED", "EXPIRED"},
    "STARTING": {"ACTIVE", "COMPLETED", "EXPIRED"},
    "ACTIVE": {"PAUSED", "COMPLETED", "EXPIRED"},
    "PAUSED": {"ACTIVE", "COMPLETED", "EXPIRED"},
    "COMPLETED": {"EXPIRED"},
    "EXPIRED": set(),
}


def assert_room_transition(room: GameRoom, target_status: str) -> None:
    allowed = VALID_TRANSITIONS.get(room.status, set())
    if target_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid room transition from {room.status} to {target_status}",
        )


def get_room_questions(room: GameRoom) -> list[dict[str, Any]]:
    return list(room.quiz_version.snapshot_json.get("questions", []))


def build_host_question_payload(room: GameRoom, question_index: int, round_obj: GameRound) -> dict[str, Any]:
    questions = get_room_questions(room)
    q = questions[question_index]
    return {
        "round_id": str(round_obj.id),
        "question_index": question_index,
        "question_number": question_index + 1,
        "total_questions": len(questions),
        "question_id": q["question_id"],
        "question_type": q["question_type"],
        "question_text": q["question_text"],
        "options": [{"code": o["code"], "text": o["text"]} for o in q["options"]],
        "correct_option_code": q["correct_option_code"],
        "explanation": q.get("explanation"),
        "timer_seconds": room.question_timer_override or q["timer_seconds"],
        "deadline_at": round_obj.deadline_at.isoformat(),
    }


def build_player_question_payload(room: GameRoom, question_index: int, round_obj: GameRound) -> dict[str, Any]:
    """Strictly isolated Player payload: NO question text, NO option text, NO correct answer."""
    questions = get_room_questions(room)
    q = questions[question_index]
    return {
        "round_id": str(round_obj.id),
        "question_id": q["question_id"],
        "question_number": question_index + 1,
        "total_questions": len(questions),
        "available_option_codes": [o["code"] for o in q["options"]],
        "deadline_at": round_obj.deadline_at.isoformat(),
    }


def open_round(db: Session, room: GameRoom, question_index: int) -> GameRound:
    questions = get_room_questions(room)
    if question_index < 0 or question_index >= len(questions):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No more questions in this quiz",
        )
    q = questions[question_index]
    timer_s = room.question_timer_override or int(q["timer_seconds"])
    now = utcnow()
    round_obj = GameRound(
        room_id=room.id,
        question_index=question_index,
        question_id_ref=str(q["question_id"]),
        started_at=now,
        deadline_at=now + timedelta(seconds=timer_s),
        status="active",
    )
    room.current_question_index = question_index
    db.add(round_obj)
    db.flush()
    return round_obj


def close_active_round(db: Session, room: GameRoom) -> None:
    if room.current_question_index < 0:
        return
    round_obj = db.scalar(
        select(GameRound).where(
            GameRound.room_id == room.id,
            GameRound.question_index == room.current_question_index,
        )
    )
    if round_obj and round_obj.status != "ended":
        round_obj.status = "ended"
        round_obj.ended_at = utcnow()
        engine = get_archetype_engine(room.archetype)
        states = db.scalars(select(PlayerGameState).where(PlayerGameState.room_id == room.id)).all()
        for st in states:
            st.state_json = engine.on_round_end(
                st.state_json, round_index=round_obj.question_index, config=room.config_json
            )
            st.version += 1
        db.flush()


def submit_player_answer(
    db: Session,
    *,
    room: GameRoom,
    participant: GameParticipant,
    option_code: str,
    idempotency_key: str,
) -> dict[str, Any]:
    if room.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Room is not currently accepting answers",
        )

    existing = db.scalar(
        select(PlayerAnswer).where(PlayerAnswer.idempotency_key == idempotency_key)
    )
    if existing:
        return {
            "accepted": True,
            "duplicate_idempotent": True,
            "submitted_option_code": existing.submitted_option_code,
            "points_awarded": existing.total_points,
        }

    round_obj = db.scalar(
        select(GameRound).where(
            GameRound.room_id == room.id,
            GameRound.question_index == room.current_question_index,
        )
    )
    if not round_obj or round_obj.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active question round",
        )

    already_answered = db.scalar(
        select(PlayerAnswer).where(
            PlayerAnswer.round_id == round_obj.id,
            PlayerAnswer.participant_id == participant.id,
        )
    )
    if already_answered:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Answer already submitted for this question",
        )

    now = utcnow()
    deadline = round_obj.deadline_at
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    if now > deadline:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Submission deadline has passed",
        )

    started = round_obj.started_at
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    response_time_ms = max(0, int((now - started).total_seconds() * 1000))

    questions = get_room_questions(room)
    q_snap = questions[round_obj.question_index]
    try:
        is_correct, normalized_code = validate_option_submission(q_snap, option_code)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    timer_s = room.question_timer_override or int(q_snap["timer_seconds"])
    base_pts, speed_bonus, total_pts = calculate_question_score(
        is_correct=is_correct,
        response_time_ms=response_time_ms,
        question_duration_s=timer_s,
        base_points=int(q_snap.get("points", 1000)),
    )

    answer_row = PlayerAnswer(
        room_id=room.id,
        round_id=round_obj.id,
        participant_id=participant.id,
        submitted_option_code=normalized_code,
        is_correct=is_correct,
        response_time_ms=response_time_ms,
        base_points=base_pts,
        speed_bonus=speed_bonus,
        total_points=total_pts,
        idempotency_key=idempotency_key,
        submitted_at=now,
    )
    db.add(answer_row)

    engine = get_archetype_engine(room.archetype)
    state_row = db.scalar(
        select(PlayerGameState).where(
            PlayerGameState.room_id == room.id,
            PlayerGameState.participant_id == participant.id,
        )
    )
    if not state_row:
        state_row = PlayerGameState(
            room_id=room.id,
            participant_id=participant.id,
            archetype=room.archetype,
            state_json=engine.initialize_player_state(room.config_json),
        )
        db.add(state_row)
        db.flush()

    new_state, reward_events = engine.on_question_answered(
        state_row.state_json,
        is_correct=is_correct,
        base_points=base_pts,
        speed_bonus=speed_bonus,
        round_index=round_obj.question_index,
        config=room.config_json,
    )
    state_row.state_json = new_state
    state_row.version += 1

    for idx, rew in enumerate(reward_events):
        db.add(
            GameReward(
                room_id=room.id,
                participant_id=participant.id,
                round_id=round_obj.id,
                reward_type=rew["reward_type"],
                amount=rew["amount"],
                balance_after=rew["balance_after"],
                metadata_json=rew.get("metadata", {}),
                idempotency_key=f"{idempotency_key}:rew:{idx}",
            )
        )

    db.commit()
    return {
        "accepted": True,
        "submitted_option_code": normalized_code,
        "is_correct": is_correct,
        "points_awarded": total_pts,
        "personal_state": engine.sanitize_for_player(new_state),
    }


def execute_archetype_action(
    db: Session,
    *,
    room: GameRoom,
    participant: GameParticipant,
    action: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    if room.status not in ("ACTIVE", "PAUSED"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Game actions are only allowed during an active match",
        )
    engine = get_archetype_engine(room.archetype)
    state_row = db.scalar(
        select(PlayerGameState).where(
            PlayerGameState.room_id == room.id,
            PlayerGameState.participant_id == participant.id,
        )
    )
    if not state_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player state not found")

    target_state_row = None
    target_id_str = payload.get("target_participant_id")
    if target_id_str:
        try:
            target_uuid = uuid.UUID(str(target_id_str))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid target ID")
        target_state_row = db.scalar(
            select(PlayerGameState).where(
                PlayerGameState.room_id == room.id,
                PlayerGameState.participant_id == target_uuid,
            )
        )

    context = {
        "config": room.config_json,
        "current_round": max(0, room.current_question_index),
        "participant_id": str(participant.id),
        "target_state": target_state_row.state_json if target_state_row else None,
    }

    try:
        new_state, action_result, side_effects = engine.handle_player_action(
            state_row.state_json, action=action, payload=payload, context=context
        )
    except ArchetypeActionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    state_row.state_json = new_state
    state_row.version += 1

    for idx, eff in enumerate(side_effects):
        if eff.get("type") == "target_update" and target_state_row:
            target_state_row.state_json = eff["target_state"]
            target_state_row.version += 1
        elif eff.get("type") == "reward":
            db.add(
                GameReward(
                    room_id=room.id,
                    participant_id=participant.id,
                    reward_type=eff["reward_type"],
                    amount=eff["amount"],
                    balance_after=eff["balance_after"],
                    metadata_json=eff.get("metadata", {}),
                    idempotency_key=f"act:{participant.id}:{uuid.uuid4().hex}:{idx}",
                )
            )

    db.commit()
    return {
        "action": action,
        "result": action_result,
        "personal_state": engine.sanitize_for_player(new_state),
    }


def finalize_room_results(db: Session, room: GameRoom) -> list[dict[str, Any]]:
    close_active_round(db, room)
    leaderboard = build_host_leaderboard(db, room)
    total_q = len(get_room_questions(room))

    for entry in leaderboard:
        pid = uuid.UUID(entry["participant_id"])
        existing = db.scalar(
            select(GameResult).where(
                GameResult.room_id == room.id,
                GameResult.participant_id == pid,
            )
        )
        if not existing:
            db.add(
                GameResult(
                    room_id=room.id,
                    participant_id=pid,
                    educational_score=entry["educational_score"],
                    game_score=entry["game_score"],
                    final_score=entry["final_score"],
                    correct_count=entry["correct_count"],
                    total_questions=total_q,
                    total_response_time_ms=entry["total_response_time_ms"],
                    rank=entry["rank"],
                    summary_json=entry,
                )
            )
    db.commit()
    return leaderboard
