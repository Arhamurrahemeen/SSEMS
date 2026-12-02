from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    require_society_permission,
)
from app.services.common import create_notification, get_client_ip, log_audit

router = APIRouter(prefix="/members", tags=["Members"])


class MembershipStatusUpdate(BaseModel):
    membership_status: Literal["APPROVED", "REJECTED", "LEFT"]


class MemberRoleUpdate(BaseModel):
    role_name: Literal["President", "Event Team"]


class SocietyApplyRequest(BaseModel):
    society_id: int


def get_membership(db: Session, membership_id: int):
    membership = db.execute(
        text("""
            SELECT
                sm.membership_id,
                sm.society_id,
                sm.user_id,
                sm.membership_status,
                sm.joined_at,
                sm.approved_by
            FROM society_memberships sm
            WHERE sm.membership_id = :membership_id
        """),
        {"membership_id": membership_id},
    ).mappings().first()

    if not membership:
        raise HTTPException(status_code=404, detail="Membership not found")

    return dict(membership)


@router.get("/my")
def get_my_memberships(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        text("""
            SELECT
                sm.membership_id,
                sm.society_id,
                s.society_name,
                s.status AS society_status,
                sm.membership_status,
                sm.joined_at,
                (
                    SELECT GROUP_CONCAT(DISTINCT r.role_name SEPARATOR ', ')
                    FROM user_role_assignments ura
                    JOIN roles r ON r.role_id = ura.role_id
                    WHERE ura.user_id = sm.user_id
                      AND ura.society_id = sm.society_id
                ) AS society_roles
            FROM society_memberships sm
            JOIN societies s ON s.society_id = sm.society_id
            WHERE sm.user_id = :user_id
            ORDER BY sm.joined_at DESC
        """),
        {"user_id": current_user["user_id"]},
    ).mappings().all()

    return {
        "total": len(rows),
        "memberships": [dict(r) for r in rows],
    }


@router.post("/apply", status_code=201)
def apply_to_society(
    payload: SocietyApplyRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    society = db.execute(
        text("SELECT society_id, society_name FROM societies WHERE society_id = :id AND status = 'ACTIVE'"),
        {"id": payload.society_id},
    ).mappings().first()

    if not society:
        raise HTTPException(status_code=404, detail="Active society not found")

    existing = db.execute(
        text("""
            SELECT membership_id, membership_status
            FROM society_memberships
            WHERE society_id = :society_id AND user_id = :user_id
        """),
        {"society_id": payload.society_id, "user_id": current_user["user_id"]},
    ).mappings().first()

    if existing:
        if existing["membership_status"] in ("PENDING", "APPROVED"):
            raise HTTPException(
                status_code=409,
                detail=f"You already have a {existing['membership_status'].lower()} membership in this society",
            )
        db.execute(
            text("""
                UPDATE society_memberships
                SET membership_status = 'PENDING',
                    joined_at = CURRENT_TIMESTAMP,
                    approved_by = NULL
                WHERE membership_id = :id
            """),
            {"id": existing["membership_id"]},
        )
        membership_id = existing["membership_id"]
    else:
        res = db.execute(
            text("""
                INSERT INTO society_memberships (society_id, user_id, membership_status)
                VALUES (:society_id, :user_id, 'PENDING')
            """),
            {"society_id": payload.society_id, "user_id": current_user["user_id"]},
        )
        membership_id = res.lastrowid

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="MEMBERSHIP_APPLIED",
        entity_name="society_memberships",
        entity_id=membership_id,
        new_values={"society_id": payload.society_id},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": f"Membership application submitted for {society['society_name']}",
        "membership_id": membership_id,
        "membership_status": "PENDING",
    }


