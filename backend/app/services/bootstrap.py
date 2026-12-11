from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.database.models import PlatformSetting, User, UserProfile
from app.security.password import hash_password
from app.services.audit import record_audit_log


def bootstrap_super_admin(db: Session) -> User | None:
    """Create or verify the initial Super Admin account from environment settings."""
    settings = get_settings()
    if not settings.SUPER_ADMIN_PASSWORD:
        return None

    existing = db.scalar(select(User).where(User.email == settings.SUPER_ADMIN_EMAIL.lower()))
    if existing:
        return existing

    admin = User(
        email=settings.SUPER_ADMIN_EMAIL.lower(),
        password_hash=hash_password(settings.SUPER_ADMIN_PASSWORD),
        role="super_admin",
        status="active",
        email_verified=True,
    )
    db.add(admin)
    db.flush()

    profile = UserProfile(
        user_id=admin.id,
        display_name=settings.SUPER_ADMIN_NAME,
        organization="MTRX TECH",
    )
    db.add(profile)

    default_settings = [
        ("max_players_per_room", {"value": 100}, "Maximum allowed players per game room"),
        ("allow_host_registration", {"value": True}, "Whether public Host registration is open"),
        ("room_expiry_hours", {"value": 6}, "Hours before an inactive room expires"),
    ]
    for key, val, desc in default_settings:
        if not db.scalar(select(PlatformSetting).where(PlatformSetting.key == key)):
            db.add(PlatformSetting(key=key, value_json=val, description=desc))

    record_audit_log(
        db,
        action="system.bootstrap_super_admin",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="user",
        target_id=str(admin.id),
    )
    db.commit()
    return admin
