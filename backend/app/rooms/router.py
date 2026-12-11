import secrets
import uuid
from datetime import timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.avatars.validator import sanitize_or_fallback_config
from app.config.settings import get_settings
from app.database.base import utcnow
from app.database.models import (
    GameParticipant,
    GameResult,
    GameRoom,
    GameRound,
    PlayerAnswer,
    PlayerAvatar,
    Quiz,
    QuizVersion,
    User,
)
from app.database.session import get_db
from app.game_engine.core.leaderboard_service import build_host_leaderboard
from app.game_engine.core.registry import list_archetypes_metadata
from app.game_engine.core.session_manager import (
    assert_room_transition,
    build_host_question_payload,
    build_player_question_payload,
    close_active_round,
    finalize_room_results,
    get_room_questions,
    open_round,
)
from app.quizzes.service import create_immutable_quiz_snapshot
from app.rooms.schemas import RemovePlayerIn, RoomCreateIn
from app.security.dependencies import require_host_or_admin
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/rooms", tags=["Game Rooms"])


def _generate_unique_pin(db: Session) -> str:
    for _ in range(30):
        pin = str(100000 + secrets.randbelow(900000))
        collision = db.scalar(
            select(GameRoom.id).where(
                GameRoom.pin_code == pin,
                GameRoom.status.in_(["CREATED", "WAITING", "STARTING", "ACTIVE", "PAUSED"]),
            )
        )
        if not collision:
            return pin
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Unable to allocate unique room PIN; please retry",
    )


def _get_owned_room(db: Session, room_id: uuid.UUID, user: User) -> GameRoom:
    room = db.scalar(select(GameRoom).where(GameRoom.id == room_id))
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room not found")
    if user.role != "super_admin" and room.host_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this room")
    return room


def _serialize_host_room(db: Session, room: GameRoom) -> dict[str, Any]:
    avatar_rows = db.scalars(select(PlayerAvatar).where(PlayerAvatar.room_id == room.id)).all()
    avatar_map = {a.participant_id: sanitize_or_fallback_config(db, a.configuration) for a in avatar_rows}
    participants = [
        {
            "id": str(p.id),
            "display_name": p.display_name,
            "is_connected": p.is_connected,
            "joined_at": p.joined_at.isoformat(),
            "avatar": avatar_map.get(p.id) or sanitize_or_fallback_config(db, None),
        }
        for p in room.participants
        if not p.is_removed
    ]
    current_question = None
    question_stats = None
    if room.current_question_index >= 0 and room.status in ("ACTIVE", "PAUSED"):
        round_obj = db.scalar(
            select(GameRound).where(
                GameRound.room_id == room.id,
                GameRound.question_index == room.current_question_index,
            )
        )
        if round_obj:
            current_question = build_host_question_payload(
                room, room.current_question_index, round_obj
            )
            answers = db.scalars(
                select(PlayerAnswer).where(PlayerAnswer.round_id == round_obj.id)
            ).all()
            correct_cnt = sum(1 for a in answers if a.is_correct)
            option_counts: dict[str, int] = {}
            for a in answers:
                option_counts[a.submitted_option_code] = (
                    option_counts.get(a.submitted_option_code, 0) + 1
                )
            question_stats = {
                "submitted_count": len(answers),
                "total_players": len(participants),
                "correct_count": correct_cnt,
                "incorrect_count": len(answers) - correct_cnt,
                "option_counts": option_counts,
            }

    return {
        "id": str(room.id),
        "pin_code": room.pin_code,
        "quiz_id": str(room.quiz_id),
        "quiz_title": room.quiz_version.snapshot_json.get("title", "Quiz"),
        "total_questions": len(get_room_questions(room)),
        "archetype": room.archetype,
        "status": room.status,
        "max_players": room.max_players,
        "current_question_index": room.current_question_index,
        "participants": participants,
        "participant_count": len(participants),
        "current_question": current_question,
        "question_stats": question_stats,
        "leaderboard": build_host_leaderboard(db, room),
        "created_at": room.created_at.isoformat(),
        "started_at": room.started_at.isoformat() if room.started_at else None,
        "ended_at": room.ended_at.isoformat() if room.ended_at else None,
        "expires_at": room.expires_at.isoformat(),
    }


@router.get("/archetypes")
def get_archetypes() -> list[dict[str, str]]:
    return list_archetypes_metadata()


