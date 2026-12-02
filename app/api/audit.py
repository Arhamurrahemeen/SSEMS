from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_admin

router = APIRouter(prefix="/audit", tags=["Audit Logs"])


@router.get("")
def list_audit_logs(
    entity_name: Optional[str] = Query(default=None),
    action: Optional[str] = Query(default=None),
    user_id: Optional[int] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        text("""
            SELECT
                al.audit_id,
                al.user_id,
                u.full_name AS actor_name,
                u.email AS actor_email,
                al.action,
                al.entity_name,
                al.entity_id,
                al.old_values,
                al.new_values,
                al.ip_address,
                al.created_at
            FROM audit_logs al
            LEFT JOIN users u ON u.user_id = al.user_id
            WHERE (:entity_name IS NULL OR al.entity_name = :entity_name)
              AND (:action IS NULL OR al.action = :action)
              AND (:user_id IS NULL OR al.user_id = :user_id)
            ORDER BY al.created_at DESC, al.audit_id DESC
            LIMIT :limit
        """),
        {
            "entity_name": entity_name,
            "action": action,
            "user_id": user_id,
            "limit": limit,
        },
    ).mappings().all()

    return {"total": len(rows), "logs": [dict(r) for r in rows]}
