from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    require_admin,
    require_permission,
    require_society_permission,
)
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/resources", tags=["Resources"])


class ResourceCreate(BaseModel):
    resource_name: str = Field(min_length=2, max_length=150)
    resource_type: Optional[str] = Field(default=None, max_length=100)
    quantity_total: int = Field(gt=0)
    quantity_available: Optional[int] = Field(default=None, ge=0)
    resource_status: Literal["AVAILABLE", "UNAVAILABLE"] = "AVAILABLE"


class ResourceUpdate(BaseModel):
    resource_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    resource_type: Optional[str] = Field(default=None, max_length=100)
    quantity_total: Optional[int] = Field(default=None, gt=0)
    quantity_available: Optional[int] = Field(default=None, ge=0)
    resource_status: Optional[Literal["AVAILABLE", "UNAVAILABLE"]] = None


class AllocationCreate(BaseModel):
    resource_id: int
    event_id: int
    quantity: int = Field(gt=0)
    allocation_start: datetime
    allocation_end: datetime


class AllocationStatusUpdate(BaseModel):
    allocation_status: Literal["RELEASED", "RETURNED"]


@router.get("")
def get_resources(
    search: str = "",
    status: str = "",
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("RESOURCE_MANAGE")),
):
    query = """
        SELECT
            r.resource_id,
            r.resource_name,
            r.resource_type,
            r.quantity_total,
            r.quantity_available,
            r.resource_status,
            COALESCE((
                SELECT SUM(ra.quantity)
                FROM resource_allocations ra
                WHERE ra.resource_id = r.resource_id
                  AND ra.allocation_status = 'RESERVED'
                  AND ra.allocation_end > NOW()
            ), 0) AS active_reserved_quantity
        FROM resources r
        WHERE 1=1
    """
    params = {}

    if search.strip():
        query += " AND (r.resource_name LIKE :search OR r.resource_type LIKE :search)"
        params["search"] = f"%{search.strip()}%"

    if status in ["AVAILABLE", "UNAVAILABLE"]:
        query += " AND r.resource_status = :status"
        params["status"] = status

    query += " ORDER BY r.resource_name ASC"

    rows = db.execute(text(query), params).mappings().all()

    return {
        "total": len(rows),
        "resources": [dict(row) for row in rows],
    }


