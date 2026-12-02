from tests.helpers import auth_headers, create_user


def test_register_verify_login_me_and_change_password(client, db_session):
    admin_id = create_user(
        db_session, "Test Admin", "test.admin@ssems.local", "ADM-001", role_name="Admin"
    )

    # Register student
    r = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "New Student",
            "email": "new.student@university.edu",
            "password": "Password123!",
            "roll_number": "ROLL-9001",
            "department": "AI",
            "program": "BS AI",
            "semester": 3,
        },
    )
    assert r.status_code == 201
    student_id = r.json()["id"]
    assert r.json()["account_status"] == "PENDING"

    # Duplicate email/roll returns 409
    r_dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dup Student",
            "email": "new.student@university.edu",
            "password": "Password123!",
            "roll_number": "ROLL-9001",
            "department": "AI",
        },
    )
    assert r_dup.status_code == 409

    # Pending user cannot login
    r_login_pending = client.post(
        "/api/v1/auth/login",
        json={"email": "new.student@university.edu", "password": "Password123!"},
    )
    assert r_login_pending.status_code == 403

    # Non-admin cannot view pending users
    student_hdr = auth_headers(student_id, "Student")
    assert client.get("/api/v1/admin/users/pending", headers=student_hdr).status_code == 403

    # Admin verifies student
    admin_hdr = auth_headers(admin_id, "Admin")
    pending = client.get("/api/v1/admin/users/pending", headers=admin_hdr)
    assert pending.status_code == 200
    assert any(u["user_id"] == student_id for u in pending.json()["users"])

    v_res = client.patch(f"/api/v1/admin/users/{student_id}/verify", headers=admin_hdr)
    assert v_res.status_code == 200

    # Verified student logs in
    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "new.student@university.edu", "password": "Password123!"},
    )
    assert r_login.status_code == 200
    tok = r_login.json()["access_token"]
    s_hdr = {"Authorization": f"Bearer {tok}"}

    # /auth/me returns full profile and permissions
    me = client.get("/api/v1/auth/me", headers=s_hdr)
    assert me.status_code == 200
    me_data = me.json()
    assert me_data["user_id"] == student_id
    assert me_data["role"] == "Student"
    assert me_data["is_admin"] is False
    assert "EVENT_BROWSE" in me_data["permissions"]
    assert me_data["student_profile"]["roll_number"] == "ROLL-9001"

    # Change password
    cp = client.post(
        "/api/v1/auth/change-password",
        headers=s_hdr,
        json={"current_password": "Password123!", "new_password": "NewPassword456!"},
    )
    assert cp.status_code == 200

    # Login with new password succeeds
    r_login2 = client.post(
        "/api/v1/auth/login",
        json={"email": "new.student@university.edu", "password": "NewPassword456!"},
    )
    assert r_login2.status_code == 200

    # Suspended user is blocked on protected endpoints
    susp = client.patch(
        f"/api/v1/admin/users/{student_id}/status",
        headers=admin_hdr,
        json={"account_status": "SUSPENDED"},
    )
    assert susp.status_code == 200
    assert client.get("/api/v1/auth/me", headers=s_hdr).status_code == 403


def test_admin_dashboard_includes_venue_name_and_admin_modules(client, db_session):
    admin_id = create_user(
        db_session, "Admin Two", "admin2@ssems.local", "ADM-002", role_name="Admin"
    )
    admin_hdr = auth_headers(admin_id, "Admin")

    dash = client.get("/api/v1/admin/dashboard", headers=admin_hdr)
    assert dash.status_code == 200
    data = dash.json()
    assert "stats" in data
    assert "upcoming_events" in data
    if data["upcoming_events"]:
        assert "venue_name" in data["upcoming_events"][0]

    # Venues & categories CRUD
    v = client.post(
        "/api/v1/venues",
        headers=admin_hdr,
        json={"venue_name": "QA Test Hall", "location_details": "Block Z", "capacity": 150},
    )
    assert v.status_code == 201
    assert client.get("/api/v1/venues", headers=admin_hdr).status_code == 200

    c = client.post(
        "/api/v1/categories",
        headers=admin_hdr,
        json={"category_name": "QA Tech Talk", "description": "Tech"},
    )
    assert c.status_code == 201
    cid = c.json()["category_id"]
    assert client.delete(f"/api/v1/categories/{cid}", headers=admin_hdr).status_code == 200

    # Audit logs accessible to Admin only
    assert client.get("/api/v1/audit", headers=admin_hdr).status_code == 200
