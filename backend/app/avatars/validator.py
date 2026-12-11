import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.avatars.catalog import DEFAULT_AVATAR_CONFIG, REQUIRED_CATEGORIES
from app.database.models import AvatarAsset, AvatarUnlock

FREE_RARITIES = {"common", "uncommon"}


def validate_avatar_configuration(
    db: Session,
    config: dict[str, Any],
    *,
    participant_id: uuid.UUID | None = None,
) -> dict[str, str]:
    """Validate an avatar configuration against enabled DB assets and player unlocks."""
    if not isinstance(config, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Avatar configuration must be an object"
        )

    if len(config) > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Avatar configuration exceeds maximum allowed keys",
        )

    assets = db.scalars(select(AvatarAsset)).all()
    asset_map = {a.asset_id: a for a in assets}

    unlocked_ids: set[str] = set()
    if participant_id:
        unlocks = db.scalars(
            select(AvatarUnlock.asset_id).where(AvatarUnlock.participant_id == participant_id)
        ).all()
        unlocked_ids = set(unlocks)

    validated: dict[str, str] = {}
    for category in REQUIRED_CATEGORIES:
        asset_id = config.get(category)
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required avatar category '{category}'",
            )
        asset = asset_map.get(asset_id)
        if not asset:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown avatar asset '{asset_id}'",
            )
        if asset.category != category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Asset '{asset_id}' does not belong to category '{category}'",
            )
        if not asset.enabled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Avatar asset '{asset_id}' is currently disabled",
            )
        if asset.rarity not in FREE_RARITIES and asset_id not in unlocked_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Avatar asset '{asset.display_name}' ({asset.rarity}) is locked",
            )
        validated[category] = asset_id

    return validated


def sanitize_or_fallback_config(db: Session, config: dict[str, Any] | None) -> dict[str, str]:
    """Return a safe avatar configuration, falling back to defaults for any disabled/missing asset."""
    if not isinstance(config, dict):
        return dict(DEFAULT_AVATAR_CONFIG)

    assets = db.scalars(select(AvatarAsset).where(AvatarAsset.enabled.is_(True))).all()
    enabled_map = {a.asset_id: a for a in assets}

    safe: dict[str, str] = {}
    for cat in REQUIRED_CATEGORIES:
        val = config.get(cat)
        if isinstance(val, str) and val in enabled_map and enabled_map[val].category == cat:
            safe[cat] = val
        else:
            safe[cat] = DEFAULT_AVATAR_CONFIG[cat]
    return safe
