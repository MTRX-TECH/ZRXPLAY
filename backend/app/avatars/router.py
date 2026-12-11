from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.avatars.service import (
    get_or_create_player_avatar,
    randomize_avatar_configuration,
)
from app.avatars.validator import (
    sanitize_or_fallback_config,
    validate_avatar_configuration,
)
from app.database.models import (
    AvatarAsset,
    AvatarCollection,
    AvatarPreset,
    AvatarUnlock,
    GameParticipant,
    GameRoom,
)
from app.database.session import get_db
from app.game_engine.core.leaderboard_service import build_host_leaderboard
from app.security.dependencies import get_current_guest_participant
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/avatars", tags=["Avatar Studio"])


class AvatarConfigPutIn(BaseModel):
    configuration: dict[str, Any]
    confirmed: bool = True
    schema_version: int = Field(default=1, ge=1, le=1)


@router.get("/assets")
def list_enabled_assets(
    category: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(AvatarAsset).where(AvatarAsset.enabled.is_(True))
    if category:
        stmt = stmt.where(AvatarAsset.category == category)
    stmt = stmt.order_by(AvatarAsset.layer, AvatarAsset.asset_id)
    assets = db.scalars(stmt).all()
    return [
        {
            "id": str(a.id),
            "asset_id": a.asset_id,
            "category": a.category,
            "display_name": a.display_name,
            "layer": a.layer,
            "source_location": a.source_location,
            "svg_content": a.svg_content,
            "rarity": a.rarity,
            "collection_id": a.collection_id,
            "version": a.version,
        }
        for a in assets
    ]


@router.get("/presets")
def list_enabled_presets(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    presets = db.scalars(
        select(AvatarPreset).where(AvatarPreset.enabled.is_(True)).order_by(AvatarPreset.preset_id)
    ).all()
    return [
        {
            "id": str(p.id),
            "preset_id": p.preset_id,
            "display_name": p.display_name,
            "configuration": sanitize_or_fallback_config(db, p.configuration),
        }
        for p in presets
    ]


@router.get("/collections")
def list_collections(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    cols = db.scalars(
        select(AvatarCollection).where(AvatarCollection.enabled.is_(True))
    ).all()
    return [
        {
            "id": str(c.id),
            "collection_id": c.collection_id,
            "display_name": c.display_name,
            "description": c.description,
        }
        for c in cols
    ]


@router.get("/collections/{collection_id}")
def get_collection_detail(collection_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    col = db.scalar(
        select(AvatarCollection).where(
            AvatarCollection.collection_id == collection_id,
            AvatarCollection.enabled.is_(True),
        )
    )
    if not col:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collection not found")
    assets = db.scalars(
        select(AvatarAsset).where(
            AvatarAsset.collection_id == collection_id,
            AvatarAsset.enabled.is_(True),
        )
    ).all()
    return {
        "collection_id": col.collection_id,
        "display_name": col.display_name,
        "description": col.description,
        "assets": [
            {
                "asset_id": a.asset_id,
                "category": a.category,
                "display_name": a.display_name,
                "rarity": a.rarity,
            }
            for a in assets
        ],
    }


@router.get("/configuration")
def get_my_avatar_configuration(
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    avatar = get_or_create_player_avatar(
        db, participant_id=participant.id, room_id=participant.room_id
    )
    return {
        "participant_id": str(participant.id),
        "configuration": sanitize_or_fallback_config(db, avatar.configuration),
        "confirmed": avatar.confirmed,
        "schema_version": avatar.schema_version,
    }


@router.put("/configuration")
async def update_my_avatar_configuration(
    payload: AvatarConfigPutIn,
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    validated = validate_avatar_configuration(
        db, payload.configuration, participant_id=participant.id
    )
    avatar = get_or_create_player_avatar(
        db, participant_id=participant.id, room_id=participant.room_id
    )
    avatar.configuration = validated
    avatar.confirmed = payload.confirmed
    avatar.schema_version = payload.schema_version
    db.commit()
    db.refresh(avatar)

    room_key = str(participant.room_id)
    await ws_manager.broadcast_host(
        room_key,
        "avatar:updated",
        {
            "participant_id": str(participant.id),
            "display_name": participant.display_name,
            "avatar": validated,
            "confirmed": avatar.confirmed,
        },
    )
    room = db.scalar(select(GameRoom).where(GameRoom.id == participant.room_id))
    if room:
        await ws_manager.broadcast_host(
            room_key,
            "leaderboard.updated",
            {"leaderboard": build_host_leaderboard(db, room)},
        )

    return {
        "participant_id": str(participant.id),
        "configuration": validated,
        "confirmed": avatar.confirmed,
        "schema_version": avatar.schema_version,
    }


@router.post("/randomize")
def randomize_my_avatar(
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    config = randomize_avatar_configuration(db, participant_id=participant.id)
    return {"configuration": config}


@router.get("/unlocks")
def list_my_unlocks(
    participant: GameParticipant = Depends(get_current_guest_participant),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    unlocks = db.scalars(
        select(AvatarUnlock).where(AvatarUnlock.participant_id == participant.id)
    ).all()
    return [
        {
            "asset_id": u.asset_id,
            "unlock_source": u.unlock_source,
            "unlocked_at": u.created_at.isoformat(),
        }
        for u in unlocks
    ]
