"""Audit helper. Call inside the same database transaction as the operation."""
import json
from app.models.audit_log import AuditLog


def record_audit(db, actor_id: str | None, action: str, entity_type: str, entity_id: str, details: dict | None = None) -> None:
    db.add(AuditLog(
        actor_user_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details_json=json.dumps(details or {}, sort_keys=True, default=str),
    ))
