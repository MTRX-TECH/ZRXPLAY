import secrets
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.avatars.catalog import (
    DEFAULT_ASSETS,
    DEFAULT_AVATAR_CONFIG,
    DEFAULT_COLLECTIONS,
    DEFAULT_PRESETS,
    REQUIRED_CATEGORIES,
)
from app.avatars.validator import FREE_RARITIES
from app.database.models import (
    AvatarAsset,
    AvatarCollection,
    AvatarPreset,
    AvatarUnlock,
    PlayerAvatar,
)


def seed_avatar_catalog(db: Session) -> None:
    """Idempotently seed default ZRXPLAY Avatar Studio collections, assets, and presets."""
    existing_cols = {c.collection_id for c in db.scalars(select(AvatarCollection)).all()}
    for col in DEFAULT_COLLECTIONS:
        if col["collection_id"] not in existing_cols:
            db.add(AvatarCollection(**col))

    existing_assets = {a.asset_id for a in db.scalars(select(AvatarAsset)).all()}
    for item in DEFAULT_ASSETS:
        if item["asset_id"] not in existing_assets:
            db.add(
                AvatarAsset(
                    asset_id=item["asset_id"],
                    category=item["category"],
                    display_name=item["display_name"],
                    layer=item["layer"],
                    source_location=f"builtin://zrxplay/avatar/{item['category']}/{item['asset_id']}.svg",
                    rarity=item["rarity"],
                    collection_id=item.get("collection_id"),
                    enabled=True,
                    version=1,
                    compatibility_metadata={"schema_version": 1},
                )
            )

    existing_presets = {p.preset_id for p in db.scalars(select(AvatarPreset)).all()}
    for preset in DEFAULT_PRESETS:
        if preset["preset_id"] not in existing_presets:
            db.add(
                AvatarPreset(
                    preset_id=preset["preset_id"],
                    display_name=preset["display_name"],
                    configuration=preset["configuration"],
                    enabled=True,
                )
            )
    db.commit()


def get_or_create_player_avatar(
    db: Session,
    *,
    participant_id: uuid.UUID,
    room_id: uuid.UUID,
    initial_config: dict[str, Any] | None = None,
) -> PlayerAvatar:
    existing = db.scalar(
        select(PlayerAvatar).where(PlayerAvatar.participant_id == participant_id)
    )
    if existing:
        return existing

    row = PlayerAvatar(
        participant_id=participant_id,
        room_id=room_id,
        configuration=initial_config or dict(DEFAULT_AVATAR_CONFIG),
        confirmed=True,
        schema_version=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def randomize_avatar_configuration(
    db: Session, participant_id: uuid.UUID | None = None
) -> dict[str, str]:
    assets = db.scalars(select(AvatarAsset).where(AvatarAsset.enabled.is_(True))).all()
    unlocked: set[str] = set()
    if participant_id:
        unlocked = set(
            db.scalars(
                select(AvatarUnlock.asset_id).where(AvatarUnlock.participant_id == participant_id)
            ).all()
        )

    by_cat: dict[str, list[str]] = {c: [] for c in REQUIRED_CATEGORIES}
    for a in assets:
        if a.category in by_cat and (a.rarity in FREE_RARITIES or a.asset_id in unlocked):
            by_cat[a.category].append(a.asset_id)

    result: dict[str, str] = {}
    for cat in REQUIRED_CATEGORIES:
        choices = by_cat.get(cat, [])
        if choices:
            result[cat] = choices[secrets.randbelow(len(choices))]
        else:
            result[cat] = DEFAULT_AVATAR_CONFIG[cat]
    return result
