from sqlalchemy import text
from app.core.security import create_access_token, hash_password


def create_user(
    db,
    full_name: str,
    email: str,
    roll_number: str,
    role_name: str = "Student",
    society_id: int | None = None,
    account_status: str = "VERIFIED",
    password: str = "TestPass123!",
) -> int:
    res = db.execute(
        text("""
            INSERT INTO users (full_name, email, password_hash, account_status)
            VALUES (:full_name, :email, :password_hash, :account_status)
        """),
        {
            "full_name": full_name,
            "email": email.lower(),
            "password_hash": hash_password(password),
            "account_status": account_status,
        },
    )
    user_id = res.lastrowid

    db.execute(
        text("""
            INSERT INTO student_profiles (user_id, roll_number, department, program, semester)
            VALUES (:user_id, :roll_number, 'Computer Science', 'BS CS', 4)
        """),
        {"user_id": user_id, "roll_number": roll_number},
    )

    student_role_id = db.execute(
        text("SELECT role_id FROM roles WHERE role_name = 'Student'")
    ).scalar()
    db.execute(
        text("INSERT INTO user_role_assignments (user_id, role_id, society_id) VALUES (:uid, :rid, NULL)"),
        {"uid": user_id, "rid": student_role_id},
    )

    if role_name != "Student":
        role_id = db.execute(
            text("SELECT role_id FROM roles WHERE role_name = :name"),
            {"name": role_name},
        ).scalar()
        db.execute(
            text("INSERT INTO user_role_assignments (user_id, role_id, society_id) VALUES (:uid, :rid, :sid)"),
            {"uid": user_id, "rid": role_id, "sid": society_id},
        )

    db.commit()
    return user_id


def auth_headers(user_id: int, role: str = "Student") -> dict:
    token = create_access_token({"sub": str(user_id), "role": role})
    return {"Authorization": f"Bearer {token}"}


def create_society(db, name: str, status: str = "ACTIVE") -> int:
    res = db.execute(
        text("INSERT INTO societies (society_name, description, status) VALUES (:name, 'Test society', :status)"),
        {"name": name, "status": status},
    )
    db.commit()
    return res.lastrowid
