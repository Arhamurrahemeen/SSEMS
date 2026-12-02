from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.services.common import create_notification, get_client_ip, log_audit

router = APIRouter(prefix="/admin", tags=["Admin"])


class UserStatusUpdate(BaseModel):
    account_status: Literal["VERIFIED", "REJECTED", "SUSPENDED"]


class GlobalRoleAssign(BaseModel):
    role_name: Literal["Admin", "Student"]


@router.get("/users/pending")
def get_pending_users(
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = db.execute(
        text("""
            SELECT u.user_id, u.full_name, u.email, u.phone,
                   u.created_at, sp.roll_number, sp.department,
                   sp.program, sp.semester, sp.batch_year
            FROM users u
            LEFT JOIN student_profiles sp ON sp.user_id = u.user_id
            WHERE u.account_status = 'PENDING'
            ORDER BY u.created_at ASC
        """)
    ).mappings().all()

    return {"total": len(users), "users": [dict(u) for u in users]}


@router.get("/users")
def list_users(
    search: str = Query(default="", max_length=120),
    status: str = Query(default=""),
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if status and status not in ("PENDING", "VERIFIED", "REJECTED", "SUSPENDED"):
        raise HTTPException(status_code=400, detail="Invalid account status filter")

    users = db.execute(
        text("""
            SELECT
                u.user_id,
                u.full_name,
                u.email,
                u.phone,
                u.account_status,
                u.created_at,
                sp.roll_number,
                sp.department,
                sp.program,
                sp.semester,
                (
                    SELECT GROUP_CONCAT(DISTINCT r.role_name ORDER BY r.role_id SEPARATOR ', ')
                    FROM user_role_assignments ura
                    JOIN roles r ON r.role_id = ura.role_id
                    WHERE ura.user_id = u.user_id
                ) AS roles
            FROM users u
            LEFT JOIN student_profiles sp ON sp.user_id = u.user_id
            WHERE (:status = '' OR u.account_status = :status)
              AND (
                  :search = ''
                  OR u.full_name LIKE :search_pattern
                  OR u.email LIKE :search_pattern
                  OR sp.roll_number LIKE :search_pattern
              )
            ORDER BY u.created_at DESC
        """),
        {
            "status": status,
            "search": search.strip(),
            "search_pattern": f"%{search.strip()}%",
        },
    ).mappings().all()

    return {"total": len(users), "users": [dict(u) for u in users]}


def update_student_status(
    user_id: int,
    new_status: str,
    admin: dict,
    db: Session,
    request: Request | None = None,
):
    existing = db.execute(
        text("SELECT user_id, account_status, full_name FROM users WHERE user_id = :id"),
        {"id": user_id},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    if existing["account_status"] != "PENDING":
        raise HTTPException(
            status_code=409,
            detail=f"User account is already {existing['account_status']}",
        )

    db.execute(
        text("""
            UPDATE users
            SET account_status = :new_status
            WHERE user_id = :user_id
              AND account_status = 'PENDING'
        """),
        {"new_status": new_status, "user_id": user_id},
    )

    log_audit(
        db,
        user_id=admin["user_id"],
        action=f"USER_{new_status}",
        entity_name="users",
        entity_id=user_id,
        old_values={"account_status": existing["account_status"]},
        new_values={"account_status": new_status},
        ip_address=get_client_ip(request),
    )

    if new_status == "VERIFIED":
        create_notification(
            db,
            user_id=user_id,
            title="Account Verified",
            message="Your SSEMS account has been verified. You can now browse societies and register for events.",
            notification_type="ACCOUNT",
        )

    db.commit()
    return {
        "message": f"Student {new_status.lower()} successfully",
        "user_id": user_id,
        "status": new_status,
    }


@router.patch("/users/{user_id}/verify")
def verify_student(
    user_id: int,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return update_student_status(user_id, "VERIFIED", admin, db, request)


@router.patch("/users/{user_id}/reject")
def reject_student(
    user_id: int,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return update_student_status(user_id, "REJECTED", admin, db, request)


@router.patch("/users/{user_id}/status")
def set_user_account_status(
    user_id: int,
    payload: UserStatusUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin["user_id"] and payload.account_status != "VERIFIED":
        raise HTTPException(status_code=400, detail="Cannot suspend or reject your own admin account")

    existing = db.execute(
        text("SELECT user_id, account_status FROM users WHERE user_id = :id"),
        {"id": user_id},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    db.execute(
        text("UPDATE users SET account_status = :status WHERE user_id = :id"),
        {"status": payload.account_status, "id": user_id},
    )

    log_audit(
        db,
        user_id=admin["user_id"],
        action="USER_STATUS_UPDATED",
        entity_name="users",
        entity_id=user_id,
        old_values={"account_status": existing["account_status"]},
        new_values={"account_status": payload.account_status},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": f"Account status updated to {payload.account_status}",
        "user_id": user_id,
        "account_status": payload.account_status,
    }


@router.post("/users/{user_id}/roles")
def assign_global_role(
    user_id: int,
    payload: GlobalRoleAssign,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.execute(
        text("SELECT user_id FROM users WHERE user_id = :id"),
        {"id": user_id},
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role_id = db.execute(
        text("SELECT role_id FROM roles WHERE role_name = :name"),
        {"name": payload.role_name},
    ).scalar()
    if role_id is None:
        raise HTTPException(status_code=404, detail="Role not found")

    exists = db.execute(
        text("""
            SELECT assignment_id
            FROM user_role_assignments
            WHERE user_id = :user_id AND role_id = :role_id AND society_id IS NULL
            LIMIT 1
        """),
        {"user_id": user_id, "role_id": role_id},
    ).first()

    if exists:
        raise HTTPException(status_code=409, detail=f"User already has {payload.role_name} role")

    try:
        db.execute(
            text("""
                INSERT INTO user_role_assignments (user_id, role_id, society_id, assigned_by)
                VALUES (:user_id, :role_id, NULL, :assigned_by)
            """),
            {"user_id": user_id, "role_id": role_id, "assigned_by": admin["user_id"]},
        )
        log_audit(
            db,
            user_id=admin["user_id"],
            action="GLOBAL_ROLE_ASSIGNED",
            entity_name="user_role_assignments",
            entity_id=user_id,
            new_values={"role_name": payload.role_name},
            ip_address=get_client_ip(request),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Role already assigned")

    return {"message": f"{payload.role_name} role assigned", "user_id": user_id}


@router.get("/dashboard")
def get_admin_dashboard(
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stats = db.execute(text("""
        SELECT
            (SELECT COUNT(*) FROM events) AS total_events,
            (SELECT COUNT(DISTINCT user_id)
             FROM society_memberships
             WHERE membership_status = 'APPROVED') AS total_members,
            (SELECT COUNT(*) FROM societies
             WHERE status = 'ACTIVE') AS active_societies,
            (SELECT COUNT(*) FROM event_registrations
             WHERE registration_status != 'CANCELLED') AS total_registrations,
            (SELECT COUNT(*) FROM users
             WHERE account_status = 'PENDING') AS pending_approvals
    """)).mappings().first()

    upcoming_events = db.execute(text("""
        SELECT
            e.event_id,
            e.title,
            e.start_datetime,
            e.status,
            s.society_name,
            v.venue_name,
            COUNT(er.registration_id) AS registered
        FROM events e
        LEFT JOIN societies s ON s.society_id = e.society_id
        LEFT JOIN venues v ON v.venue_id = e.venue_id
        LEFT JOIN event_registrations er
            ON er.event_id = e.event_id
            AND er.registration_status = 'REGISTERED'
        WHERE e.start_datetime >= NOW()
          AND e.status IN ('PUBLISHED', 'DRAFT')
        GROUP BY
            e.event_id, e.title, e.start_datetime,
            e.status, s.society_name, v.venue_name
        ORDER BY e.start_datetime ASC
        LIMIT 5
    """)).mappings().all()

    return {
        "stats": dict(stats),
        "upcoming_events": [dict(event) for event in upcoming_events],
    }
