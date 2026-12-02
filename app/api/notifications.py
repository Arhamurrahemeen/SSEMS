from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def get_my_notifications(
    unread_only: bool = Query(default=False),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = """
        SELECT notification_id, title, message, notification_type, is_read, created_at
        FROM notifications
        WHERE user_id = :user_id
    """
    if unread_only:
        query += " AND is_read = 0"
    query += " ORDER BY created_at DESC, notification_id DESC LIMIT 50"

    rows = db.execute(text(query), {"user_id": current_user["user_id"]}).mappings().all()
    unread_count = db.execute(
        text("SELECT COUNT(*) FROM notifications WHERE user_id = :user_id AND is_read = 0"),
        {"user_id": current_user["user_id"]},
    ).scalar()

    return {
        "unread_count": int(unread_count or 0),
        "total": len(rows),
        "notifications": [dict(r) for r in rows],
    }


@router.patch("/read-all")
def mark_all_read(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        text("UPDATE notifications SET is_read = 1 WHERE user_id = :user_id AND is_read = 0"),
        {"user_id": current_user["user_id"]},
    )
    db.commit()
    return {"message": "All notifications marked as read"}


@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = db.execute(
        text("""
            UPDATE notifications
            SET is_read = 1
            WHERE notification_id = :id AND user_id = :user_id
        """),
        {"id": notification_id, "user_id": current_user["user_id"]},
    )
    if res.rowcount == 0:
        exists = db.execute(
            text("SELECT notification_id FROM notifications WHERE notification_id = :id AND user_id = :user_id"),
            {"id": notification_id, "user_id": current_user["user_id"]},
        ).first()
        if not exists:
            raise HTTPException(status_code=404, detail="Notification not found")
    db.commit()
    return {"message": "Notification marked as read"}
