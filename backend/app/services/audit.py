from sqlalchemy.orm import Session

from app.models import AuditLog, User


def log_audit(
    db: Session,
    *,
    action: str,
    entity_type: str = "",
    entity_id: str = "",
    actor: User | None = None,
    company_id: str | None = None,
    branch_id: str | None = None,
    reason: str = "",
    ip_address: str = "",
    previous_value: dict | None = None,
    new_value: dict | None = None,
    details: dict | None = None,
) -> AuditLog:
    entry = AuditLog(
        company_id=company_id if company_id is not None else (actor.company_id if actor else None),
        branch_id=branch_id if branch_id is not None else (actor.branch_id if actor else None),
        actor_id=actor.id if actor else None,
        actor_email=actor.email if actor else "",
        actor_role=actor.role_name if actor else "",
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        reason=(reason or "")[:255],
        ip_address=(ip_address or "")[:64],
        previous_value=previous_value or {},
        new_value=new_value or {},
        details=details or {},
    )
    db.add(entry)
    return entry
