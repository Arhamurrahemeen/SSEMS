import json
from typing import Any

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.orm import Session


def _serialize_json(data: Any) -> str | None:
    if data is None:
        return None
    return json.dumps(data, default=str)


def log_audit(
    db: Session,
    user_id: int | None,
    action: str,
    entity_name: str,
    entity_id: int | None = None,
    old_values: Any = None,
    new_values: Any = None,
    ip_address: str | None = None,
):
    db.execute(
        text("""
            INSERT INTO audit_logs
                (user_id, action, entity_name, entity_id, old_values, new_values, ip_address)
            VALUES
                (:user_id, :action, :entity_name, :entity_id, :old_values, :new_values, :ip_address)
        """),
        {
            "user_id": user_id,
            "action": action,
            "entity_name": entity_name,
            "entity_id": entity_id,
            "old_values": _serialize_json(old_values),
            "new_values": _serialize_json(new_values),
            "ip_address": ip_address,
        },
    )


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "INFO",
):
    db.execute(
        text("""
            INSERT INTO notifications (user_id, title, message, notification_type)
            VALUES (:user_id, :title, :message, :notification_type)
        """),
        {
            "user_id": user_id,
            "title": title,
            "message": message,
            "notification_type": notification_type,
        },
    )


def get_client_ip(request: Request | None) -> str | None:
    if request is None or request.client is None:
        return None
    return request.client.host
