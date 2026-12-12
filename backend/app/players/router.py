import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.avatars.service import get_or_create_player_avatar
from app.avatars.validator import sanitize_or_fallback_config, validate_avatar_configuration
from app.config.settings import get_settings
from app.database.base import utcnow
from app.database.models import (
    GameParticipant,
    GameResult,
    GameRoom,
    GameRound,
    PlayerAnswer,
    PlayerGameState,
)
from app.database.session import get_db
from app.game_engine.core.leaderboard_service import build_host_leaderboard
from app.game_engine.core.registry import get_archetype_engine
from app.game_engine.core.session_manager import (
    build_player_question_payload,
    execute_archetype_action,
    submit_player_answer,
)
from app.players.schemas import GuestActionIn, GuestAnswerIn, GuestJoinIn, GuestReconnectIn
from app.security.dependencies import get_current_guest_participant
from app.security.rate_limit import pin_fail_rate_limiter, pin_join_rate_limiter
from app.security.tokens import generate_opaque_token, hash_token
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/guest", tags=["Guest Player"])


def _build_guest_room_state(db: Session, room: GameRoom, participant: GameParticipant) -> dict[str, Any]:
    engine = get_archetype_engine(room.archetype)
    state_row = db.scalar(
        select(PlayerGameState).where(
            PlayerGameState.room_id == room.id,
            PlayerGameState.participant_id == participant.id,
        )
    )
    personal_state = (
        engine.sanitize_for_player(state_row.state_json)
        if state_row
        else engine.initialize_player_state(room.config_json)
    )

    current_question = None
    already_submitted = False
    if room.current_question_index >= 0 and room.status in ("ACTIVE", "PAUSED"):
        round_obj = db.scalar(
            select(GameRound).where(
                GameRound.room_id == room.id,
                GameRound.question_index == room.current_question_index,
            )
        )
        if round_obj and round_obj.status in ("active", "paused"):
            current_question = build_player_question_payload(
                room, room.current_question_index, round_obj
            )
            ans = db.scalar(
                select(PlayerAnswer).where(
                    PlayerAnswer.round_id == round_obj.id,
                    PlayerAnswer.participant_id == participant.id,
                )
            )
            already_submitted = ans is not None

    personal_summary = None
    if room.status == "COMPLETED":
        res = db.scalar(
            select(GameResult).where(
                GameResult.room_id == room.id,
                GameResult.participant_id == participant.id,
            )
        )
        if res:
            personal_summary = {
                "educational_score": res.educational_score,
                "game_score": res.game_score,
                "final_score": res.final_score,
                "correct_count": res.correct_count,
                "total_questions": res.total_questions,
            }

    avatar_row = get_or_create_player_avatar(db, participant_id=participant.id, room_id=room.id)
    return {
        "room_id": str(room.id),
        "participant_id": str(participant.id),
        "display_name": participant.display_name,
        "archetype": room.archetype,
        "room_status": room.status,
        "avatar": sanitize_or_fallback_config(db, avatar_row.configuration),
        "personal_state": personal_state,
        "current_question": current_question,
        "already_submitted": already_submitted,
        "personal_summary": personal_summary,
    }


