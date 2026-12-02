from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    is_assigned_to_event,
    require_permission,
    require_society_permission,
)
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/events", tags=["Events"])

EventStatus = Literal["DRAFT", "PUBLISHED", "CANCELLED", "COMPLETED"]

VALID_STATUS_TRANSITIONS = {
    "DRAFT": {"DRAFT", "PUBLISHED", "CANCELLED"},
    "PUBLISHED": {"PUBLISHED", "CANCELLED", "COMPLETED"},
    "CANCELLED": {"CANCELLED", "DRAFT", "COMPLETED"},
    "COMPLETED": {"COMPLETED"},
}


class EventCreate(BaseModel):
    society_id: int
    category_id: Optional[int] = None
    venue_id: Optional[int] = None
    title: str = Field(min_length=3, max_length=180)
    description: Optional[str] = None
    start_datetime: datetime
    end_datetime: datetime
    registration_deadline: Optional[datetime] = None
    capacity: int = Field(gt=0)
    status: EventStatus = "DRAFT"


class EventUpdate(BaseModel):
    society_id: Optional[int] = None
    category_id: Optional[int] = None
    venue_id: Optional[int] = None
    title: Optional[str] = Field(default=None, min_length=3, max_length=180)
    description: Optional[str] = None
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    registration_deadline: Optional[datetime] = None
    capacity: Optional[int] = Field(default=None, gt=0)
    status: Optional[EventStatus] = None


class EventStatusUpdate(BaseModel):
    status: EventStatus


def validate_event_dates(start, end, deadline):
    if start and end and end <= start:
        raise HTTPException(
            status_code=400,
            detail="Event end time must be after start time",
        )
    if deadline and start and deadline > start:
        raise HTTPException(
            status_code=400,
            detail="Registration deadline cannot be after event start",
        )


def validate_venue_and_capacity(
    db: Session,
    venue_id: Optional[int],
    capacity: int,
    start_datetime: datetime,
    end_datetime: datetime,
    status: str,
    exclude_event_id: Optional[int] = None,
):
    if venue_id is None:
        return

    venue = db.execute(
        text("""
            SELECT venue_id, venue_name, capacity, venue_status
            FROM venues
            WHERE venue_id = :id
        """),
        {"id": venue_id},
    ).mappings().first()

    if not venue or venue["venue_status"] != "AVAILABLE":
        raise HTTPException(status_code=400, detail="Available venue not found")

    if capacity > venue["capacity"]:
        raise HTTPException(
            status_code=400,
            detail=f"Event capacity ({capacity}) exceeds venue capacity ({venue['capacity']})",
        )

    if status in ("DRAFT", "PUBLISHED"):
        overlap_query = """
            SELECT event_id, title
            FROM events
            WHERE venue_id = :venue_id
              AND status IN ('DRAFT', 'PUBLISHED')
              AND start_datetime < :end_datetime
              AND end_datetime > :start_datetime
        """
        params: dict = {
            "venue_id": venue_id,
            "start_datetime": start_datetime,
            "end_datetime": end_datetime,
        }
        if exclude_event_id is not None:
            overlap_query += " AND event_id != :exclude_id"
            params["exclude_id"] = exclude_event_id

        conflict = db.execute(text(overlap_query + " LIMIT 1"), params).mappings().first()
        if conflict:
            raise HTTPException(
                status_code=409,
                detail=f"Venue is already booked for '{conflict['title']}' during this time window",
            )


@router.get("/options")
def get_event_options(
    current_user: dict = Depends(require_permission("EVENT_CREATE")),
    db: Session = Depends(get_db),
):
    if current_user.get("is_admin"):
        societies = db.execute(text("""
            SELECT society_id, society_name
            FROM societies
            WHERE status = 'ACTIVE'
            ORDER BY society_name
        """)).mappings().all()
    else:
        pres_ids = current_user.get("president_society_ids", [])
        if pres_ids:
            placeholders = ", ".join(f":s_{i}" for i in range(len(pres_ids)))
            params = {f"s_{i}": sid for i, sid in enumerate(pres_ids)}
            societies = db.execute(
                text(f"""
                    SELECT society_id, society_name
                    FROM societies
                    WHERE status = 'ACTIVE'
                      AND society_id IN ({placeholders})
                    ORDER BY society_name
                """),
                params,
            ).mappings().all()
        else:
            societies = []

    categories = db.execute(text("""
        SELECT category_id, category_name
        FROM event_categories
        ORDER BY category_name
    """)).mappings().all()

    venues = db.execute(text("""
        SELECT venue_id, venue_name, location_details, capacity
        FROM venues
        WHERE venue_status = 'AVAILABLE'
        ORDER BY venue_name
    """)).mappings().all()

    return {
        "societies": [dict(x) for x in societies],
        "categories": [dict(x) for x in categories],
        "venues": [dict(x) for x in venues],
    }


