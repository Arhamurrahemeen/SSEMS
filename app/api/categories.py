from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/categories", tags=["Event Categories"])


class CategoryCreate(BaseModel):
    category_name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)


class CategoryUpdate(BaseModel):
    category_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)


@router.get("")
def list_categories(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        text("SELECT category_id, category_name, description FROM event_categories ORDER BY category_name ASC")
    ).mappings().all()
    return {"total": len(rows), "categories": [dict(r) for r in rows]}


@router.post("", status_code=201)
def create_category(
    payload: CategoryCreate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        res = db.execute(
            text("INSERT INTO event_categories (category_name, description) VALUES (:name, :description)"),
            {"name": payload.category_name.strip(), "description": payload.description},
        )
        cid = res.lastrowid
        log_audit(
            db,
            user_id=admin["user_id"],
            action="CATEGORY_CREATED",
            entity_name="event_categories",
            entity_id=cid,
            new_values={"category_name": payload.category_name.strip()},
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "Category created successfully", "category_id": cid}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Category already exists")


@router.put("/{category_id}")
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("SELECT * FROM event_categories WHERE category_id = :id"),
        {"id": category_id},
    ).mappings().first()
    if not existing:
        raise HTTPException(status_code=404, detail="Category not found")

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")
    if "category_name" in changes and changes["category_name"] is not None:
        changes["category_name"] = changes["category_name"].strip()

    updates = {k: v for k, v in changes.items() if k in {"category_name", "description"}}
    set_clause = ", ".join(f"{k} = :{k}" for k in updates)
    try:
        db.execute(
            text(f"UPDATE event_categories SET {set_clause} WHERE category_id = :id"),
            {**updates, "id": category_id},
        )
        log_audit(
            db,
            user_id=admin["user_id"],
            action="CATEGORY_UPDATED",
            entity_name="event_categories",
            entity_id=category_id,
            new_values=updates,
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "Category updated successfully", "category_id": category_id}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Category name already exists")


@router.delete("/{category_id}")
def delete_category(
    category_id: int,
    request: Request,
    admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    in_use = db.execute(
        text("SELECT 1 FROM events WHERE category_id = :id LIMIT 1"),
        {"id": category_id},
    ).first()
    if in_use:
        raise HTTPException(status_code=409, detail="Category is assigned to existing events")

    res = db.execute(
        text("DELETE FROM event_categories WHERE category_id = :id"),
        {"id": category_id},
    )
    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Category not found")

    log_audit(
        db,
        user_id=admin["user_id"],
        action="CATEGORY_DELETED",
        entity_name="event_categories",
        entity_id=category_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Category deleted successfully"}