@router.get("/{resource_id}")
def get_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("RESOURCE_MANAGE")),
):
    row = db.execute(
        text("SELECT * FROM resources WHERE resource_id = :resource_id"),
        {"resource_id": resource_id},
    ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Resource not found")

    return dict(row)


@router.post("", status_code=201)
def create_resource(
    payload: ResourceCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    data = payload.model_dump()
    available = (
        data["quantity_total"]
        if data["quantity_available"] is None
        else data["quantity_available"]
    )

    if available > data["quantity_total"]:
        raise HTTPException(status_code=400, detail="Available quantity cannot exceed total quantity")

    try:
        result = db.execute(
            text("""
                INSERT INTO resources (
                    resource_name,
                    resource_type,
                    quantity_total,
                    quantity_available,
                    resource_status
                )
                VALUES (
                    :resource_name,
                    :resource_type,
                    :quantity_total,
                    :quantity_available,
                    :resource_status
                )
            """),
            {
                "resource_name": data["resource_name"].strip(),
                "resource_type": data["resource_type"],
                "quantity_total": data["quantity_total"],
                "quantity_available": available,
                "resource_status": data["resource_status"],
            },
        )

        resource_id = result.lastrowid
        log_audit(
            db,
            user_id=current_user["user_id"],
            action="RESOURCE_CREATED",
            entity_name="resources",
            entity_id=resource_id,
            new_values={"resource_name": data["resource_name"].strip(), "quantity_total": data["quantity_total"]},
            ip_address=get_client_ip(request),
        )
        db.commit()

        return {
            "message": "Resource created successfully",
            "resource_id": resource_id,
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A resource with this name already exists")
    except Exception:
        db.rollback()
        raise


@router.put("/{resource_id}")
def update_resource(
    resource_id: int,
    payload: ResourceUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    existing = db.execute(
        text("SELECT * FROM resources WHERE resource_id = :resource_id FOR UPDATE"),
        {"resource_id": resource_id},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="Resource not found")

    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="No changes provided")

    new_total = data.get("quantity_total", existing["quantity_total"])
    new_available = data.get("quantity_available", existing["quantity_available"])

    if new_available > new_total:
        raise HTTPException(status_code=400, detail="Available quantity cannot exceed total quantity")

    allowed_fields = {
        "resource_name",
        "resource_type",
        "quantity_total",
        "quantity_available",
        "resource_status",
    }
    updates = {key: value for key, value in data.items() if key in allowed_fields}
    if "resource_name" in updates and updates["resource_name"] is not None:
        updates["resource_name"] = updates["resource_name"].strip()

    assignments = ", ".join(f"{column} = :{column}" for column in updates)

    try:
        db.execute(
            text(f"UPDATE resources SET {assignments} WHERE resource_id = :resource_id"),
            {**updates, "resource_id": resource_id},
        )
        log_audit(
            db,
            user_id=current_user["user_id"],
            action="RESOURCE_UPDATED",
            entity_name="resources",
            entity_id=resource_id,
            new_values=updates,
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "Resource updated successfully"}

    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A resource with this name already exists")
    except Exception:
        db.rollback()
        raise


@router.get("/allocations/list")
def get_allocations(
    event_id: Optional[int] = None,
    resource_id: Optional[int] = None,
    status: str = "",
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("RESOURCE_MANAGE")),
):
    query = """
        SELECT
            ra.allocation_id,
            ra.resource_id,
            r.resource_name,
            ra.event_id,
            e.title AS event_title,
            e.society_id,
            ra.quantity,
            ra.allocation_start,
            ra.allocation_end,
            ra.allocation_status,
            ra.allocated_by,
            ra.created_at
        FROM resource_allocations ra
        JOIN resources r ON r.resource_id = ra.resource_id
        JOIN events e ON e.event_id = ra.event_id
        WHERE 1=1
    """

    params: dict = {}

    if not current_user.get("is_admin"):
        pres_ids = current_user.get("president_society_ids", [])
        if not pres_ids:
            return {"total": 0, "allocations": []}
        placeholders = ", ".join(f":psoc_{i}" for i in range(len(pres_ids)))
        for i, sid in enumerate(pres_ids):
            params[f"psoc_{i}"] = sid
        query += f" AND e.society_id IN ({placeholders})"

    if event_id is not None:
        query += " AND ra.event_id = :event_id"
        params["event_id"] = event_id

    if resource_id is not None:
        query += " AND ra.resource_id = :resource_id"
        params["resource_id"] = resource_id

    if status in ["RESERVED", "RELEASED", "RETURNED"]:
        query += " AND ra.allocation_status = :status"
        params["status"] = status

    query += " ORDER BY ra.created_at DESC"

    rows = db.execute(text(query), params).mappings().all()

    return {
        "total": len(rows),
        "allocations": [dict(row) for row in rows],
    }


@router.post("/allocations", status_code=201)
def create_allocation(
    payload: AllocationCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("RESOURCE_MANAGE")),
):
    if payload.allocation_end <= payload.allocation_start:
        raise HTTPException(
            status_code=400,
            detail="Allocation end must be after allocation start",
        )

    try:
        resource = db.execute(
            text("SELECT * FROM resources WHERE resource_id = :resource_id FOR UPDATE"),
            {"resource_id": payload.resource_id},
        ).mappings().first()

        if not resource:
            raise HTTPException(status_code=404, detail="Resource not found")

        if resource["resource_status"] != "AVAILABLE":
            raise HTTPException(status_code=400, detail="This resource is currently unavailable")

        event = db.execute(
            text("""
                SELECT event_id, society_id, status, start_datetime, end_datetime
                FROM events
                WHERE event_id = :event_id
            """),
            {"event_id": payload.event_id},
        ).mappings().first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        require_society_permission(db, current_user, "RESOURCE_MANAGE", event["society_id"])

        if event["status"] not in ("DRAFT", "PUBLISHED"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot allocate resources to a {event['status'].lower()} event",
            )

        if (
            payload.allocation_start < event["start_datetime"]
            or payload.allocation_end > event["end_datetime"]
        ):
            raise HTTPException(
                status_code=400,
                detail="Allocation period must be within the event schedule",
            )

        overlapping = db.execute(
            text("""
                SELECT COALESCE(SUM(quantity), 0)
                FROM resource_allocations
                WHERE resource_id = :resource_id
                  AND allocation_status = 'RESERVED'
                  AND allocation_start < :allocation_end
                  AND allocation_end > :allocation_start
            """),
            {
                "resource_id": payload.resource_id,
                "allocation_start": payload.allocation_start,
                "allocation_end": payload.allocation_end,
            },
        ).scalar()

        # Usable stock pool is min(quantity_total, quantity_available) against concurrent slot reservations
        usable_pool = min(int(resource["quantity_total"]), int(resource["quantity_available"]))
        if int(overlapping) + payload.quantity > usable_pool:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Insufficient resource availability. "
                    f"Available for this time slot: {max(0, usable_pool - int(overlapping))}"
                ),
            )

        result = db.execute(
            text("""
                INSERT INTO resource_allocations (
                    resource_id,
                    event_id,
                    quantity,
                    allocation_start,
                    allocation_end,
                    allocation_status,
                    allocated_by
                )
                VALUES (
                    :resource_id,
                    :event_id,
                    :quantity,
                    :allocation_start,
                    :allocation_end,
                    'RESERVED',
                    :allocated_by
                )
            """),
            {
                "resource_id": payload.resource_id,
                "event_id": payload.event_id,
                "quantity": payload.quantity,
                "allocation_start": payload.allocation_start,
                "allocation_end": payload.allocation_end,
                "allocated_by": current_user["user_id"],
            },
        )

        allocation_id = result.lastrowid
        log_audit(
            db,
            user_id=current_user["user_id"],
            action="RESOURCE_ALLOCATED",
            entity_name="resource_allocations",
            entity_id=allocation_id,
            new_values={
                "resource_id": payload.resource_id,
                "event_id": payload.event_id,
                "quantity": payload.quantity,
            },
            ip_address=get_client_ip(request),
        )
        db.commit()

        return {
            "message": "Resource allocated successfully",
            "allocation_id": allocation_id,
        }

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.patch("/allocations/{allocation_id}/status")
def update_allocation_status(
    allocation_id: int,
    payload: AllocationStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    allocation = db.execute(
        text("""
            SELECT ra.*, e.society_id
            FROM resource_allocations ra
            JOIN events e ON e.event_id = ra.event_id
            WHERE ra.allocation_id = :allocation_id
            FOR UPDATE
        """),
        {"allocation_id": allocation_id},
    ).mappings().first()

    if not allocation:
        raise HTTPException(status_code=404, detail="Allocation not found")

    require_society_permission(db, current_user, "RESOURCE_MANAGE", allocation["society_id"])

    if allocation["allocation_status"] != "RESERVED":
        raise HTTPException(
            status_code=400,
            detail="Only reserved allocations can be released or returned",
        )

    try:
        db.execute(
            text("""
                UPDATE resource_allocations
                SET allocation_status = :status
                WHERE allocation_id = :allocation_id
            """),
            {
                "status": payload.allocation_status,
                "allocation_id": allocation_id,
            },
        )

        log_audit(
            db,
            user_id=current_user["user_id"],
            action="RESOURCE_ALLOCATION_STATUS_UPDATED",
            entity_name="resource_allocations",
            entity_id=allocation_id,
            old_values={"allocation_status": allocation["allocation_status"]},
            new_values={"allocation_status": payload.allocation_status},
            ip_address=get_client_ip(request),
        )
        db.commit()

        return {"message": f"Allocation marked as {payload.allocation_status}"}

    except Exception:
        db.rollback()
        raise
