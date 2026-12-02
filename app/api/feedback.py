from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_event_for_access, has_permission
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/feedback", tags=["Event Feedback"])


class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comments: Optional[str] = Field(default=None, max_length=2000)


@router.get("/events/{event_id}")
def get_event_feedback(
    event_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_for_access(db, event_id)
    can_view_all = (
        current_user.get("is_admin")
        or has_permission(db, current_user["user_id"], "FEEDBACK_VIEW", society_id=event["society_id"])
    )

    stats = db.execute(
        text("""
            SELECT COUNT(*) AS total_feedback, AVG(rating) AS average_rating
            FROM event_feedback
            WHERE event_id = :event_id
        """),
        {"event_id": event_id},
    ).mappings().first()

    if can_view_all:
        rows = db.execute(
            text("""
                SELECT ef.feedback_id, ef.event_id, ef.user_id, u.full_name,
                       ef.rating, ef.comments, ef.submitted_at
                FROM event_feedback ef
                JOIN users u ON u.user_id = ef.user_id
                WHERE ef.event_id = :event_id
                ORDER BY ef.submitted_at DESC
            """),
            {"event_id": event_id},
        ).mappings().all()
    else:
        rows = db.execute(
            text("""
                SELECT ef.feedback_id, ef.event_id, ef.user_id, u.full_name,
                       ef.rating, ef.comments, ef.submitted_at
                FROM event_feedback ef
                JOIN users u ON u.user_id = ef.user_id
                WHERE ef.event_id = :event_id AND ef.user_id = :user_id
            """),
            {"event_id": event_id, "user_id": current_user["user_id"]},
        ).mappings().all()

    return {
        "event_id": event_id,
        "total_feedback": int(stats["total_feedback"] or 0),
        "average_rating": round(float(stats["average_rating"]), 2) if stats["average_rating"] is not None else None,
        "feedback": [dict(r) for r in rows],
    }


@router.post("/events/{event_id}", status_code=201)
def submit_event_feedback(
    event_id: int,
    payload: FeedbackCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = db.execute(
        text("SELECT event_id, status, start_datetime FROM events WHERE event_id = :id"),
        {"id": event_id},
    ).mappings().first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["status"] not in ("PUBLISHED", "COMPLETED"):
        raise HTTPException(status_code=400, detail="Feedback can only be submitted for published or completed events")

    reg = db.execute(
        text("""
            SELECT registration_id
            FROM event_registrations
            WHERE event_id = :event_id
              AND user_id = :user_id
              AND registration_status = 'REGISTERED'
        """),
        {"event_id": event_id, "user_id": current_user["user_id"]},
    ).first()
    if not reg:
        raise HTTPException(status_code=403, detail="Only registered participants can submit feedback")

    try:
        res = db.execute(
            text("""
                INSERT INTO event_feedback (event_id, user_id, rating, comments)
                VALUES (:event_id, :user_id, :rating, :comments)
            """),
            {
                "event_id": event_id,
                "user_id": current_user["user_id"],
                "rating": payload.rating,
                "comments": payload.comments,
            },
        )
        fid = res.lastrowid
        log_audit(
            db,
            user_id=current_user["user_id"],
            action="FEEDBACK_SUBMITTED",
            entity_name="event_feedback",
            entity_id=fid,
            new_values={"event_id": event_id, "rating": payload.rating},
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "Feedback submitted successfully", "feedback_id": fid}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="You have already submitted feedback for this event")