@router.post("/join", status_code=status.HTTP_201_CREATED)
async def join_room(
    payload: GuestJoinIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "unknown"
    pin_join_rate_limiter.check(
        f"pin_join:{client_ip}",
        detail="Too many join attempts. Please wait a moment and try again.",
    )

    room = db.scalar(
        select(GameRoom).where(
            GameRoom.pin_code == payload.pin_code,
            GameRoom.status.in_(["WAITING", "STARTING", "ACTIVE"]),
        )
    )
    if not room:
        pin_fail_rate_limiter.check(
            f"pin_fail:{client_ip}",
            detail="Too many invalid PIN attempts. Please wait a moment and try again.",
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active game room found for this six-digit PIN",
        )

    clean_name = payload.display_name.strip()
    if len(clean_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Display name must be at least 2 characters",
        )

    active_count = (
        db.scalar(
            select(func.count(GameParticipant.id)).where(
                GameParticipant.room_id == room.id,
                GameParticipant.is_removed.is_(False),
            )
        )
        or 0
    )
    if active_count >= room.max_players:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This room has reached its maximum player limit",
        )

    duplicate = db.scalar(
        select(GameParticipant).where(
            GameParticipant.room_id == room.id,
            func.lower(GameParticipant.display_name) == clean_name.lower(),
            GameParticipant.is_removed.is_(False),
        )
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Display name '{clean_name}' is already taken in this room",
        )

    raw_guest_token = generate_opaque_token(32)
    participant = GameParticipant(
        room_id=room.id,
        display_name=clean_name,
        guest_token_hash=hash_token(raw_guest_token),
        is_connected=True,
    )
    db.add(participant)
    db.flush()

    engine = get_archetype_engine(room.archetype)
    db.add(
        PlayerGameState(
            room_id=room.id,
            participant_id=participant.id,
            archetype=room.archetype,
            state_json=engine.initialize_player_state(room.config_json),
        )
    )
    initial_avatar = None
    if payload.avatar_configuration:
        initial_avatar = validate_avatar_configuration(
            db, payload.avatar_configuration, participant_id=participant.id
        )
    get_or_create_player_avatar(
        db,
        participant_id=participant.id,
        room_id=room.id,
        initial_config=initial_avatar,
    )
    db.commit()
    db.refresh(participant)

    settings = get_settings()
    response.set_cookie(
        key="zrx_guest_token",
        value=raw_guest_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ROOM_DEFAULT_EXPIRY_HOURS * 3600,
        path="/",
    )

    avatar_row = get_or_create_player_avatar(db, participant_id=participant.id, room_id=room.id)
    await ws_manager.broadcast_host(
        str(room.id),
        "room.player_joined",
        {
            "participant_id": str(participant.id),
            "display_name": participant.display_name,
            "avatar": sanitize_or_fallback_config(db, avatar_row.configuration),
        },
    )

    state = _build_guest_room_state(db, room, participant)
    state["guest_token"] = raw_guest_token
    return state


@router.post("/reconnect")
def reconnect_guest(
    payload: GuestReconnectIn,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    participant = db.scalar(
        select(GameParticipant).where(
            GameParticipant.guest_token_hash == hash_token(payload.guest_token)
        )
    )
    if not participant or participant.is_removed:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired guest session",
        )
    room = db.scalar(select(GameRoom).where(GameRoom.id == participant.room_id))
    if not room or room.status == "EXPIRED":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Room expired")

    participant.is_connected = True
    participant.last_seen_at = utcnow()
    db.commit()
    return _build_guest_room_state(db, room, participant)


@router.get("/room-state")
def get_guest_room_state(
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = db.scalar(select(GameRoom).where(GameRoom.id == participant.room_id))
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room not found")
    return _build_guest_room_state(db, room, participant)


@router.get("/opponents")
def list_opponent_targets(
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> list[dict[str, str]]:
    """Return only participant_id and display_name of active opponents for steal/sabotage targeting.
    Never exposes scores, answers, or private game state."""
    others = db.scalars(
        select(GameParticipant).where(
            GameParticipant.room_id == participant.room_id,
            GameParticipant.id != participant.id,
            GameParticipant.is_removed.is_(False),
        )
    ).all()
    return [{"participant_id": str(o.id), "display_name": o.display_name} for o in others]


@router.post("/answer")
async def submit_answer(
    payload: GuestAnswerIn,
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = db.scalar(select(GameRoom).where(GameRoom.id == participant.room_id))
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room not found")

    idem = payload.idempotency_key or f"{participant.id}:{room.current_question_index}:{uuid.uuid4().hex}"
    result = submit_player_answer(
        db,
        room=room,
        participant=participant,
        option_code=payload.option_code,
        idempotency_key=idem,
    )

    # Notify ONLY the Host about submission and lightweight leaderboard update
    await ws_manager.broadcast_host(
        str(room.id),
        "answer.player_submitted",
        {
            "participant_id": str(participant.id),
            "display_name": participant.display_name,
            "question_index": room.current_question_index,
            "submitted_option_code": result["submitted_option_code"],
            "is_correct": result.get("is_correct", False),
        },
    )
    await ws_manager.broadcast_host(
        str(room.id),
        "leaderboard.updated",
        {"leaderboard": build_host_leaderboard(db, room, include_avatars=False)},
    )
    return result


@router.post("/action")
async def perform_archetype_action(
    payload: GuestActionIn,
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    room = db.scalar(select(GameRoom).where(GameRoom.id == participant.room_id))
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room not found")

    result = execute_archetype_action(
        db,
        room=room,
        participant=participant,
        action=payload.action,
        payload=payload.payload,
    )

    await ws_manager.broadcast_host(
        str(room.id),
        "leaderboard.updated",
        {"leaderboard": build_host_leaderboard(db, room)},
    )
    return result
