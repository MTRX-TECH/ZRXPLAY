import uuid
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.database.models import AuditLog


def record_audit_log(
    db: Session,
    *,
    action: str,
    actor_user_id: Optional[uuid.UUID] = None,
    actor_role: str = "system",
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        target_id=target_id,
        ip_address=ip_address,
        metadata_json=metadata or {},
    )
    db.add(entry)
    return entry
