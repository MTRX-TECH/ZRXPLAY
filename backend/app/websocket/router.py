import uuid
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.avatars.service import get_or_create_player_avatar
from app.avatars.validator import validate_avatar_configuration
from app.database.base import utcnow
from app.database.models import GameParticipant, GameRoom, User
from app.database.session import SessionLocal, get_db
from app.security.tokens import decode_access_token, hash_token
from app.websocket.manager import ws_manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/rooms/{room_id}")
async def room_websocket(
    websocket: WebSocket,
    room_id: uuid.UUID,
    token: Optional[str] = Query(default=None),
    guest_token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> None:
    room_key = str(room_id)
    if token:
        access_tok: Optional[str] = token
        guest_tok: Optional[str] = None
    elif guest_token:
        access_tok = None
        guest_tok = guest_token
    else:
        access_tok = websocket.cookies.get("zrx_access_token")
        guest_tok = websocket.cookies.get("zrx_guest_token")

    try:
        room = db.scalar(select(GameRoom).where(GameRoom.id == room_id))
        if not room or room.status == "EXPIRED":
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        # Branch 1: Host or Super Admin WebSocket connection
        if access_tok:
            try:
                payload = decode_access_token(access_tok)
                uid = uuid.UUID(payload["sub"])
            except (jwt.PyJWTError, KeyError, ValueError):
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return

            user = db.scalar(select(User).where(User.id == uid))
            if not user or user.status == "suspended":
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return
            if user.role != "super_admin" and room.host_id != user.id:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return

            room_status = room.status
            db.close()
            await ws_manager.connect_host(room_key, websocket)
            await ws_manager.broadcast_host(
                room_key, "host.connected", {"room_id": room_key, "status": room_status}
            )
            try:
                while True:
                    msg = await websocket.receive_json()
                    if msg.get("type") == "ping":
                        await websocket.send_json({"event": "pong", "server_time": utcnow().isoformat()})
            except WebSocketDisconnect:
                await ws_manager.disconnect_host(room_key, websocket)
            return

        # Branch 2: Guest Player WebSocket connection
        if guest_tok:
            participant = db.scalar(
                select(GameParticipant).where(
                    GameParticipant.guest_token_hash == hash_token(guest_tok),
                    GameParticipant.room_id == room_id,
                    GameParticipant.is_removed.is_(False),
                )
            )
            if not participant:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return

            participant.is_connected = True
            participant.last_seen_at = utcnow()
            pid = str(participant.id)
            room_status = room.status
            db.commit()
            db.close()

            await ws_manager.connect_player(room_key, pid, websocket)
            await ws_manager.send_to_player(
                room_key,
                pid,
                "player.connected",
                {"room_id": room_key, "participant_id": pid, "room_status": room_status},
            )
            try:
                while True:
                    msg = await websocket.receive_json()
                    msg_type = msg.get("type") or msg.get("event")
                    if msg_type == "ping":
                        await websocket.send_json({"event": "pong", "server_time": utcnow().isoformat()})
                    elif msg_type in ("avatar:update", "avatar:confirm"):
                        config_in = msg.get("configuration") or msg.get("data", {}).get("configuration")
                        if isinstance(config_in, dict):
                            with SessionLocal() as db_av:
                                try:
                                    validated = validate_avatar_configuration(
                                        db_av, config_in, participant_id=uuid.UUID(pid)
                                    )
                                    av_row = get_or_create_player_avatar(
                                        db_av,
                                        participant_id=uuid.UUID(pid),
                                        room_id=room_id,
                                    )
                                    av_row.configuration = validated
                                    av_row.confirmed = msg_type == "avatar:confirm"
                                    db_av.commit()
                                    await ws_manager.broadcast_host(
                                        room_key,
                                        "avatar:updated",
                                        {
                                            "participant_id": pid,
                                            "avatar": validated,
                                            "confirmed": av_row.confirmed,
                                        },
                                    )
                                    await ws_manager.send_to_player(
                                        room_key,
                                        pid,
                                        "player:avatar:confirmed"
                                        if av_row.confirmed
                                        else "avatar:updated",
                                        {"avatar": validated, "confirmed": av_row.confirmed},
                                    )
                                except Exception:
                                    await ws_manager.send_to_player(
                                        room_key,
                                        pid,
                                        "game.error",
                                        {"detail": "Invalid avatar configuration"},
                                    )
            except WebSocketDisconnect:
                await ws_manager.disconnect_player(room_key, pid)
            return

        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
    finally:
        if db:
            db.close()