@router.get("")
def get_events(
    search: Optional[str] = None,
    status: Optional[EventStatus] = None,
    society_id: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    is_admin = current_user.get("is_admin", False)
    user_id = current_user["user_id"]
    pres_ids = current_user.get("president_society_ids", [])

    visibility_clauses = []
    params: dict = {
        "user_id": user_id,
        "status": status,
        "society_id": society_id,
        "search": search,
        "search_pattern": f"%{search.strip()}%" if search and search.strip() else None,
    }

    if not is_admin:
        allowed_parts = ["e.status IN ('PUBLISHED', 'COMPLETED')"]
        if pres_ids:
            placeholders = ", ".join(f":psoc_{i}" for i in range(len(pres_ids)))
            for i, sid in enumerate(pres_ids):
                params[f"psoc_{i}"] = sid
            allowed_parts.append(f"e.society_id IN ({placeholders})")
        allowed_parts.append(
            "EXISTS (SELECT 1 FROM event_team_assignments eta WHERE eta.event_id = e.event_id AND eta.user_id = :user_id)"
        )
        visibility_clauses.append("(" + " OR ".join(allowed_parts) + ")")

    visibility_sql = (" AND " + " AND ".join(visibility_clauses)) if visibility_clauses else ""

    query = f"""
        SELECT
            e.event_id,
            e.society_id,
            e.category_id,
            e.venue_id,
            e.title,
            e.description,
            e.start_datetime,
            e.end_datetime,
            e.registration_deadline,
            e.capacity,
            e.status,
            s.society_name,
            c.category_name,
            v.venue_name,
            COUNT(
                CASE
                    WHEN er.registration_status = 'REGISTERED'
                    THEN er.registration_id
                END
            ) AS registered,
            (
                SELECT er_me.registration_id
                FROM event_registrations er_me
                WHERE er_me.event_id = e.event_id
                  AND er_me.user_id = :user_id
                LIMIT 1
            ) AS my_registration_id,
            (
                SELECT er_me.registration_status
                FROM event_registrations er_me
                WHERE er_me.event_id = e.event_id
                  AND er_me.user_id = :user_id
                LIMIT 1
            ) AS my_registration_status
        FROM events e
        LEFT JOIN societies s ON s.society_id = e.society_id
        LEFT JOIN event_categories c ON c.category_id = e.category_id
        LEFT JOIN venues v ON v.venue_id = e.venue_id
        LEFT JOIN event_registrations er ON er.event_id = e.event_id
        WHERE (:status IS NULL OR e.status = :status)
          AND (:society_id IS NULL OR e.society_id = :society_id)
          AND (
              :search IS NULL
              OR e.title LIKE :search_pattern
              OR s.society_name LIKE :search_pattern
          )
          {visibility_sql}
        GROUP BY
            e.event_id, e.society_id, e.category_id, e.venue_id,
            e.title, e.description, e.start_datetime, e.end_datetime,
            e.registration_deadline, e.capacity, e.status,
            s.society_name, c.category_name, v.venue_name
        ORDER BY e.start_datetime DESC
    """

    events = db.execute(text(query), params).mappings().all()

    return {
        "total": len(events),
        "events": [dict(event) for event in events],
    }


@router.get("/{event_id}")
def get_event(
    event_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = db.execute(
        text("""
            SELECT
                e.*,
                s.society_name,
                c.category_name,
                v.venue_name,
                v.location_details AS venue_location,
                (
                    SELECT COUNT(*)
                    FROM event_registrations er
                    WHERE er.event_id = e.event_id
                      AND er.registration_status = 'REGISTERED'
                ) AS registered
            FROM events e
            LEFT JOIN societies s ON s.society_id = e.society_id
            LEFT JOIN event_categories c ON c.category_id = e.category_id
            LEFT JOIN venues v ON v.venue_id = e.venue_id
            WHERE e.event_id = :event_id
        """),
        {"event_id": event_id},
    ).mappings().first()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if not current_user.get("is_admin") and event["status"] not in ("PUBLISHED", "COMPLETED"):
        in_pres = event["society_id"] in current_user.get("president_society_ids", [])
        in_team = is_assigned_to_event(db, current_user["user_id"], event_id)
        if not (in_pres or in_team):
            raise HTTPException(status_code=403, detail="You do not have access to this event")

    return dict(event)


@router.post("", status_code=201)
def create_event(
    payload: EventCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_society_permission(db, current_user, "EVENT_CREATE", payload.society_id)
    if payload.status == "PUBLISHED":
        require_society_permission(db, current_user, "EVENT_PUBLISH", payload.society_id)

    validate_event_dates(
        payload.start_datetime,
        payload.end_datetime,
        payload.registration_deadline,
    )

    society = db.execute(
        text("SELECT society_id FROM societies WHERE society_id = :id AND status = 'ACTIVE'"),
        {"id": payload.society_id},
    ).first()
    if not society:
        raise HTTPException(status_code=400, detail="Active society not found")

    if payload.category_id is not None:
        category = db.execute(
            text("SELECT category_id FROM event_categories WHERE category_id = :id"),
            {"id": payload.category_id},
        ).first()
        if not category:
            raise HTTPException(status_code=400, detail="Category not found")

    validate_venue_and_capacity(
        db,
        payload.venue_id,
        payload.capacity,
        payload.start_datetime,
        payload.end_datetime,
        payload.status,
    )

    result = db.execute(
        text("""
            INSERT INTO events (
                society_id, category_id, venue_id, title, description,
                start_datetime, end_datetime, registration_deadline,
                capacity, status, created_by
            )
            VALUES (
                :society_id, :category_id, :venue_id, :title, :description,
                :start_datetime, :end_datetime, :registration_deadline,
                :capacity, :status, :created_by
            )
        """),
        {
            **payload.model_dump(),
            "title": payload.title.strip(),
            "created_by": current_user["user_id"],
        },
    )

    event_id = result.lastrowid
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="EVENT_CREATED",
        entity_name="events",
        entity_id=event_id,
        new_values={"title": payload.title.strip(), "society_id": payload.society_id, "status": payload.status},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": "Event created successfully",
        "event_id": event_id,
    }


@router.put("/{event_id}")
def update_event(
    event_id: int,
    payload: EventUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("SELECT * FROM events WHERE event_id = :id"),
        {"id": event_id},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="Event not found")

    require_society_permission(db, current_user, "EVENT_UPDATE", existing["society_id"])

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")

    if "society_id" in changes and changes["society_id"] != existing["society_id"]:
        require_society_permission(db, current_user, "EVENT_UPDATE", changes["society_id"])

    if "status" in changes and changes["status"] != existing["status"]:
        require_society_permission(db, current_user, "EVENT_PUBLISH", existing["society_id"])
        allowed = VALID_STATUS_TRANSITIONS.get(existing["status"], set())
        if changes["status"] not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot transition event from {existing['status']} to {changes['status']}",
            )

    start = changes.get("start_datetime", existing["start_datetime"])
    end = changes.get("end_datetime", existing["end_datetime"])
    deadline = changes.get("registration_deadline", existing["registration_deadline"])
    validate_event_dates(start, end, deadline)

    if "society_id" in changes:
        society = db.execute(
            text("SELECT society_id FROM societies WHERE society_id = :id AND status = 'ACTIVE'"),
            {"id": changes["society_id"]},
        ).first()
        if not society:
            raise HTTPException(status_code=400, detail="Active society not found")

    if "category_id" in changes and changes["category_id"] is not None:
        category = db.execute(
            text("SELECT category_id FROM event_categories WHERE category_id = :id"),
            {"id": changes["category_id"]},
        ).first()
        if not category:
            raise HTTPException(status_code=400, detail="Category not found")

    new_venue_id = changes.get("venue_id", existing["venue_id"])
    new_capacity = changes.get("capacity", existing["capacity"])
    new_status = changes.get("status", existing["status"])

    validate_venue_and_capacity(
        db,
        new_venue_id,
        new_capacity,
        start,
        end,
        new_status,
        exclude_event_id=event_id,
    )

    allowed_fields = {
        "society_id", "category_id", "venue_id", "title",
        "description", "start_datetime", "end_datetime",
        "registration_deadline", "capacity", "status",
    }
    changes = {key: value for key, value in changes.items() if key in allowed_fields}
    if "title" in changes and changes["title"] is not None:
        changes["title"] = changes["title"].strip()

    assignments = ", ".join(f"{key} = :{key}" for key in changes)
    db.execute(
        text(f"UPDATE events SET {assignments} WHERE event_id = :event_id"),
        {**changes, "event_id": event_id},
    )

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="EVENT_UPDATED",
        entity_name="events",
        entity_id=event_id,
        old_values={"title": existing["title"], "status": existing["status"]},
        new_values=changes,
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": "Event updated successfully",
        "event_id": event_id,
    }


@router.patch("/{event_id}/status")
def update_event_status(
    event_id: int,
    payload: EventStatusUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("SELECT event_id, society_id, status, title FROM events WHERE event_id = :id"),
        {"id": event_id},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="Event not found")

    require_society_permission(db, current_user, "EVENT_PUBLISH", existing["society_id"])

    allowed = VALID_STATUS_TRANSITIONS.get(existing["status"], set())
    if payload.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition event from {existing['status']} to {payload.status}",
        )

    db.execute(
        text("UPDATE events SET status = :status WHERE event_id = :event_id"),
        {"status": payload.status, "event_id": event_id},
    )

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="EVENT_STATUS_UPDATED",
        entity_name="events",
        entity_id=event_id,
        old_values={"status": existing["status"]},
        new_values={"status": payload.status},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": "Event status updated successfully",
        "event_id": event_id,
        "status": payload.status,
    }
