from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/venues", tags=["Venues"])


class VenueCreate(BaseModel):
    venue_name: str = Field(min_length=2, max_length=150)
    location_details: Optional[str] = Field(default=None, max_length=255)
    capacity: int = Field(gt=0)
    venue_status: Literal["AVAILABLE", "UNAVAILABLE"] = "AVAILABLE"


class VenueUpdate(BaseModel):
    venue_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    location_details: Optional[str] = Field(default=None, max_length=255)
    capacity: Optional[int] = Field(default=None, gt=0)
    venue_status: Optional[Literal["AVAILABLE", "UNAVAILABLE"]] = None


@router.get("")
def list_venues(
    status: str = "",
    search: str = "",
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = "SELECT venue_id, venue_name, location_details, capacity, venue_status FROM venues WHERE 1=1"
    params: dict = {}
    if status in ("AVAILABLE", "UNAVAILABLE"):
        query += " AND venue_status = :status"
        params["status"] = status
    if search.strip():
        query += " AND (venue_name LIKE :search OR location_details LIKE :search)"
        params["search"] = f"%{search.strip()}%"
    query += " ORDER BY venue_name ASC"

    rows = db.execute(text(query), params).mappings().all()
    return {"total": len(rows), "venues": [dict(r) for r in rows]}


@router.post("", status_code=201)
def create_venue(
    payload: VenueCreate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    name = payload.venue_name.strip()
    loc = payload.location_details.strip() if payload.location_details else None

    dup = db.execute(
        text("""
            SELECT venue_id FROM venues
            WHERE LOWER(venue_name) = LOWER(:name)
              AND (location_details <=> :loc)
            LIMIT 1
        """),
        {"name": name, "loc": loc},
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail="Venue with this name and location already exists")

    try:
        res = db.execute(
            text("""
                INSERT INTO venues (venue_name, location_details, capacity, venue_status)
                VALUES (:venue_name, :location_details, :capacity, :venue_status)
            """),
            {
                "venue_name": name,
                "location_details": loc,
                "capacity": payload.capacity,
                "venue_status": payload.venue_status,
            },
        )
        venue_id = res.lastrowid
        log_audit(
            db,
            user_id=admin["user_id"],
            action="VENUE_CREATED",
            entity_name="venues",
            entity_id=venue_id,
            new_values={"venue_name": name, "capacity": payload.capacity},
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "Venue created successfully", "venue_id": venue_id}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Venue already exists")


@router.put("/{venue_id}")
def update_venue(
    venue_id: int,
    payload: VenueUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("SELECT * FROM venues WHERE venue_id = :id"),
        {"id": venue_id},
    ).mappings().first()
    if not existing:
        raise HTTPException(status_code=404, detail="Venue not found")

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")

    if "venue_name" in changes and changes["venue_name"] is not None:
        changes["venue_name"] = changes["venue_name"].strip()
    if "location_details" in changes and changes["location_details"] is not None:
        changes["location_details"] = changes["location_details"].strip() or None

    allowed = {"venue_name", "location_details", "capacity", "venue_status"}
    updates = {k: v for k, v in changes.items() if k in allowed}
    set_clause = ", ".join(f"{k} = :{k}" for k in updates)

    try:
        db.execute(
            text(f"UPDATE venues SET {set_clause} WHERE venue_id = :venue_id"),
            {**updates, "venue_id": venue_id},
        )
        log_audit(
            db,
            user_id=admin["user_id"],
            action="VENUE_UPDATED",
            entity_name="venues",
            entity_id=venue_id,
            new_values=updates,
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "Venue updated successfully", "venue_id": venue_id}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Venue with this name and location already exists")
