import uuid
from typing import Optional

import jwt
from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import GameParticipant, GameRoom, User
from app.database.session import get_db
from app.security.tokens import decode_access_token, hash_token


def _extract_bearer_token(
    authorization: Optional[str] = Header(default=None),
    access_cookie: Optional[str] = Cookie(default=None, alias="zrx_access_token"),
) -> Optional[str]:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    if access_cookie:
        return access_cookie
    return None


def get_current_user(
    token: Optional[str] = Depends(_extract_bearer_token),
    db: Session = Depends(get_db),
) -> User:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    user = db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    if user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended",
        )
    if user.role not in ("host", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized role",
        )
    return user


def require_host_or_admin(user: User = Depends(get_current_user)) -> User:
    if user.role not in ("host", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Host or Super Admin role required",
        )
    return user


def require_super_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin role required",
        )
    return user


def get_current_guest_participant(
    x_guest_token: Optional[str] = Header(default=None, alias="X-Guest-Token"),
    guest_cookie: Optional[str] = Cookie(default=None, alias="zrx_guest_token"),
    db: Session = Depends(get_db),
) -> GameParticipant:
    raw_token = x_guest_token or guest_cookie
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Guest token required",
        )
    token_hash = hash_token(raw_token)
    participant = db.scalar(
        select(GameParticipant).where(GameParticipant.guest_token_hash == token_hash)
    )
    if not participant or participant.is_removed:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or removed guest session",
        )
    room = db.scalar(select(GameRoom).where(GameRoom.id == participant.room_id))
    if not room or room.status == "EXPIRED":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Room has expired",
        )
    return participant
