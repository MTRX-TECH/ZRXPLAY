import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.admin.schemas import ReportResolveRequest, SettingUpdateRequest, UserStatusUpdateRequest
from app.avatars.sanitizer import sanitize_and_validate_svg
from app.avatars.validator import invalidate_avatar_cache
from app.database.models import (
    AuditLog,
    AvatarAsset,
    AvatarPreset,
    ContentReport,
    GameParticipant,
    GameRoom,
    PlatformSetting,
    PlayerAvatar,
    Quiz,
    User,
)
from app.database.session import get_db
from app.security.dependencies import require_super_admin
from app.services.audit import record_audit_log
from app.services.metrics import metrics_collector

router = APIRouter(prefix="/admin", tags=["Super Admin"])


@router.get("/overview")
def get_admin_overview(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    total_hosts = db.scalar(select(func.count(User.id)).where(User.role == "host")) or 0
    suspended_accounts = (
        db.scalar(select(func.count(User.id)).where(User.status == "suspended")) or 0
    )
    active_rooms = (
        db.scalar(
            select(func.count(GameRoom.id)).where(
                GameRoom.status.in_(["WAITING", "STARTING", "ACTIVE", "PAUSED"])
            )
        )
        or 0
    )
    completed_sessions = (
        db.scalar(select(func.count(GameRoom.id)).where(GameRoom.status == "COMPLETED")) or 0
    )
    total_guest_participations = db.scalar(select(func.count(GameParticipant.id))) or 0
    total_quizzes = db.scalar(select(func.count(Quiz.id))) or 0
    published_quizzes = (
        db.scalar(select(func.count(Quiz.id)).where(Quiz.status == "published")) or 0
    )
    open_reports = (
        db.scalar(select(func.count(ContentReport.id)).where(ContentReport.status == "open")) or 0
    )
    return {
        "total_hosts": total_hosts,
        "suspended_accounts": suspended_accounts,
        "active_rooms": active_rooms,
        "completed_sessions": completed_sessions,
        "total_guest_participations": total_guest_participations,
        "total_quizzes": total_quizzes,
        "published_quizzes": published_quizzes,
        "open_reports": open_reports,
    }


@router.get("/users")
def list_users(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return [
        {
            "id": str(u.id),
            "email": u.email,
            "role": u.role,
            "status": u.status,
            "email_verified": u.email_verified,
            "display_name": u.profile.display_name if u.profile else u.email,
            "organization": u.profile.organization if u.profile else None,
            "created_at": u.created_at.isoformat(),
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: uuid.UUID,
    payload: UserStatusUpdateRequest,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    target = db.scalar(select(User).where(User.id == user_id))
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot suspend a Super Admin account",
        )
    target.status = payload.status
    record_audit_log(
        db,
        action=f"admin.user_status_{payload.status}",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="user",
        target_id=str(target.id),
    )
    db.commit()
    return {"id": str(target.id), "status": target.status}


@router.get("/rooms/active")
def list_active_rooms(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rooms = db.scalars(
        select(GameRoom)
        .where(GameRoom.status.in_(["WAITING", "STARTING", "ACTIVE", "PAUSED"]))
        .order_by(GameRoom.created_at.desc())
    ).all()
    return [
        {
            "id": str(r.id),
            "pin_code": r.pin_code,
            "archetype": r.archetype,
            "status": r.status,
            "host_id": str(r.host_id),
            "participant_count": len([p for p in r.participants if not p.is_removed]),
            "created_at": r.created_at.isoformat(),
        }
        for r in rooms
    ]


@router.get("/reports")
def list_reports(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    reports = db.scalars(select(ContentReport).order_by(ContentReport.created_at.desc())).all()
    return [
        {
            "id": str(r.id),
            "quiz_id": str(r.quiz_id) if r.quiz_id else None,
            "room_id": str(r.room_id) if r.room_id else None,
            "reason": r.reason,
            "details": r.details,
            "status": r.status,
            "resolution_notes": r.resolution_notes,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]


@router.patch("/reports/{report_id}")
def resolve_report(
    report_id: uuid.UUID,
    payload: ReportResolveRequest,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    report = db.scalar(select(ContentReport).where(ContentReport.id == report_id))
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    report.status = payload.status
    report.resolution_notes = payload.resolution_notes
    report.reviewed_by_id = admin.id
    record_audit_log(
        db,
        action="admin.report_updated",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="content_report",
        target_id=str(report.id),
        metadata={"status": payload.status},
    )
    db.commit()
    return {"id": str(report.id), "status": report.status}


@router.delete("/quizzes/{quiz_id}")
def admin_remove_quiz(
    quiz_id: uuid.UUID,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    quiz = db.scalar(select(Quiz).where(Quiz.id == quiz_id))
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    quiz.status = "archived"
    record_audit_log(
        db,
        action="admin.moderate_archive_quiz",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="quiz",
        target_id=str(quiz.id),
    )
    db.commit()
    return {"message": "Quiz archived by moderation"}


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 100,
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    logs = db.scalars(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 500))
    ).all()
    return [
        {
            "id": str(log.id),
            "actor_user_id": str(log.actor_user_id) if log.actor_user_id else None,
            "actor_role": log.actor_role,
            "action": log.action,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "ip_address": log.ip_address,
            "metadata": log.metadata_json,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/settings")
def get_platform_settings(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    items = db.scalars(select(PlatformSetting).order_by(PlatformSetting.key)).all()
    return [
        {
            "key": s.key,
            "value_json": s.value_json,
            "description": s.description,
            "updated_at": s.updated_at.isoformat(),
        }
        for s in items
    ]


@router.put("/settings/{key}")
def update_platform_setting(
    key: str,
    payload: SettingUpdateRequest,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    setting = db.scalar(select(PlatformSetting).where(PlatformSetting.key == key))
    if not setting:
        setting = PlatformSetting(
            key=key,
            value_json=payload.value_json,
            description=payload.description,
            updated_by_id=admin.id,
        )
        db.add(setting)
    else:
        setting.value_json = payload.value_json
        if payload.description is not None:
            setting.description = payload.description
        setting.updated_by_id = admin.id
    record_audit_log(
        db,
        action="admin.setting_updated",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="platform_setting",
        target_id=key,
    )
    db.commit()
    return {"key": setting.key, "value_json": setting.value_json}


@router.get("/system-health")
def get_system_health(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
        "redis": "disabled_fallback_active",
    }


@router.get("/performance-metrics")
def get_performance_metrics(
    _: User = Depends(require_super_admin),
) -> dict[str, Any]:
    return metrics_collector.snapshot()


@router.get("/avatars/assets")
def admin_list_avatar_assets(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    assets = db.scalars(
        select(AvatarAsset).order_by(AvatarAsset.category, AvatarAsset.asset_id)
    ).all()
    return [
        {
            "id": str(a.id),
            "asset_id": a.asset_id,
            "category": a.category,
            "display_name": a.display_name,
            "layer": a.layer,
            "rarity": a.rarity,
            "collection_id": a.collection_id,
            "enabled": a.enabled,
            "version": a.version,
        }
        for a in assets
    ]


@router.post("/avatars/assets", status_code=status.HTTP_201_CREATED)
def admin_upload_avatar_asset(
    payload: dict[str, Any],
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    asset_id = str(payload.get("asset_id", "")).strip()
    category = str(payload.get("category", "")).strip()
    display_name = str(payload.get("display_name", "")).strip()
    rarity = str(payload.get("rarity", "common")).strip()
    svg_raw = str(payload.get("svg_content", ""))
    if not asset_id or not category or not display_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="asset_id, category, and display_name are required",
        )
    if db.scalar(select(AvatarAsset).where(AvatarAsset.asset_id == asset_id)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="asset_id already exists")
    try:
        clean_svg = sanitize_and_validate_svg(svg_raw)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    asset = AvatarAsset(
        asset_id=asset_id,
        category=category,
        display_name=display_name,
        layer=int(payload.get("layer", 13)),
        source_location=f"uploaded://zrxplay/avatar/{asset_id}.svg",
        svg_content=clean_svg,
        rarity=rarity if rarity in ("common", "uncommon", "rare", "legendary") else "common",
        collection_id=payload.get("collection_id"),
        enabled=True,
        version=1,
    )
    db.add(asset)
    record_audit_log(
        db,
        action="admin.avatar_asset_uploaded",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="avatar_asset",
        target_id=asset_id,
    )
    db.commit()
    invalidate_avatar_cache()
    return {"asset_id": asset.asset_id, "category": asset.category, "enabled": asset.enabled}


@router.patch("/avatars/assets/{asset_id}")
def admin_update_avatar_asset(
    asset_id: str,
    payload: dict[str, Any],
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    asset = db.scalar(select(AvatarAsset).where(AvatarAsset.asset_id == asset_id))
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    if "enabled" in payload:
        asset.enabled = bool(payload["enabled"])
    if "rarity" in payload and payload["rarity"] in ("common", "uncommon", "rare", "legendary"):
        asset.rarity = payload["rarity"]
    if "display_name" in payload and str(payload["display_name"]).strip():
        asset.display_name = str(payload["display_name"]).strip()
    asset.version += 1
    record_audit_log(
        db,
        action="admin.avatar_asset_updated",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="avatar_asset",
        target_id=asset_id,
        metadata={"enabled": asset.enabled, "rarity": asset.rarity},
    )
    db.commit()
    invalidate_avatar_cache()
    return {
        "asset_id": asset.asset_id,
        "enabled": asset.enabled,
        "rarity": asset.rarity,
        "version": asset.version,
    }


@router.post("/avatars/presets", status_code=status.HTTP_201_CREATED)
def admin_create_avatar_preset(
    payload: dict[str, Any],
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    preset_id = str(payload.get("preset_id", "")).strip()
    display_name = str(payload.get("display_name", "")).strip()
    config = payload.get("configuration")
    if not preset_id or not display_name or not isinstance(config, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid preset payload")
    if db.scalar(select(AvatarPreset).where(AvatarPreset.preset_id == preset_id)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="preset_id already exists")
    preset = AvatarPreset(
        preset_id=preset_id,
        display_name=display_name,
        configuration=config,
        enabled=True,
    )
    db.add(preset)
    record_audit_log(
        db,
        action="admin.avatar_preset_created",
        actor_user_id=admin.id,
        actor_role="super_admin",
        target_type="avatar_preset",
        target_id=preset_id,
    )
    db.commit()
    return {"preset_id": preset.preset_id, "display_name": preset.display_name}


@router.get("/avatars/stats")
def admin_avatar_stats(
    _: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    total_assets = db.scalar(select(func.count(AvatarAsset.id))) or 0
    enabled_assets = (
        db.scalar(select(func.count(AvatarAsset.id)).where(AvatarAsset.enabled.is_(True))) or 0
    )
    total_presets = db.scalar(select(func.count(AvatarPreset.id))) or 0
    total_player_avatars = db.scalar(select(func.count(PlayerAvatar.id))) or 0
    return {
        "total_assets": total_assets,
        "enabled_assets": enabled_assets,
        "total_presets": total_presets,
        "total_player_avatars": total_player_avatars,
    }
