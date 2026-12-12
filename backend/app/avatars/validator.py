import time
import uuid
from threading import Lock
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.avatars.catalog import DEFAULT_AVATAR_CONFIG, REQUIRED_CATEGORIES
from app.database.models import AvatarAsset, AvatarUnlock

FREE_RARITIES = {"common", "uncommon"}

_CACHE_LOCK = Lock()
_CACHE_TTL_SECONDS = 30.0
_CACHE_EXPIRES_AT = 0.0
_CACHED_ASSETS: dict[str, dict[str, Any]] = {}


def invalidate_avatar_cache() -> None:
    global _CACHE_EXPIRES_AT
    with _CACHE_LOCK:
        _CACHE_EXPIRES_AT = 0.0


def _get_asset_catalog_map(db: Session) -> dict[str, dict[str, Any]]:
    global _CACHE_EXPIRES_AT, _CACHED_ASSETS
    now = time.monotonic()
    with _CACHE_LOCK:
        if now < _CACHE_EXPIRES_AT and _CACHED_ASSETS:
            return _CACHED_ASSETS

    rows = db.scalars(select(AvatarAsset)).all()
    mapping = {
        a.asset_id: {
            "asset_id": a.asset_id,
            "category": a.category,
            "display_name": a.display_name,
            "rarity": a.rarity,
            "enabled": a.enabled,
        }
        for a in rows
    }
    with _CACHE_LOCK:
        _CACHED_ASSETS = mapping
        _CACHE_EXPIRES_AT = now + _CACHE_TTL_SECONDS
    return mapping


def validate_avatar_configuration(
    db: Session,
    config: dict[str, Any],
    *,
    participant_id: uuid.UUID | None = None,
) -> dict[str, str]:
    """Validate an avatar configuration against cached DB assets and player unlocks."""
    if not isinstance(config, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Avatar configuration must be an object"
        )

    if len(config) > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Avatar configuration exceeds maximum allowed keys",
        )

    asset_map = _get_asset_catalog_map(db)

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
        if asset["category"] != category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Asset '{asset_id}' does not belong to category '{category}'",
            )
        if not asset["enabled"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Avatar asset '{asset_id}' is currently disabled",
            )
        if asset["rarity"] not in FREE_RARITIES and asset_id not in unlocked_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Avatar asset '{asset['display_name']}' ({asset['rarity']}) is locked",
            )
        validated[category] = asset_id

    return validated


def sanitize_or_fallback_config(db: Session, config: dict[str, Any] | None) -> dict[str, str]:
    """Return a safe avatar configuration using cached catalog, falling back to defaults."""
    if not isinstance(config, dict):
        return dict(DEFAULT_AVATAR_CONFIG)

    asset_map = _get_asset_catalog_map(db)

    safe: dict[str, str] = {}
    for cat in REQUIRED_CATEGORIES:
        val = config.get(cat)
        asset = asset_map.get(val) if isinstance(val, str) else None
        if asset and asset["enabled"] and asset["category"] == cat:
            safe[cat] = val  # type: ignore[assignment]
        else:
            safe[cat] = DEFAULT_AVATAR_CONFIG[cat]
    return safe
