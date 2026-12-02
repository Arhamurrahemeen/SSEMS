from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    require_event_permission,
    require_permission,
)
from app.services.common import create_notification, get_client_ip, log_audit

router = APIRouter(
    prefix="/registrations",
    tags=["Registrations & Attendance"],
)


class AttendanceUpdate(BaseModel):
    attendance_status: Literal["PRESENT", "ABSENT", "LATE", "EXCUSED"]
    remarks: str | None = Field(default=None, max_length=255)


@router.post("/events/{event_id}/register")
def register_for_event(
    event_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["user_id"]

    try:
        event = db.execute(
            text("""
                SELECT event_id, title, capacity, status, registration_deadline
                FROM events
                WHERE event_id = :event_id
                FOR UPDATE
            """),
            {"event_id": event_id},
        ).mappings().first()

        if not event:
            raise HTTPException(404, "Event not found")

        if event["status"] != "PUBLISHED":
            raise HTTPException(400, "This event is not open for registration")

        deadline_check = db.execute(
            text("""
                SELECT
                    CASE
                        WHEN :deadline IS NULL OR :deadline > NOW()
                        THEN 1 ELSE 0
                    END
            """),
            {"deadline": event["registration_deadline"]},
        ).scalar()

        if not deadline_check:
            raise HTTPException(400, "Registration deadline has passed")

        existing = db.execute(
            text("""
                SELECT registration_id, registration_status
                FROM event_registrations
                WHERE event_id = :event_id
                  AND user_id = :user_id
            """),
            {"event_id": event_id, "user_id": user_id},
        ).mappings().first()

        if existing and existing["registration_status"] != "CANCELLED":
            raise HTTPException(
                400,
                f"You already have a {existing['registration_status'].lower()} registration",
            )

        registered_count = db.execute(
            text("""
                SELECT COUNT(*)
                FROM event_registrations
                WHERE event_id = :event_id
                  AND registration_status = 'REGISTERED'
            """),
            {"event_id": event_id},
        ).scalar()

        registration_status = (
            "REGISTERED"
            if registered_count < event["capacity"]
            else "WAITLISTED"
        )

        if existing:
            db.execute(
                text("""
                    UPDATE event_registrations
                    SET registration_status = :status,
                        registered_at = CURRENT_TIMESTAMP
                    WHERE registration_id = :registration_id
                """),
                {
                    "status": registration_status,
                    "registration_id": existing["registration_id"],
                },
            )
            registration_id = existing["registration_id"]
        else:
            result = db.execute(
                text("""
                    INSERT INTO event_registrations
                        (event_id, user_id, registration_status)
                    VALUES
                        (:event_id, :user_id, :status)
                """),
                {
                    "event_id": event_id,
                    "user_id": user_id,
                    "status": registration_status,
                },
            )
            registration_id = result.lastrowid

        log_audit(
            db,
            user_id=user_id,
            action="EVENT_REGISTERED",
            entity_name="event_registrations",
            entity_id=registration_id,
            new_values={"event_id": event_id, "registration_status": registration_status},
            ip_address=get_client_ip(request),
        )
        create_notification(
            db,
            user_id=user_id,
            title=f"Event Registration: {event['title']}",
            message=f"Your registration status for {event['title']} is {registration_status}.",
            notification_type="REGISTRATION",
        )
        db.commit()

        return {
            "message": f"Registration {registration_status.lower()}",
            "registration_id": registration_id,
            "registration_status": registration_status,
        }

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.get("/my")
def get_my_registrations(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    results = db.execute(
        text("""
            SELECT
                er.registration_id,
                er.registration_status,
                er.registered_at,
                e.event_id,
                e.title,
                e.start_datetime,
                e.end_datetime,
                e.status AS event_status,
                s.society_name,
                v.venue_name,
                a.attendance_status,
                a.remarks
            FROM event_registrations er
            JOIN events e ON e.event_id = er.event_id
            LEFT JOIN societies s ON s.society_id = e.society_id
            LEFT JOIN venues v ON v.venue_id = e.venue_id
            LEFT JOIN attendance a ON a.registration_id = er.registration_id
            WHERE er.user_id = :user_id
            ORDER BY er.registered_at DESC
        """),
        {"user_id": current_user["user_id"]},
    ).mappings().all()

    return {
        "total": len(results),
        "registrations": [dict(row) for row in results],
    }


@router.patch("/{registration_id}/cancel")
def cancel_registration(
    registration_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    reg = db.execute(
        text("""
            SELECT registration_id, event_id, user_id, registration_status
            FROM event_registrations
            WHERE registration_id = :registration_id
              AND user_id = :user_id
            FOR UPDATE
        """),
        {"registration_id": registration_id, "user_id": current_user["user_id"]},
    ).mappings().first()

    if not reg or reg["registration_status"] not in ("REGISTERED", "WAITLISTED"):
        db.rollback()
        raise HTTPException(404, "Active registration not found")

    db.execute(
        text("""
            UPDATE event_registrations
            SET registration_status = 'CANCELLED'
            WHERE registration_id = :registration_id
        """),
        {"registration_id": registration_id},
    )

    promoted_user_id = None
    if reg["registration_status"] == "REGISTERED":
        next_waitlisted = db.execute(
            text("""
                SELECT registration_id, user_id
                FROM event_registrations
                WHERE event_id = :event_id
                  AND registration_status = 'WAITLISTED'
                ORDER BY registered_at ASC, registration_id ASC
                LIMIT 1
                FOR UPDATE
            """),
            {"event_id": reg["event_id"]},
        ).mappings().first()

        if next_waitlisted:
            db.execute(
                text("""
                    UPDATE event_registrations
                    SET registration_status = 'REGISTERED'
                    WHERE registration_id = :id
                """),
                {"id": next_waitlisted["registration_id"]},
            )
            promoted_user_id = next_waitlisted["user_id"]
            create_notification(
                db,
                user_id=promoted_user_id,
                title="Waitlist Spot Confirmed",
                message="A spot opened up and your waitlisted event registration is now REGISTERED.",
                notification_type="REGISTRATION",
            )

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="REGISTRATION_CANCELLED",
        entity_name="event_registrations",
        entity_id=registration_id,
        old_values={"registration_status": reg["registration_status"]},
        new_values={"registration_status": "CANCELLED", "promoted_user_id": promoted_user_id},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": "Registration cancelled successfully",
        "promoted_user_id": promoted_user_id,
    }


@router.get("/")
def get_all_registrations(
    event_id: int | None = Query(default=None),
    status: Literal["REGISTERED", "CANCELLED", "WAITLISTED"] | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("REGISTRATION_VIEW")),
):
    is_admin = current_user.get("is_admin", False)
    user_id = current_user["user_id"]
    params: dict = {"event_id": event_id, "status": status, "user_id": user_id}

    scope_sql = ""
    if not is_admin:
        if event_id is not None:
            require_event_permission(db, current_user, event_id, "REGISTRATION_VIEW")
        else:
            pres_ids = current_user.get("president_society_ids", [])
            parts = [
                "EXISTS (SELECT 1 FROM event_team_assignments eta WHERE eta.event_id = e.event_id AND eta.user_id = :user_id)"
            ]
            if pres_ids:
                placeholders = ", ".join(f":psoc_{i}" for i in range(len(pres_ids)))
                for i, sid in enumerate(pres_ids):
                    params[f"psoc_{i}"] = sid
                parts.append(f"e.society_id IN ({placeholders})")
            scope_sql = " AND (" + " OR ".join(parts) + ")"

    results = db.execute(
        text(f"""
            SELECT
                er.registration_id,
                er.event_id,
                er.user_id,
                er.registration_status,
                er.registered_at,
                e.title AS event_title,
                s.society_name,
                u.full_name,
                u.email,
                sp.roll_number,
                a.attendance_status
            FROM event_registrations er
            JOIN events e ON e.event_id = er.event_id
            LEFT JOIN societies s ON s.society_id = e.society_id
            JOIN users u ON u.user_id = er.user_id
            LEFT JOIN student_profiles sp ON sp.user_id = u.user_id
            LEFT JOIN attendance a ON a.registration_id = er.registration_id
            WHERE (:event_id IS NULL OR er.event_id = :event_id)
              AND (:status IS NULL OR er.registration_status = :status)
              {scope_sql}
            ORDER BY er.registered_at DESC
        """),
        params,
    ).mappings().all()

    return {
        "total": len(results),
        "registrations": [dict(row) for row in results],
    }


@router.get("/events/{event_id}/attendance")
def get_event_attendance(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    require_event_permission(db, current_user, event_id, "ATTENDANCE_MANAGE")

    results = db.execute(
        text("""
            SELECT
                er.registration_id,
                er.user_id,
                u.full_name,
                u.email,
                sp.roll_number,
                er.registration_status,
                a.attendance_id,
                a.attendance_status,
                a.marked_at,
                a.remarks
            FROM event_registrations er
            JOIN users u ON u.user_id = er.user_id
            LEFT JOIN student_profiles sp ON sp.user_id = u.user_id
            LEFT JOIN attendance a ON a.registration_id = er.registration_id
            WHERE er.event_id = :event_id
              AND er.registration_status = 'REGISTERED'
            ORDER BY u.full_name
        """),
        {"event_id": event_id},
    ).mappings().all()

    return {
        "total": len(results),
        "attendance": [dict(row) for row in results],
    }


@router.put("/attendance/{registration_id}")
def mark_attendance(
    registration_id: int,
    payload: AttendanceUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registration = db.execute(
        text("""
            SELECT registration_id, event_id
            FROM event_registrations
            WHERE registration_id = :registration_id
              AND registration_status = 'REGISTERED'
        """),
        {"registration_id": registration_id},
    ).mappings().first()

    if not registration:
        raise HTTPException(404, "Active event registration not found")

    require_event_permission(
        db,
        current_user,
        registration["event_id"],
        "ATTENDANCE_MANAGE",
    )

    existing = db.execute(
        text("SELECT attendance_id FROM attendance WHERE registration_id = :registration_id"),
        {"registration_id": registration_id},
    ).first()

    if existing:
        db.execute(
            text("""
                UPDATE attendance
                SET attendance_status = :status,
                    remarks = :remarks,
                    marked_by = :marked_by,
                    marked_at = CURRENT_TIMESTAMP
                WHERE attendance_id = :attendance_id
            """),
            {
                "status": payload.attendance_status,
                "remarks": payload.remarks,
                "marked_by": current_user["user_id"],
                "attendance_id": existing.attendance_id,
            },
        )
        message = "Attendance updated successfully"
    else:
        db.execute(
            text("""
                INSERT INTO attendance
                    (registration_id, attendance_status, marked_by, marked_at, remarks)
                VALUES
                    (:registration_id, :status, :marked_by, CURRENT_TIMESTAMP, :remarks)
            """),
            {
                "registration_id": registration_id,
                "status": payload.attendance_status,
                "marked_by": current_user["user_id"],
                "remarks": payload.remarks,
            },
        )
        message = "Attendance marked successfully"

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="ATTENDANCE_MARKED",
        entity_name="attendance",
        entity_id=registration_id,
        new_values={"attendance_status": payload.attendance_status, "remarks": payload.remarks},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": message,
        "attendance_status": payload.attendance_status,
    }
