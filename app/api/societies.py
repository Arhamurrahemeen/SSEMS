from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    require_admin,
    require_society_permission,
)
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/societies", tags=["Societies"])

SocietyStatus = Literal["ACTIVE", "INACTIVE"]


class SocietyCreate(BaseModel):
    society_name: str = Field(..., min_length=3, max_length=150)
    description: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    status: SocietyStatus = "ACTIVE"

    @field_validator("contact_email", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and v.strip() == "":
            return None
        return v.strip() if isinstance(v, str) else v


class SocietyUpdate(BaseModel):
    society_name: Optional[str] = Field(None, min_length=3, max_length=150)
    description: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    status: Optional[SocietyStatus] = None

    @field_validator("contact_email", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and v.strip() == "":
            return None
        return v.strip() if isinstance(v, str) else v


class SocietyStatusUpdate(BaseModel):
    status: SocietyStatus


def check_duplicate_name(
    society_name: str,
    db: Session,
    exclude_id: Optional[int] = None,
):
    query = """
        SELECT society_id
        FROM societies
        WHERE LOWER(society_name) = LOWER(:name)
    """
    params = {"name": society_name.strip()}

    if exclude_id is not None:
        query += " AND society_id != :exclude_id"
        params["exclude_id"] = exclude_id

    existing = db.execute(text(query), params).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="A society with this name already exists",
        )


def get_society_record(society_id: int, db: Session, user_id: int | None = None):
    society = db.execute(
        text("""
            SELECT
                s.society_id,
                s.society_name,
                s.description,
                s.contact_email,
                s.status,
                s.created_by,
                s.created_at,
                (
                    SELECT COUNT(*)
                    FROM events e
                    WHERE e.society_id = s.society_id
                ) AS total_events,
                (
                    SELECT COUNT(*)
                    FROM society_memberships sm
                    WHERE sm.society_id = s.society_id
                      AND sm.membership_status = 'APPROVED'
                ) AS total_members,
                (
                    SELECT sm_me.membership_status
                    FROM society_memberships sm_me
                    WHERE sm_me.society_id = s.society_id
                      AND sm_me.user_id = :user_id
                    LIMIT 1
                ) AS my_membership_status,
                (
                    SELECT sm_me.membership_id
                    FROM society_memberships sm_me
                    WHERE sm_me.society_id = s.society_id
                      AND sm_me.user_id = :user_id
                    LIMIT 1
                ) AS my_membership_id
            FROM societies s
            WHERE s.society_id = :society_id
        """),
        {"society_id": society_id, "user_id": user_id},
    ).mappings().first()

    if not society:
        raise HTTPException(status_code=404, detail="Society not found")

    return dict(society)


@router.get("")
def get_societies(
    status: Optional[SocietyStatus] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    is_admin = current_user.get("is_admin", False)
    query = """
        SELECT
            s.society_id,
            s.society_name,
            s.description,
            s.contact_email,
            s.status,
            s.created_by,
            s.created_at,
            (
                SELECT COUNT(*)
                FROM events e
                WHERE e.society_id = s.society_id
            ) AS total_events,
            (
                SELECT COUNT(*)
                FROM society_memberships sm
                WHERE sm.society_id = s.society_id
                  AND sm.membership_status = 'APPROVED'
            ) AS total_members,
            (
                SELECT sm_me.membership_status
                FROM society_memberships sm_me
                WHERE sm_me.society_id = s.society_id
                  AND sm_me.user_id = :user_id
                LIMIT 1
            ) AS my_membership_status,
            (
                SELECT sm_me.membership_id
                FROM society_memberships sm_me
                WHERE sm_me.society_id = s.society_id
                  AND sm_me.user_id = :user_id
                LIMIT 1
            ) AS my_membership_id
        FROM societies s
        WHERE 1 = 1
    """

    params: dict = {"user_id": current_user["user_id"]}

    if not is_admin:
        managed_ids = list(set(current_user.get("president_society_ids", [])))
        if managed_ids:
            placeholders = ", ".join(f":soc_{i}" for i in range(len(managed_ids)))
            for i, sid in enumerate(managed_ids):
                params[f"soc_{i}"] = sid
            query += f" AND (s.status = 'ACTIVE' OR s.society_id IN ({placeholders}))"
        else:
            query += " AND s.status = 'ACTIVE'"

    if status:
        query += " AND s.status = :status"
        params["status"] = status

    if search and search.strip():
        query += " AND s.society_name LIKE :search"
        params["search"] = f"%{search.strip()}%"

    query += " ORDER BY s.created_at DESC"

    societies = db.execute(text(query), params).mappings().all()

    return {
        "total": len(societies),
        "societies": [dict(s) for s in societies],
    }


@router.get("/{society_id}")
def get_society(
    society_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    society = get_society_record(society_id, db, user_id=current_user["user_id"])
    if (
        not current_user.get("is_admin")
        and society["status"] != "ACTIVE"
        and society_id not in current_user.get("president_society_ids", [])
    ):
        raise HTTPException(status_code=404, detail="Society not found")
    return society


@router.post("", status_code=201)
def create_society(
    society_data: SocietyCreate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    check_duplicate_name(society_data.society_name, db)

    result = db.execute(
        text("""
            INSERT INTO societies (
                society_name,
                description,
                contact_email,
                status,
                created_by
            )
            VALUES (
                :society_name,
                :description,
                :contact_email,
                :status,
                :created_by
            )
        """),
        {
            "society_name": society_data.society_name.strip(),
            "description": society_data.description,
            "contact_email": str(society_data.contact_email) if society_data.contact_email else None,
            "status": society_data.status,
            "created_by": admin["user_id"],
        },
    )

    society_id = result.lastrowid
    log_audit(
        db,
        user_id=admin["user_id"],
        action="SOCIETY_CREATED",
        entity_name="societies",
        entity_id=society_id,
        new_values={"society_name": society_data.society_name.strip(), "status": society_data.status},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": "Society created successfully",
        "society": get_society_record(society_id, db, user_id=admin["user_id"]),
    }


@router.put("/{society_id}")
def update_society(
    society_id: int,
    society_data: SocietyUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_society_permission(db, current_user, "SOCIETY_MANAGE", society_id)
    existing = get_society_record(society_id, db, user_id=current_user["user_id"])

    update_data = society_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided for update")

    if "society_name" in update_data:
        if update_data["society_name"] is None:
            raise HTTPException(status_code=422, detail="Society name cannot be empty")
        update_data["society_name"] = update_data["society_name"].strip()
        check_duplicate_name(update_data["society_name"], db, exclude_id=society_id)

    if "contact_email" in update_data and update_data["contact_email"] is not None:
        update_data["contact_email"] = str(update_data["contact_email"])

    allowed_fields = {"society_name", "description", "contact_email", "status"}
    update_data = {k: v for k, v in update_data.items() if k in allowed_fields}
    set_clause = ", ".join(f"{key} = :{key}" for key in update_data)

    db.execute(
        text(f"""
            UPDATE societies
            SET {set_clause}
            WHERE society_id = :society_id
        """),
        {**update_data, "society_id": society_id},
    )

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="SOCIETY_UPDATED",
        entity_name="societies",
        entity_id=society_id,
        old_values={"society_name": existing["society_name"], "status": existing["status"]},
        new_values=update_data,
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": "Society updated successfully",
        "society": get_society_record(society_id, db, user_id=current_user["user_id"]),
    }


@router.patch("/{society_id}/status")
def update_society_status(
    society_id: int,
    status_data: SocietyStatusUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = get_society_record(society_id, db, user_id=admin["user_id"])

    db.execute(
        text("""
            UPDATE societies
            SET status = :status
            WHERE society_id = :society_id
        """),
        {"status": status_data.status, "society_id": society_id},
    )

    log_audit(
        db,
        user_id=admin["user_id"],
        action="SOCIETY_STATUS_UPDATED",
        entity_name="societies",
        entity_id=society_id,
        old_values={"status": existing["status"]},
        new_values={"status": status_data.status},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": f"Society {status_data.status.lower()} successfully",
        "society": get_society_record(society_id, db, user_id=admin["user_id"]),
    }
