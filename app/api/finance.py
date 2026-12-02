from datetime import date
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_event_for_access,
    require_permission,
    require_society_permission,
)
from app.services.common import get_client_ip, log_audit

router = APIRouter(prefix="/finance", tags=["Budgets & Expenses"])


class BudgetUpsert(BaseModel):
    approved_amount: Decimal = Field(ge=0)
    currency: str = Field(default="PKR", min_length=3, max_length=3)
    notes: Optional[str] = Field(default=None, max_length=255)


class ExpenseCreate(BaseModel):
    event_id: int
    expense_title: str = Field(min_length=2, max_length=150)
    amount: Decimal = Field(ge=0)
    expense_date: date
    receipt_reference: Optional[str] = Field(default=None, max_length=255)


class ExpenseApprovalUpdate(BaseModel):
    approval_status: Literal["APPROVED", "REJECTED"]


@router.get("/events/{event_id}/budget")
def get_event_budget(
    event_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_for_access(db, event_id)
    require_society_permission(db, current_user, "FINANCE_MANAGE", event["society_id"])

    budget = db.execute(
        text("""
            SELECT b.*, u.full_name AS approved_by_name
            FROM event_budgets b
            LEFT JOIN users u ON u.user_id = b.approved_by
            WHERE b.event_id = :event_id
        """),
        {"event_id": event_id},
    ).mappings().first()

    totals = db.execute(
        text("""
            SELECT
                COALESCE(SUM(CASE WHEN approval_status = 'APPROVED' THEN amount ELSE 0 END), 0) AS approved_expenses,
                COALESCE(SUM(CASE WHEN approval_status = 'PENDING' THEN amount ELSE 0 END), 0) AS pending_expenses
            FROM expenses
            WHERE event_id = :event_id
        """),
        {"event_id": event_id},
    ).mappings().first()

    budget_dict = dict(budget) if budget else None
    approved_amt = float(budget_dict["approved_amount"]) if budget_dict else 0.0
    approved_exp = float(totals["approved_expenses"])

    return {
        "event_id": event_id,
        "event_title": event["title"],
        "budget": budget_dict,
        "approved_expenses": approved_exp,
        "pending_expenses": float(totals["pending_expenses"]),
        "remaining_budget": approved_amt - approved_exp,
    }


@router.put("/events/{event_id}/budget")
def upsert_event_budget(
    event_id: int,
    payload: BudgetUpsert,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_for_access(db, event_id)
    require_society_permission(db, current_user, "FINANCE_MANAGE", event["society_id"])

    existing = db.execute(
        text("SELECT budget_id FROM event_budgets WHERE event_id = :event_id"),
        {"event_id": event_id},
    ).first()

    if existing:
        db.execute(
            text("""
                UPDATE event_budgets
                SET approved_amount = :amount,
                    currency = :currency,
                    approved_by = :approved_by,
                    approved_at = NOW(),
                    notes = :notes
                WHERE event_id = :event_id
            """),
            {
                "amount": payload.approved_amount,
                "currency": payload.currency.upper(),
                "approved_by": current_user["user_id"],
                "notes": payload.notes,
                "event_id": event_id,
            },
        )
        budget_id = existing.budget_id
    else:
        res = db.execute(
            text("""
                INSERT INTO event_budgets (event_id, approved_amount, currency, approved_by, approved_at, notes)
                VALUES (:event_id, :amount, :currency, :approved_by, NOW(), :notes)
            """),
            {
                "event_id": event_id,
                "amount": payload.approved_amount,
                "currency": payload.currency.upper(),
                "approved_by": current_user["user_id"],
                "notes": payload.notes,
            },
        )
        budget_id = res.lastrowid

    log_audit(
        db,
        user_id=current_user["user_id"],
        action="BUDGET_SAVED",
        entity_name="event_budgets",
        entity_id=budget_id,
        new_values={"event_id": event_id, "approved_amount": str(payload.approved_amount)},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Event budget saved", "budget_id": budget_id}


@router.get("/expenses")
def list_expenses(
    event_id: Optional[int] = Query(default=None),
    approval_status: str = Query(default=""),
    current_user: dict = Depends(require_permission("FINANCE_MANAGE")),
    db: Session = Depends(get_db),
):
    params: dict = {"event_id": event_id}
    scope_sql = ""

    if not current_user.get("is_admin"):
        pres_ids = current_user.get("president_society_ids", [])
        if not pres_ids:
            return {"total": 0, "expenses": []}
        placeholders = ", ".join(f":psoc_{i}" for i in range(len(pres_ids)))
        for i, sid in enumerate(pres_ids):
            params[f"psoc_{i}"] = sid
        scope_sql = f" AND e.society_id IN ({placeholders})"

    if approval_status in ("PENDING", "APPROVED", "REJECTED"):
        scope_sql += " AND ex.approval_status = :approval_status"
        params["approval_status"] = approval_status

    rows = db.execute(
        text(f"""
            SELECT
                ex.*,
                e.title AS event_title,
                e.society_id,
                s.society_name,
                u.full_name AS recorded_by_name
            FROM expenses ex
            JOIN events e ON e.event_id = ex.event_id
            LEFT JOIN societies s ON s.society_id = e.society_id
            LEFT JOIN users u ON u.user_id = ex.recorded_by
            WHERE (:event_id IS NULL OR ex.event_id = :event_id)
              {scope_sql}
            ORDER BY ex.expense_date DESC, ex.expense_id DESC
        """),
        params,
    ).mappings().all()

    return {"total": len(rows), "expenses": [dict(r) for r in rows]}


@router.post("/expenses", status_code=201)
def create_expense(
    payload: ExpenseCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_for_access(db, payload.event_id)
    require_society_permission(db, current_user, "FINANCE_MANAGE", event["society_id"])

    res = db.execute(
        text("""
            INSERT INTO expenses
                (event_id, expense_title, amount, expense_date, receipt_reference, recorded_by)
            VALUES
                (:event_id, :expense_title, :amount, :expense_date, :receipt_reference, :recorded_by)
        """),
        {
            "event_id": payload.event_id,
            "expense_title": payload.expense_title.strip(),
            "amount": payload.amount,
            "expense_date": payload.expense_date,
            "receipt_reference": payload.receipt_reference,
            "recorded_by": current_user["user_id"],
        },
    )
    eid = res.lastrowid
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="EXPENSE_RECORDED",
        entity_name="expenses",
        entity_id=eid,
        new_values={"event_id": payload.event_id, "amount": str(payload.amount)},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Expense recorded successfully", "expense_id": eid}


@router.patch("/expenses/{expense_id}/approval")
def approve_or_reject_expense(
    expense_id: int,
    payload: ExpenseApprovalUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.execute(
        text("""
            SELECT ex.*, e.society_id
            FROM expenses ex
            JOIN events e ON e.event_id = ex.event_id
            WHERE ex.expense_id = :id
        """),
        {"id": expense_id},
    ).mappings().first()

    if not existing:
        raise HTTPException(status_code=404, detail="Expense not found")

    require_society_permission(db, current_user, "FINANCE_MANAGE", existing["society_id"])

    db.execute(
        text("UPDATE expenses SET approval_status = :status WHERE expense_id = :id"),
        {"status": payload.approval_status, "id": expense_id},
    )
    log_audit(
        db,
        user_id=current_user["user_id"],
        action=f"EXPENSE_{payload.approval_status}",
        entity_name="expenses",
        entity_id=expense_id,
        old_values={"approval_status": existing["approval_status"]},
        new_values={"approval_status": payload.approval_status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Expense {payload.approval_status.lower()}", "approval_status": payload.approval_status}