@router.patch("/{membership_id}/leave")
def leave_society(
    membership_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    membership = get_membership(db, membership_id)
    if membership["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="You can only leave your own membership")

    if membership["membership_status"] not in ("PENDING", "APPROVED"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot leave a membership with status {membership['membership_status']}",
        )

    db.execute(
        text("""
            UPDATE society_memberships
            SET membership_status = 'LEFT'
            WHERE membership_id = :id
        """),
        {"id": membership_id},
    )

    db.execute(
        text("""
            DELETE FROM user_role_assignments
            WHERE user_id = :user_id AND society_id = :society_id
        """),
        {"user_id": current_user["user_id"], "society_id": membership["society_id"]},
    )

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="MEMBERSHIP_LEFT",
        entity_name="society_memberships",
        entity_id=membership_id,
        old_values={"membership_status": membership["membership_status"]},
        new_values={"membership_status": "LEFT"},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {"message": "Left society successfully", "membership_id": membership_id}


@router.get("")
def get_members(
    society_id: int = Query(..., gt=0),
    search: str = Query(default="", max_length=120),
    status: str = Query(default=""),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    require_society_permission(db, current_user, "MEMBERSHIP_MANAGE", society_id)

    society = db.execute(
        text("SELECT society_id, society_name FROM societies WHERE society_id = :society_id"),
        {"society_id": society_id},
    ).mappings().first()

    if not society:
        raise HTTPException(status_code=404, detail="Society not found")

    if status and status not in ["PENDING", "APPROVED", "REJECTED", "LEFT"]:
        raise HTTPException(status_code=400, detail="Invalid membership status")

    members = db.execute(
        text("""
            SELECT
                sm.membership_id,
                sm.society_id,
                sm.user_id,
                sm.membership_status,
                sm.joined_at,
                sm.approved_by,
                u.full_name,
                u.email,
                u.phone,
                u.account_status,
                sp.roll_number,
                sp.department,
                sp.program,
                sp.semester,
                sp.batch_year,
                (
                    SELECT GROUP_CONCAT(DISTINCT r.role_name SEPARATOR ', ')
                    FROM user_role_assignments ura
                    JOIN roles r ON r.role_id = ura.role_id
                    WHERE ura.user_id = sm.user_id
                      AND ura.society_id = sm.society_id
                ) AS society_roles
            FROM society_memberships sm
            JOIN users u ON u.user_id = sm.user_id
            LEFT JOIN student_profiles sp ON sp.user_id = u.user_id
            WHERE sm.society_id = :society_id
              AND (
                  :search = ''
                  OR u.full_name LIKE :search_pattern
                  OR u.email LIKE :search_pattern
                  OR sp.roll_number LIKE :search_pattern
              )
              AND (
                  :status = ''
                  OR sm.membership_status = :status
              )
            ORDER BY sm.joined_at DESC
        """),
        {
            "society_id": society_id,
            "search": search,
            "search_pattern": f"%{search}%",
            "status": status,
        },
    ).mappings().all()

    return {
        "society": dict(society),
        "total": len(members),
        "members": [dict(member) for member in members],
    }


@router.get("/{membership_id}")
def get_member_details(
    membership_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    membership = get_membership(db, membership_id)
    require_society_permission(db, current_user, "MEMBERSHIP_MANAGE", membership["society_id"])

    details = db.execute(
        text("""
            SELECT
                sm.membership_id,
                sm.society_id,
                s.society_name,
                sm.user_id,
                sm.membership_status,
                sm.joined_at,
                sm.approved_by,
                u.full_name,
                u.email,
                u.phone,
                u.account_status,
                sp.roll_number,
                sp.department,
                sp.program,
                sp.semester,
                sp.batch_year,
                (
                    SELECT GROUP_CONCAT(DISTINCT r.role_name SEPARATOR ', ')
                    FROM user_role_assignments ura
                    JOIN roles r ON r.role_id = ura.role_id
                    WHERE ura.user_id = sm.user_id
                      AND ura.society_id = sm.society_id
                ) AS society_roles
            FROM society_memberships sm
            JOIN societies s ON s.society_id = sm.society_id
            JOIN users u ON u.user_id = sm.user_id
            LEFT JOIN student_profiles sp ON sp.user_id = u.user_id
            WHERE sm.membership_id = :membership_id
        """),
        {"membership_id": membership_id},
    ).mappings().first()

    return dict(details)


@router.patch("/{membership_id}/status")
def update_membership_status(
    membership_id: int,
    payload: MembershipStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    membership = get_membership(db, membership_id)
    require_society_permission(db, current_user, "MEMBERSHIP_MANAGE", membership["society_id"])

    if membership["membership_status"] == "LEFT":
        raise HTTPException(status_code=400, detail="A left membership cannot be updated")

    if payload.membership_status == "APPROVED":
        account = db.execute(
            text("SELECT account_status FROM users WHERE user_id = :user_id"),
            {"user_id": membership["user_id"]},
        ).scalar()

        if account != "VERIFIED":
            raise HTTPException(status_code=400, detail="Only verified accounts can be approved")

    db.execute(
        text("""
            UPDATE society_memberships
            SET membership_status = :membership_status,
                approved_by = :approved_by
            WHERE membership_id = :membership_id
        """),
        {
            "membership_status": payload.membership_status,
            "approved_by": current_user["user_id"] if payload.membership_status == "APPROVED" else None,
            "membership_id": membership_id,
        },
    )

    if payload.membership_status in ("REJECTED", "LEFT"):
        db.execute(
            text("""
                DELETE FROM user_role_assignments
                WHERE user_id = :user_id AND society_id = :society_id
            """),
            {"user_id": membership["user_id"], "society_id": membership["society_id"]},
        )

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="MEMBERSHIP_STATUS_UPDATED",
        entity_name="society_memberships",
        entity_id=membership_id,
        old_values={"membership_status": membership["membership_status"]},
        new_values={"membership_status": payload.membership_status},
        ip_address=get_client_ip(request),
    )

    create_notification(
        db,
        user_id=membership["user_id"],
        title="Society Membership Update",
        message=f"Your society membership status is now {payload.membership_status}.",
        notification_type="MEMBERSHIP",
    )

    db.commit()

    return {
        "message": f"Membership {payload.membership_status.lower()} successfully",
        "membership_id": membership_id,
        "membership_status": payload.membership_status,
    }


@router.patch("/{membership_id}/role")
def assign_member_role(
    membership_id: int,
    payload: MemberRoleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    membership = get_membership(db, membership_id)
    society_id = membership["society_id"]

    is_admin = current_user.get("is_admin", False)
    is_president = society_id in current_user.get("president_society_ids", [])

    if not is_admin and not is_president:
        raise HTTPException(status_code=403, detail="You cannot assign roles in this society")

    if is_president and not is_admin and payload.role_name != "Event Team":
        raise HTTPException(status_code=403, detail="Presidents can only assign the Event Team role")

    if membership["membership_status"] != "APPROVED":
        raise HTTPException(status_code=400, detail="Only approved members can receive society roles")

    role_id = db.execute(
        text("SELECT role_id FROM roles WHERE role_name = :role_name"),
        {"role_name": payload.role_name},
    ).scalar()

    if role_id is None:
        raise HTTPException(status_code=404, detail="Role not found")

    existing = db.execute(
        text("""
            SELECT assignment_id
            FROM user_role_assignments
            WHERE user_id = :user_id
              AND role_id = :role_id
              AND society_id = :society_id
            LIMIT 1
        """),
        {"user_id": membership["user_id"], "role_id": role_id, "society_id": society_id},
    ).first()

    if existing:
        raise HTTPException(status_code=409, detail="This role is already assigned to the member")

    db.execute(
        text("""
            INSERT INTO user_role_assignments (user_id, role_id, society_id, assigned_by)
            VALUES (:user_id, :role_id, :society_id, :assigned_by)
        """),
        {
            "user_id": membership["user_id"],
            "role_id": role_id,
            "society_id": society_id,
            "assigned_by": current_user["user_id"],
        },
    )

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="SOCIETY_ROLE_ASSIGNED",
        entity_name="user_role_assignments",
        entity_id=membership["user_id"],
        new_values={"society_id": society_id, "role_name": payload.role_name},
        ip_address=get_client_ip(request),
    )

    create_notification(
        db,
        user_id=membership["user_id"],
        title="Society Role Assigned",
        message=f"You have been assigned the {payload.role_name} role.",
        notification_type="ROLE",
    )

    db.commit()

    return {
        "message": f"{payload.role_name} role assigned successfully",
        "user_id": membership["user_id"],
        "society_id": society_id,
        "role": payload.role_name,
    }


@router.delete("/{membership_id}/role")
def revoke_member_role(
    membership_id: int,
    role_name: Literal["President", "Event Team"] = Query(...),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    membership = get_membership(db, membership_id)
    society_id = membership["society_id"]

    is_admin = current_user.get("is_admin", False)
    is_president = society_id in current_user.get("president_society_ids", [])

    if not is_admin and not is_president:
        raise HTTPException(status_code=403, detail="You cannot revoke roles in this society")

    if is_president and not is_admin and role_name != "Event Team":
        raise HTTPException(status_code=403, detail="Presidents can only revoke the Event Team role")

    role_id = db.execute(
        text("SELECT role_id FROM roles WHERE role_name = :role_name"),
        {"role_name": role_name},
    ).scalar()

    res = db.execute(
        text("""
            DELETE FROM user_role_assignments
            WHERE user_id = :user_id
              AND role_id = :role_id
              AND society_id = :society_id
        """),
        {"user_id": membership["user_id"], "role_id": role_id, "society_id": society_id},
    )

    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Role assignment not found for this member")

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="SOCIETY_ROLE_REVOKED",
        entity_name="user_role_assignments",
        entity_id=membership["user_id"],
        old_values={"society_id": society_id, "role_name": role_name},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {"message": f"{role_name} role revoked successfully"}
