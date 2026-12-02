from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_society_permission
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/positions", tags=["Society Positions"])


class PositionCreate(BaseModel):
    society_id: int
    user_id: int
    position_title: str = Field(min_length=2, max_length=100)
    start_date: date
    end_date: Optional[date] = None
    is_active: bool = True


class PositionUpdate(BaseModel):
    position_title: Optional[str] = Field(default=None, min_length=2, max_length=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None


@router.get("")
def list_positions(
    society_id: int = Query(..., gt=0),
    active_only: bool = False,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = """
        SELECT
            sp.position_id,
            sp.society_id,
            sp.user_id,
            u.full_name,
            u.email,
            st.roll_number,
            sp.position_title,
            sp.start_date,
            sp.end_date,
            sp.is_active
        FROM society_positions sp
        JOIN users u ON u.user_id = sp.user_id
        LEFT JOIN student_profiles st ON st.user_id = u.user_id
        WHERE sp.society_id = :society_id
    """
    if active_only:
        query += " AND sp.is_active = 1"
    query += " ORDER BY sp.is_active DESC, sp.start_date DESC"

    rows = db.execute(text(query), {"society_id": society_id}).mappings().all()
    return {"total": len(rows), "positions": [dict(r) for r in rows]}


@router.post("", status_code=201)
def create_position(
    payload: PositionCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_society_permission(db, current_user, "MEMBERSHIP_MANAGE", payload.society_id)

    if payload.end_date and payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date cannot be earlier than start date")

    member = db.execute(
        text("""
            SELECT membership_id
            FROM society_memberships
            WHERE society_id = :society_id
              AND user_id = :user_id
              AND membership_status = 'APPROVED'
        """),
        {"society_id": payload.society_id, "user_id": payload.user_id},
    ).first()
    if not member:
        raise HTTPException(status_code=400, detail="User must be an approved member of this society")

    res = db.execute(
        text("""
            INSERT INTO society_positions
                (society_id, user_id, position_title, start_date, end_date, is_active)
            VALUES
                (:society_id, :user_id, :position_title, :start_date, :end_date, :is_active)
        """),
        {
            "society_id": payload.society_id,
            "user_id": payload.user_id,
            "position_title": payload.position_title.strip(),
            "start_date": payload.start_date,
            "end_date": payload.end_date,
            "is_active": 1 if payload.is_active else 0,
        },
    )
    pos_id = res.lastrowid
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="POSITION_ASSIGNED",
        entity_name="society_positions",
        entity_id=pos_id,
        new_values={"society_id": payload.society_id, "user_id": payload.user_id, "title": payload.position_title.strip()},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Society position assigned successfully", "position_id": pos_id}


@router.put("/{position_id}")
def update_position(
    position_id: int,
    payload: PositionUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("SELECT * FROM society_positions WHERE position_id = :id"),
        {"id": position_id},
    ).mappings().first()
    if not existing:
        raise HTTPException(status_code=404, detail="Position not found")

    require_society_permission(db, current_user, "MEMBERSHIP_MANAGE", existing["society_id"])

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")

    start = changes.get("start_date", existing["start_date"])
    end = changes.get("end_date", existing["end_date"])
    if end and start and end < start:
        raise HTTPException(status_code=400, detail="End date cannot be earlier than start date")

    if "position_title" in changes and changes["position_title"] is not None:
        changes["position_title"] = changes["position_title"].strip()
    if "is_active" in changes and changes["is_active"] is not None:
        changes["is_active"] = 1 if changes["is_active"] else 0

    updates = {k: v for k, v in changes.items() if k in {"position_title", "start_date", "end_date", "is_active"}}
    set_clause = ", ".join(f"{k} = :{k}" for k in updates)

    db.execute(
        text(f"UPDATE society_positions SET {set_clause} WHERE position_id = :id"),
        {**updates, "id": position_id},
    )
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="POSITION_UPDATED",
        entity_name="society_positions",
        entity_id=position_id,
        new_values=updates,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Position updated successfully", "position_id": position_id}


@router.delete("/{position_id}")
def delete_position(
    position_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("SELECT society_id FROM society_positions WHERE position_id = :id"),
        {"id": position_id},
    ).mappings().first()
    if not existing:
        raise HTTPException(status_code=404, detail="Position not found")

    require_society_permission(db, current_user, "MEMBERSHIP_MANAGE", existing["society_id"])
    db.execute(text("DELETE FROM society_positions WHERE position_id = :id"), {"id": position_id})
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="POSITION_DELETED",
        entity_name="society_positions",
        entity_id=position_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Position removed successfully"}
