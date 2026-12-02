from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_event_for_access,
    require_event_permission,
    require_permission,
    require_society_permission,
)
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/guests", tags=["Guests"])

InvitationStatus = Literal["INVITED", "CONFIRMED", "DECLINED", "ATTENDED"]


class GuestCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=25)
    organization: Optional[str] = Field(default=None, max_length=150)

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_none(cls, v):
        if isinstance(v, str) and v.strip() == "":
            return None
        return v.strip() if isinstance(v, str) else v


class EventGuestInvite(BaseModel):
    guest_id: int
    guest_role: Optional[str] = Field(default=None, max_length=100)
    invitation_status: InvitationStatus = "INVITED"


class EventGuestUpdate(BaseModel):
    guest_role: Optional[str] = Field(default=None, max_length=100)
    invitation_status: Optional[InvitationStatus] = None


@router.get("")
def list_guests(
    search: str = "",
    current_user: dict = Depends(require_permission("EVENT_CREATE")),
    db: Session = Depends(get_db),
):
    query = "SELECT guest_id, full_name, email, phone, organization FROM guests WHERE 1=1"
    params: dict = {}
    if search.strip():
        query += " AND (full_name LIKE :search OR organization LIKE :search OR email LIKE :search)"
        params["search"] = f"%{search.strip()}%"
    query += " ORDER BY full_name ASC"

    rows = db.execute(text(query), params).mappings().all()
    return {"total": len(rows), "guests": [dict(r) for r in rows]}


@router.post("", status_code=201)
def create_guest(
    payload: GuestCreate,
    request: Request,
    current_user: dict = Depends(require_permission("EVENT_CREATE")),
    db: Session = Depends(get_db),
):
    res = db.execute(
        text("""
            INSERT INTO guests (full_name, email, phone, organization)
            VALUES (:full_name, :email, :phone, :organization)
        """),
        {
            "full_name": payload.full_name.strip(),
            "email": str(payload.email) if payload.email else None,
            "phone": payload.phone,
            "organization": payload.organization,
        },
    )
    gid = res.lastrowid
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="GUEST_CREATED",
        entity_name="guests",
        entity_id=gid,
        new_values={"full_name": payload.full_name.strip()},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Guest created successfully", "guest_id": gid}


@router.get("/events/{event_id}")
def list_event_guests(
    event_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_event_permission(db, current_user, event_id, "EVENT_BROWSE")

    rows = db.execute(
        text("""
            SELECT
                eg.event_guest_id,
                eg.event_id,
                eg.guest_id,
                g.full_name,
                g.email,
                g.phone,
                g.organization,
                eg.guest_role,
                eg.invitation_status
            FROM event_guests eg
            JOIN guests g ON g.guest_id = eg.guest_id
            WHERE eg.event_id = :event_id
            ORDER BY g.full_name ASC
        """),
        {"event_id": event_id},
    ).mappings().all()
    return {"total": len(rows), "guests": [dict(r) for r in rows]}


@router.post("/events/{event_id}", status_code=201)
def invite_guest_to_event(
    event_id: int,
    payload: EventGuestInvite,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_for_access(db, event_id)
    require_society_permission(db, current_user, "EVENT_UPDATE", event["society_id"])

    guest = db.execute(
        text("SELECT guest_id FROM guests WHERE guest_id = :id"),
        {"id": payload.guest_id},
    ).first()
    if not guest:
        raise HTTPException(status_code=404, detail="Guest not found")

    try:
        res = db.execute(
            text("""
                INSERT INTO event_guests (event_id, guest_id, guest_role, invitation_status)
                VALUES (:event_id, :guest_id, :guest_role, :invitation_status)
            """),
            {
                "event_id": event_id,
                "guest_id": payload.guest_id,
                "guest_role": payload.guest_role,
                "invitation_status": payload.invitation_status,
            },
        )
        eg_id = res.lastrowid
        log_audit(
            db,
            user_id=current_user["user_id"],
            action="EVENT_GUEST_INVITED",
            entity_name="event_guests",
            entity_id=eg_id,
            new_values={"event_id": event_id, "guest_id": payload.guest_id},
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "Guest invited to event", "event_guest_id": eg_id}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Guest is already invited to this event")


@router.patch("/event-guests/{event_guest_id}")
def update_event_guest(
    event_guest_id: int,
    payload: EventGuestUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("""
            SELECT eg.*, e.society_id
            FROM event_guests eg
            JOIN events e ON e.event_id = eg.event_id
            WHERE eg.event_guest_id = :id
        """),
        {"id": event_guest_id},
    ).mappings().first()
    if not existing:
        raise HTTPException(status_code=404, detail="Event guest invitation not found")

    require_society_permission(db, current_user, "EVENT_UPDATE", existing["society_id"])

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")

    updates = {k: v for k, v in changes.items() if k in {"guest_role", "invitation_status"}}
    set_clause = ", ".join(f"{k} = :{k}" for k in updates)
    db.execute(
        text(f"UPDATE event_guests SET {set_clause} WHERE event_guest_id = :id"),
        {**updates, "id": event_guest_id},
    )
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="EVENT_GUEST_UPDATED",
        entity_name="event_guests",
        entity_id=event_guest_id,
        new_values=updates,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Event guest updated"}


@router.delete("/event-guests/{event_guest_id}")
def remove_event_guest(
    event_guest_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("""
            SELECT eg.event_guest_id, e.society_id
            FROM event_guests eg
            JOIN events e ON e.event_id = eg.event_id
            WHERE eg.event_guest_id = :id
        """),
        {"id": event_guest_id},
    ).mappings().first()
    if not existing:
        raise HTTPException(status_code=404, detail="Event guest invitation not found")

    require_society_permission(db, current_user, "EVENT_UPDATE", existing["society_id"])
    db.execute(text("DELETE FROM event_guests WHERE event_guest_id = :id"), {"id": event_guest_id})
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="EVENT_GUEST_REMOVED",
        entity_name="event_guests",
        entity_id=event_guest_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Guest removed from event"}
