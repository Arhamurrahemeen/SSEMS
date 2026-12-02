from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import text
from sqlalchemy.orm import Session
import jwt

from app.core.database import get_db
from app.core.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)

ROLE_PRIORITY = {
    "Admin": 0,
    "President": 1,
    "Event Team": 2,
    "Student": 3,
}


def get_user_access_context(db: Session, user_id: int) -> dict:
    role_rows = db.execute(
        text("""
            SELECT r.role_name, ura.society_id, s.society_name
            FROM user_role_assignments ura
            JOIN roles r ON r.role_id = ura.role_id
            LEFT JOIN societies s ON s.society_id = ura.society_id
            WHERE ura.user_id = :user_id
        """),
        {"user_id": user_id},
    ).mappings().all()

    perm_rows = db.execute(
        text("""
            SELECT DISTINCT p.permission_code
            FROM user_role_assignments ura
            JOIN role_permissions rp ON rp.role_id = ura.role_id
            JOIN permissions p ON p.permission_id = rp.permission_id
            WHERE ura.user_id = :user_id
            ORDER BY p.permission_code
        """),
        {"user_id": user_id},
    ).scalars().all()

    roles = [dict(r) for r in role_rows]
    is_admin = any(r["role_name"] == "Admin" and r["society_id"] is None for r in roles)
    president_society_ids = sorted({
        r["society_id"] for r in roles
        if r["role_name"] == "President" and r["society_id"] is not None
    })
    event_team_society_ids = sorted({
        r["society_id"] for r in roles
        if r["role_name"] == "Event Team" and r["society_id"] is not None
    })

    primary_role = "Student"
    if roles:
        primary_role = min(
            (r["role_name"] for r in roles),
            key=lambda name: ROLE_PRIORITY.get(name, 99),
        )

    return {
        "is_admin": is_admin,
        "primary_role": primary_role,
        "roles": roles,
        "president_society_ids": president_society_ids,
        "event_team_society_ids": event_team_society_ids,
        "permissions": list(perm_rows),
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub"))
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired access token")

    user = db.execute(
        text("""
            SELECT user_id, full_name, email, phone, account_status
            FROM users
            WHERE user_id = :user_id
        """),
        {"user_id": user_id},
    ).mappings().first()

    if not user or user["account_status"] != "VERIFIED":
        raise HTTPException(status_code=403, detail="Account is not authorized")

    access = get_user_access_context(db, user_id)
    return {**dict(user), **access}


def has_permission(
    db: Session,
    user_id: int,
    permission_code: str,
    society_id: int | None = None,
) -> bool:
    if society_id is None:
        row = db.execute(
            text("""
                SELECT 1
                FROM user_role_assignments ura
                JOIN role_permissions rp ON rp.role_id = ura.role_id
                JOIN permissions p ON p.permission_id = rp.permission_id
                WHERE ura.user_id = :user_id
                  AND p.permission_code = :permission_code
                LIMIT 1
            """),
            {"user_id": user_id, "permission_code": permission_code},
        ).first()
    else:
        row = db.execute(
            text("""
                SELECT 1
                FROM user_role_assignments ura
                JOIN roles r ON r.role_id = ura.role_id
                JOIN role_permissions rp ON rp.role_id = ura.role_id
                JOIN permissions p ON p.permission_id = rp.permission_id
                WHERE ura.user_id = :user_id
                  AND p.permission_code = :permission_code
                  AND (
                      (r.role_name = 'Admin' AND ura.society_id IS NULL)
                      OR ura.society_id = :society_id
                  )
                LIMIT 1
            """),
            {
                "user_id": user_id,
                "permission_code": permission_code,
                "society_id": society_id,
            },
        ).first()
    return row is not None


def require_permission(permission_code: str):
    def permission_checker(
        current_user: dict = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):
        if current_user.get("is_admin"):
            return current_user
        if not has_permission(db, current_user["user_id"], permission_code):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission required: {permission_code}",
            )
        return current_user

    return permission_checker


def require_admin(current_user: dict = Depends(get_current_user)):
    if not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


def require_society_permission(
    db: Session,
    current_user: dict,
    permission_code: str,
    society_id: int,
):
    if current_user.get("is_admin"):
        return
    if has_permission(db, current_user["user_id"], permission_code, society_id=society_id):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Permission required for this society: {permission_code}",
    )


def is_assigned_to_event(db: Session, user_id: int, event_id: int) -> bool:
    row = db.execute(
        text("""
            SELECT 1
            FROM event_team_assignments
            WHERE event_id = :event_id
              AND user_id = :user_id
            LIMIT 1
        """),
        {"event_id": event_id, "user_id": user_id},
    ).first()
    return row is not None


def get_event_for_access(db: Session, event_id: int) -> dict:
    event = db.execute(
        text("SELECT event_id, society_id, status, title FROM events WHERE event_id = :id"),
        {"id": event_id},
    ).mappings().first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return dict(event)


def require_event_permission(
    db: Session,
    current_user: dict,
    event_id: int,
    permission_code: str,
    allow_assigned_event_team: bool = True,
) -> dict:
    event = get_event_for_access(db, event_id)
    if current_user.get("is_admin"):
        return event

    society_id = event["society_id"]
    if society_id in current_user.get("president_society_ids", []):
        if has_permission(db, current_user["user_id"], permission_code, society_id=society_id):
            return event

    if (
        allow_assigned_event_team
        and society_id in current_user.get("event_team_society_ids", [])
        and has_permission(db, current_user["user_id"], permission_code, society_id=society_id)
        and is_assigned_to_event(db, current_user["user_id"], event_id)
    ):
        return event

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"You do not have {permission_code} access for this event",
    )
