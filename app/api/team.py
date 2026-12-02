from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_event_for_access,
    require_event_permission,
    require_society_permission,
)
from app.services.common import create_notification, get_client_ip, log_audit

router = APIRouter(prefix="/event-team", tags=["Event Team Assignments"])


class AssignmentCreate(BaseModel):
    user_id: int
    task_title: str = Field(min_length=2, max_length=120)
    task_description: Optional[str] = Field(default=None, max_length=255)


class AssignmentStatusUpdate(BaseModel):
    assignment_status: Literal["ASSIGNED", "IN_PROGRESS", "COMPLETED"]


@router.get("/my")
def get_my_assignments(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        text("""
            SELECT
                eta.assignment_id,
                eta.event_id,
                e.title AS event_title,
                e.start_datetime,
                e.end_datetime,
                e.status AS event_status,
                s.society_name,
                eta.task_title,
                eta.task_description,
                eta.assignment_status,
                eta.assigned_at
            FROM event_team_assignments eta
            JOIN events e ON e.event_id = eta.event_id
            LEFT JOIN societies s ON s.society_id = e.society_id
            WHERE eta.user_id = :user_id
            ORDER BY eta.assigned_at DESC
        """),
        {"user_id": current_user["user_id"]},
    ).mappings().all()

    return {"total": len(rows), "assignments": [dict(r) for r in rows]}


@router.get("/events/{event_id}")
def get_event_assignments(
    event_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_event_permission(db, current_user, event_id, "EVENT_BROWSE")

    rows = db.execute(
        text("""
            SELECT
                eta.assignment_id,
                eta.event_id,
                eta.user_id,
                u.full_name,
                u.email,
                sp.roll_number,
                eta.task_title,
                eta.task_description,
                eta.assignment_status,
                eta.assigned_by,
                eta.assigned_at
            FROM event_team_assignments eta
            JOIN users u ON u.user_id = eta.user_id
            LEFT JOIN student_profiles sp ON sp.user_id = u.user_id
            WHERE eta.event_id = :event_id
            ORDER BY eta.assigned_at DESC
        """),
        {"event_id": event_id},
    ).mappings().all()

    return {"total": len(rows), "assignments": [dict(r) for r in rows]}


@router.post("/events/{event_id}", status_code=201)
def create_event_assignment(
    event_id: int,
    payload: AssignmentCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_for_access(db, event_id)
    require_society_permission(db, current_user, "EVENT_UPDATE", event["society_id"])

    # Target user must be an approved member or hold a role in this society
    eligible = db.execute(
        text("""
            SELECT 1
            FROM users u
            WHERE u.user_id = :user_id
              AND u.account_status = 'VERIFIED'
              AND (
                  EXISTS (
                      SELECT 1 FROM society_memberships sm
                      WHERE sm.user_id = u.user_id
                        AND sm.society_id = :society_id
                        AND sm.membership_status = 'APPROVED'
                  )
                  OR EXISTS (
                      SELECT 1 FROM user_role_assignments ura
                      WHERE ura.user_id = u.user_id
                        AND ura.society_id = :society_id
                  )
              )
            LIMIT 1
        """),
        {"user_id": payload.user_id, "society_id": event["society_id"]},
    ).first()
    if not eligible:
        raise HTTPException(
            status_code=400,
            detail="Target user must be a verified, approved member of the event's society",
        )

    try:
        res = db.execute(
            text("""
                INSERT INTO event_team_assignments
                    (event_id, user_id, task_title, task_description, assigned_by)
                VALUES
                    (:event_id, :user_id, :task_title, :task_description, :assigned_by)
            """),
            {
                "event_id": event_id,
                "user_id": payload.user_id,
                "task_title": payload.task_title.strip(),
                "task_description": payload.task_description,
                "assigned_by": current_user["user_id"],
            },
        )
        aid = res.lastrowid
        log_audit(
            db,
            user_id=current_user["user_id"],
            action="TEAM_TASK_ASSIGNED",
            entity_name="event_team_assignments",
            entity_id=aid,
            new_values={"event_id": event_id, "user_id": payload.user_id, "task_title": payload.task_title.strip()},
            ip_address=get_client_ip(request),
        )
        create_notification(
            db,
            user_id=payload.user_id,
            title=f"New Task: {event['title']}",
            message=f"You were assigned '{payload.task_title.strip()}' for {event['title']}.",
            notification_type="TASK",
        )
        db.commit()
        return {"message": "Task assigned successfully", "assignment_id": aid}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This task is already assigned to this user for the event")


@router.patch("/{assignment_id}/status")
def update_assignment_status(
    assignment_id: int,
    payload: AssignmentStatusUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("""
            SELECT eta.*, e.society_id
            FROM event_team_assignments eta
            JOIN events e ON e.event_id = eta.event_id
            WHERE eta.assignment_id = :id
        """),
        {"id": assignment_id},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="Assignment not found")

    is_assignee = existing["user_id"] == current_user["user_id"]
    if not is_assignee:
        require_society_permission(db, current_user, "EVENT_UPDATE", existing["society_id"])

    db.execute(
        text("""
            UPDATE event_team_assignments
            SET assignment_status = :status
            WHERE assignment_id = :id
        """),
        {"status": payload.assignment_status, "id": assignment_id},
    )
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="TEAM_TASK_STATUS_UPDATED",
        entity_name="event_team_assignments",
        entity_id=assignment_id,
        old_values={"assignment_status": existing["assignment_status"]},
        new_values={"assignment_status": payload.assignment_status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Assignment status updated", "assignment_status": payload.assignment_status}


@router.delete("/{assignment_id}")
def delete_assignment(
    assignment_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("""
            SELECT eta.assignment_id, e.society_id
            FROM event_team_assignments eta
            JOIN events e ON e.event_id = eta.event_id
            WHERE eta.assignment_id = :id
        """),
        {"id": assignment_id},
    ).mappings().first()
    if not existing:
        raise HTTPException(status_code=404, detail="Assignment not found")

    require_society_permission(db, current_user, "EVENT_UPDATE", existing["society_id"])
    db.execute(text("DELETE FROM event_team_assignments WHERE assignment_id = :id"), {"id": assignment_id})
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="TEAM_TASK_DELETED",
        entity_name="event_team_assignments",
        entity_id=assignment_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Assignment deleted successfully"}
