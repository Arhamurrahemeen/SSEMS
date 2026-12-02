from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    ChangePasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services.common import log_audit, get_client_ip

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    email = str(user.email).lower().strip()
    try:
        with db.begin():
            role_id = db.execute(
                text("SELECT role_id FROM roles WHERE role_name = 'Student'")
            ).scalar_one_or_none()

            if role_id is None:
                raise HTTPException(
                    status_code=500,
                    detail="Student role is missing from database",
                )

            result = db.execute(
                text("""
                    INSERT INTO users
                    (full_name, email, password_hash, phone, account_status)
                    VALUES
                    (:full_name, :email, :password_hash, :phone, 'PENDING')
                """),
                {
                    "full_name": user.full_name.strip(),
                    "email": email,
                    "password_hash": hash_password(user.password),
                    "phone": user.phone,
                },
            )

            user_id = result.lastrowid

            db.execute(
                text("""
                    INSERT INTO student_profiles
                    (user_id, roll_number, department, program, semester, batch_year)
                    VALUES
                    (:user_id, :roll_number, :department, :program, :semester, :batch_year)
                """),
                {
                    "user_id": user_id,
                    "roll_number": user.roll_number.strip(),
                    "department": user.department.strip(),
                    "program": user.program,
                    "semester": user.semester,
                    "batch_year": user.batch_year,
                },
            )

            db.execute(
                text("""
                    INSERT INTO user_role_assignments (user_id, role_id)
                    VALUES (:user_id, :role_id)
                """),
                {
                    "user_id": user_id,
                    "role_id": role_id,
                },
            )

            log_audit(
                db,
                user_id=user_id,
                action="USER_REGISTERED",
                entity_name="users",
                entity_id=user_id,
                new_values={"email": email, "roll_number": user.roll_number.strip()},
                ip_address=get_client_ip(request),
            )

    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Email or roll number is already registered",
        )

    return {
        "id": user_id,
        "full_name": user.full_name.strip(),
        "email": email,
        "role": "Student",
        "account_status": "PENDING",
    }


@router.post("/login", response_model=TokenResponse)
def login(user: LoginRequest, request: Request, db: Session = Depends(get_db)):
    account = db.execute(
        text("""
            SELECT
                u.user_id,
                u.full_name,
                u.email,
                u.password_hash,
                u.account_status,
                r.role_name
            FROM users u
            JOIN user_role_assignments ura
                ON ura.user_id = u.user_id
            JOIN roles r
                ON r.role_id = ura.role_id
            WHERE u.email = :email
            ORDER BY CASE
                 WHEN r.role_name = 'Admin' THEN 0
                 WHEN r.role_name = 'President' THEN 1
                 WHEN r.role_name = 'Event Team' THEN 2
                 ELSE 3
              END, ura.assignment_id
            LIMIT 1
        """),
        {"email": str(user.email).lower().strip()},
    ).mappings().first()

    if not account or not verify_password(
        user.password, account["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    if account["account_status"] != "VERIFIED":
        raise HTTPException(
            status_code=403,
            detail=f"Account is {account['account_status']}. Please contact an administrator.",
        )

    token = create_access_token({
        "sub": str(account["user_id"]),
        "role": account["role_name"],
    })

    log_audit(
        db,
        user_id=account["user_id"],
        action="USER_LOGIN",
        entity_name="users",
        entity_id=account["user_id"],
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
    }


@router.get("/me")
def get_me(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.execute(
        text("""
            SELECT roll_number, department, program, semester, batch_year
            FROM student_profiles
            WHERE user_id = :user_id
        """),
        {"user_id": current_user["user_id"]},
    ).mappings().first()

    return {
        "user_id": current_user["user_id"],
        "full_name": current_user["full_name"],
        "email": current_user["email"],
        "phone": current_user["phone"],
        "account_status": current_user["account_status"],
        "role": current_user["primary_role"],
        "is_admin": current_user["is_admin"],
        "roles": current_user["roles"],
        "president_society_ids": current_user["president_society_ids"],
        "event_team_society_ids": current_user["event_team_society_ids"],
        "permissions": current_user["permissions"],
        "student_profile": dict(profile) if profile else None,
    }


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.execute(
        text("SELECT password_hash FROM users WHERE user_id = :user_id"),
        {"user_id": current_user["user_id"]},
    ).mappings().first()

    if not row or not verify_password(payload.current_password, row["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=400, detail="New password must differ from current password")

    db.execute(
        text("UPDATE users SET password_hash = :password_hash WHERE user_id = :user_id"),
        {
            "password_hash": hash_password(payload.new_password),
            "user_id": current_user["user_id"],
        },
    )
    log_audit(
        db,
        user_id=current_user["user_id"],
        action="PASSWORD_CHANGED",
        entity_name="users",
        entity_id=current_user["user_id"],
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {"message": "Password changed successfully"}