@router.get("")
def list_my_rooms(
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rooms = db.scalars(
        select(GameRoom).where(GameRoom.host_id == user.id).order_by(GameRoom.created_at.desc())
    ).all()
    return [
        {
            "id": str(r.id),
            "pin_code": r.pin_code,
            "quiz_title": r.quiz_version.snapshot_json.get("title", "Quiz"),
            "archetype": r.archetype,
            "status": r.status,
            "participant_count": len([p for p in r.participants if not p.is_removed]),
            "created_at": r.created_at.isoformat(),
            "ended_at": r.ended_at.isoformat() if r.ended_at else None,
        }
        for r in rooms
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_room(
    payload: RoomCreateIn,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        quiz_uuid = uuid.UUID(payload.quiz_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid quiz_id")

    quiz = db.scalar(select(Quiz).where(Quiz.id == quiz_uuid))
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    if user.role != "super_admin" and quiz.host_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this quiz")

    latest_ver = db.scalar(
        select(QuizVersion)
        .where(QuizVersion.quiz_id == quiz.id)
        .order_by(QuizVersion.version_number.desc())
        .limit(1)
    )
    if not latest_ver:
        latest_ver = create_immutable_quiz_snapshot(db, quiz, user.id)
        if quiz.status == "draft":
            quiz.status = "published"

    settings = get_settings()
    pin = _generate_unique_pin(db)
    room = GameRoom(
        host_id=user.id,
        quiz_id=quiz.id,
        quiz_version_id=latest_ver.id,
        pin_code=pin,
        archetype=payload.archetype,
        status="WAITING",
        max_players=payload.max_players,
        question_timer_override=payload.question_timer_override,
        config_json=payload.config_json,
        expires_at=utcnow() + timedelta(hours=settings.ROOM_DEFAULT_EXPIRY_HOURS),
    )
    db.add(room)
    db.commit()
    db.refresh(room)
    return _serialize_host_room(db, room)


@router.get("/{room_id}")
def get_room_host_view(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    return _serialize_host_room(db, room)


@router.post("/{room_id}/start")
async def start_room(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    assert_room_transition(room, "ACTIVE")
    room.status = "ACTIVE"
    room.started_at = utcnow()
    round_obj = open_round(db, room, 0)
    db.commit()
    db.refresh(room)

    host_q = build_host_question_payload(room, 0, round_obj)
    player_q = build_player_question_payload(room, 0, round_obj)
    await ws_manager.broadcast_host(str(room.id), "game.started", {"room_status": "ACTIVE"})
    await ws_manager.broadcast_host(str(room.id), "question.host_view", host_q)
    await ws_manager.broadcast_players(str(room.id), "game.started", {"room_status": "ACTIVE"})
    await ws_manager.broadcast_players(str(room.id), "question.player_view", player_q)
    return _serialize_host_room(db, room)


@router.post("/{room_id}/pause")
async def pause_room(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    assert_room_transition(room, "PAUSED")
    room.status = "PAUSED"
    round_obj = db.scalar(
        select(GameRound).where(
            GameRound.room_id == room.id,
            GameRound.question_index == room.current_question_index,
        )
    )
    if round_obj and round_obj.status == "active":
        now = utcnow()
        dl = round_obj.deadline_at
        if dl.tzinfo is None:
            dl = dl.replace(tzinfo=timezone.utc)
        round_obj.status = "paused"
        round_obj.paused_at = now
        round_obj.remaining_seconds_on_pause = max(1, int((dl - now).total_seconds()))
    db.commit()
    db.refresh(room)

    await ws_manager.broadcast_host(str(room.id), "game.paused", {"room_status": "PAUSED"})
    await ws_manager.broadcast_players(str(room.id), "game.paused", {"room_status": "PAUSED"})
    return _serialize_host_room(db, room)


@router.post("/{room_id}/resume")
async def resume_room(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    assert_room_transition(room, "ACTIVE")
    room.status = "ACTIVE"
    round_obj = db.scalar(
        select(GameRound).where(
            GameRound.room_id == room.id,
            GameRound.question_index == room.current_question_index,
        )
    )
    if round_obj and round_obj.status == "paused":
        rem = round_obj.remaining_seconds_on_pause or 15
        round_obj.status = "active"
        round_obj.deadline_at = utcnow() + timedelta(seconds=rem)
        round_obj.paused_at = None
    db.commit()
    db.refresh(room)

    await ws_manager.broadcast_host(str(room.id), "game.resumed", {"room_status": "ACTIVE"})
    await ws_manager.broadcast_players(str(room.id), "game.resumed", {"room_status": "ACTIVE"})
    return _serialize_host_room(db, room)


@router.post("/{room_id}/advance")
async def advance_room(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    if room.status not in ("ACTIVE", "PAUSED"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only advance an active or paused game",
        )
    close_active_round(db, room)
    questions = get_room_questions(room)
    next_idx = room.current_question_index + 1

    if next_idx >= len(questions):
        room.status = "COMPLETED"
        room.ended_at = utcnow()
        leaderboard = finalize_room_results(db, room)
        db.refresh(room)
        await ws_manager.broadcast_host(
            str(room.id), "game.completed", {"leaderboard": leaderboard}
        )
        await ws_manager.broadcast_players(
            str(room.id), "game.completed", {"room_status": "COMPLETED"}
        )
        return _serialize_host_room(db, room)

    room.status = "ACTIVE"
    round_obj = open_round(db, room, next_idx)
    db.commit()
    db.refresh(room)

    host_q = build_host_question_payload(room, next_idx, round_obj)
    player_q = build_player_question_payload(room, next_idx, round_obj)
    await ws_manager.broadcast_host(str(room.id), "question.host_view", host_q)
    await ws_manager.broadcast_host(
        str(room.id), "leaderboard.updated", {"leaderboard": build_host_leaderboard(db, room)}
    )
    await ws_manager.broadcast_players(str(room.id), "question.player_view", player_q)
    return _serialize_host_room(db, room)


@router.post("/{room_id}/end")
async def end_room(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    assert_room_transition(room, "COMPLETED")
    room.status = "COMPLETED"
    room.ended_at = utcnow()
    leaderboard = finalize_room_results(db, room)
    db.refresh(room)

    await ws_manager.broadcast_host(str(room.id), "game.completed", {"leaderboard": leaderboard})
    await ws_manager.broadcast_players(
        str(room.id), "game.completed", {"room_status": "COMPLETED"}
    )
    return _serialize_host_room(db, room)


@router.post("/{room_id}/remove-player")
async def remove_player(
    room_id: uuid.UUID,
    payload: RemovePlayerIn,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    room = _get_owned_room(db, room_id, user)
    try:
        pid = uuid.UUID(payload.participant_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid participant_id")

    participant = db.scalar(
        select(GameParticipant).where(
            GameParticipant.id == pid, GameParticipant.room_id == room.id
        )
    )
    if not participant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participant not found")
    participant.is_removed = True
    participant.is_connected = False
    db.commit()

    await ws_manager.broadcast_host(
        str(room.id), "room.player_left", {"participant_id": str(participant.id)}
    )
    return {"message": "Participant removed"}


@router.get("/{room_id}/leaderboard")
def get_room_leaderboard(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    return {
        "room_id": str(room.id),
        "archetype": room.archetype,
        "status": room.status,
        "leaderboard": build_host_leaderboard(db, room),
    }


@router.get("/{room_id}/results")
def get_room_results(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    results = db.scalars(
        select(GameResult).where(GameResult.room_id == room.id).order_by(GameResult.rank)
    ).all()
    if results:
        leaderboard = [r.summary_json for r in results]
    else:
        leaderboard = build_host_leaderboard(db, room)
    return {
        "room_id": str(room.id),
        "pin_code": room.pin_code,
        "archetype": room.archetype,
        "status": room.status,
        "leaderboard": leaderboard,
    }


@router.get("/{room_id}/host-report")
def get_host_report(
    room_id: uuid.UUID,
    user: User = Depends(require_host_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = _get_owned_room(db, room_id, user)
    questions = get_room_questions(room)
    rounds = db.scalars(
        select(GameRound).where(GameRound.room_id == room.id).order_by(GameRound.question_index)
    ).all()

    question_breakdown = []
    for r in rounds:
        q = questions[r.question_index]
        ans_list = db.scalars(select(PlayerAnswer).where(PlayerAnswer.round_id == r.id)).all()
        correct = sum(1 for a in ans_list if a.is_correct)
        question_breakdown.append(
            {
                "question_number": r.question_index + 1,
                "question_text": q["question_text"],
                "correct_option_code": q["correct_option_code"],
                "total_responses": len(ans_list),
                "correct_responses": correct,
                "accuracy_pct": round((correct / len(ans_list)) * 100, 1) if ans_list else 0.0,
            }
        )

    return {
        "room_id": str(room.id),
        "quiz_title": room.quiz_version.snapshot_json.get("title", "Quiz"),
        "archetype": room.archetype,
        "status": room.status,
        "leaderboard": build_host_leaderboard(db, room),
        "question_breakdown": question_breakdown,
    }
