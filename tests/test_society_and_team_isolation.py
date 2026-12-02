from sqlalchemy import text
from tests.helpers import auth_headers, create_society, create_user


def test_president_society_isolation_and_member_roles(client, db_session):
    soc_a = create_society(db_session, "QA Society Alpha")
    soc_b = create_society(db_session, "QA Society Beta")

    pres_a = create_user(
        db_session, "President A", "pres.a@ssems.local", "PRES-A1", role_name="President", society_id=soc_a
    )
    student_x = create_user(db_session, "Student X", "stud.x@ssems.local", "STU-X1")
    pres_a_hdr = auth_headers(pres_a, "President")
    stud_x_hdr = auth_headers(student_x, "Student")

    # President A can create & publish event in Society A
    ev_a = client.post(
        "/api/v1/events",
        headers=pres_a_hdr,
        json={
            "society_id": soc_a,
            "title": "Alpha Orientation",
            "start_datetime": "2027-03-01T10:00:00",
            "end_datetime": "2027-03-01T12:00:00",
            "capacity": 50,
            "status": "PUBLISHED",
        },
    )
    assert ev_a.status_code == 201
    event_a_id = ev_a.json()["event_id"]

    # President A CANNOT create event in Society B
    ev_b = client.post(
        "/api/v1/events",
        headers=pres_a_hdr,
        json={
            "society_id": soc_b,
            "title": "Unauthorized Beta Event",
            "start_datetime": "2027-03-02T10:00:00",
            "end_datetime": "2027-03-02T12:00:00",
            "capacity": 50,
            "status": "DRAFT",
        },
    )
    assert ev_b.status_code == 403

    # Student applies to Society A -> President A approves -> assigns Event Team -> verifies member detail includes society_roles
    app_res = client.post("/api/v1/members/apply", headers=stud_x_hdr, json={"society_id": soc_a})
    assert app_res.status_code == 201
    mem_id = app_res.json()["membership_id"]

    # President A cannot view members of Society B
    assert client.get(f"/api/v1/members?society_id={soc_b}", headers=pres_a_hdr).status_code == 403

    # Approve member
    assert (
        client.patch(
            f"/api/v1/members/{mem_id}/status",
            headers=pres_a_hdr,
            json={"membership_status": "APPROVED"},
        ).status_code
        == 200
    )

    # Assign Event Team role (President allowed), but cannot assign President role
    assert (
        client.patch(
            f"/api/v1/members/{mem_id}/role",
            headers=pres_a_hdr,
            json={"role_name": "President"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/members/{mem_id}/role",
            headers=pres_a_hdr,
            json={"role_name": "Event Team"},
        ).status_code
        == 200
    )

    detail = client.get(f"/api/v1/members/{mem_id}", headers=pres_a_hdr)
    assert detail.status_code == 200
    assert "Event Team" in (detail.json()["society_roles"] or "")

    # Finance budget & expense scoped to Society A
    b_res = client.put(
        f"/api/v1/finance/events/{event_a_id}/budget",
        headers=pres_a_hdr,
        json={"approved_amount": 15000, "currency": "PKR", "notes": "Stage & sound"},
    )
    assert b_res.status_code == 200
    ex_res = client.post(
        "/api/v1/finance/expenses",
        headers=pres_a_hdr,
        json={
            "event_id": event_a_id,
            "expense_title": "Banners",
            "amount": 3500,
            "expense_date": "2027-02-28",
        },
    )
    assert ex_res.status_code == 201
    ex_id = ex_res.json()["expense_id"]
    assert (
        client.patch(
            f"/api/v1/finance/expenses/{ex_id}/approval",
            headers=pres_a_hdr,
            json={"approval_status": "APPROVED"},
        ).status_code
        == 200
    )
    b_get = client.get(f"/api/v1/finance/events/{event_a_id}/budget", headers=pres_a_hdr)
    assert b_get.status_code == 200
    assert b_get.json()["remaining_budget"] == 11500.0


def test_event_team_assigned_event_access_and_attendance(client, db_session):
    soc_a = create_society(db_session, "QA Society Team")
    admin_id = create_user(db_session, "Admin T", "admint@ssems.local", "ADM-T1", role_name="Admin")
    pres_id = create_user(
        db_session, "Pres T", "prest@ssems.local", "PRE-T1", role_name="President", society_id=soc_a
    )
    team_user = create_user(
        db_session, "Team U", "teamu@ssems.local", "TEA-U1", role_name="Event Team", society_id=soc_a
    )
    attendee = create_user(db_session, "Attendee", "att@ssems.local", "ATT-001")

    # Make team_user an approved member of soc_a
    db_session.execute(
        text("INSERT INTO society_memberships (society_id, user_id, membership_status) VALUES (:s, :u, 'APPROVED')"),
        {"s": soc_a, "u": team_user},
    )
    db_session.commit()

    pres_hdr = auth_headers(pres_id, "President")
    team_hdr = auth_headers(team_user, "Event Team")
    att_hdr = auth_headers(attendee, "Student")
    admin_hdr = auth_headers(admin_id, "Admin")

    ev1 = client.post(
        "/api/v1/events",
        headers=pres_hdr,
        json={
            "society_id": soc_a,
            "title": "Team Assigned Event",
            "start_datetime": "2027-04-01T10:00:00",
            "end_datetime": "2027-04-01T13:00:00",
            "capacity": 30,
            "status": "PUBLISHED",
        },
    ).json()["event_id"]

    ev2 = client.post(
        "/api/v1/events",
        headers=pres_hdr,
        json={
            "society_id": soc_a,
            "title": "Unassigned Event",
            "start_datetime": "2027-04-02T10:00:00",
            "end_datetime": "2027-04-02T13:00:00",
            "capacity": 30,
            "status": "PUBLISHED",
        },
    ).json()["event_id"]

    # Assign team_user to ev1 only
    task_res = client.post(
        f"/api/v1/event-team/events/{ev1}",
        headers=pres_hdr,
        json={"user_id": team_user, "task_title": "Check-in Desk"},
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["assignment_id"]

    # Student registers for ev1
    reg_res = client.post(f"/api/v1/registrations/events/{ev1}/register", headers=att_hdr)
    assert reg_res.status_code == 201 or reg_res.status_code == 200
    reg_id = reg_res.json()["registration_id"]

    # Event Team CAN access ev1 attendance & registrations (with roll_number!)
    att_list = client.get(f"/api/v1/registrations/events/{ev1}/attendance", headers=team_hdr)
    assert att_list.status_code == 200
    assert att_list.json()["attendance"][0]["roll_number"] == "ATT-001"

    mark = client.put(
        f"/api/v1/registrations/attendance/{reg_id}",
        headers=team_hdr,
        json={"attendance_status": "PRESENT", "remarks": "On time"},
    )
    assert mark.status_code == 200

    # Verify marked_at was populated on INSERT
    att_after = client.get(f"/api/v1/registrations/events/{ev1}/attendance", headers=admin_hdr)
    assert att_after.json()["attendance"][0]["marked_at"] is not None

    # Event Team CANNOT access unassigned ev2 attendance or create events
    assert client.get(f"/api/v1/registrations/events/{ev2}/attendance", headers=team_hdr).status_code == 403
    assert (
        client.post(
            "/api/v1/events",
            headers=team_hdr,
            json={
                "society_id": soc_a,
                "title": "Forbidden",
                "start_datetime": "2027-04-03T10:00:00",
                "end_datetime": "2027-04-03T12:00:00",
                "capacity": 10,
            },
        ).status_code
        == 403
    )

    # Event Team updates own task status
    assert (
        client.patch(
            f"/api/v1/event-team/{task_id}/status",
            headers=team_hdr,
            json={"assignment_status": "COMPLETED"},
        ).status_code
        == 200
    )
