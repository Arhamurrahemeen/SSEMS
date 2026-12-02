from tests.helpers import auth_headers, create_society, create_user


def test_student_registration_capacity_duplicate_and_waitlist_promotion(client, db_session):
    soc_id = create_society(db_session, "QA Registration Society")
    admin_id = create_user(db_session, "Admin R", "adminr@ssems.local", "ADM-R1", role_name="Admin")
    s1 = create_user(db_session, "Student One", "s1@ssems.local", "REG-001")
    s2 = create_user(db_session, "Student Two", "s2@ssems.local", "REG-002")

    admin_hdr = auth_headers(admin_id, "Admin")
    s1_hdr = auth_headers(s1, "Student")
    s2_hdr = auth_headers(s2, "Student")

    # Draft event is hidden from Student, visible to Admin
    draft_ev = client.post(
        "/api/v1/events",
        headers=admin_hdr,
        json={
            "society_id": soc_id,
            "title": "Secret Draft Event",
            "start_datetime": "2027-05-01T10:00:00",
            "end_datetime": "2027-05-01T12:00:00",
            "capacity": 1,
            "status": "DRAFT",
        },
    ).json()["event_id"]

    s_events = client.get("/api/v1/events", headers=s1_hdr).json()["events"]
    assert all(e["event_id"] != draft_ev for e in s_events)

    # Publish event with capacity = 1
    assert (
        client.patch(
            f"/api/v1/events/{draft_ev}/status",
            headers=admin_hdr,
            json={"status": "PUBLISHED"},
        ).status_code
        == 200
    )

    # Student 1 registers -> REGISTERED
    r1 = client.post(f"/api/v1/registrations/events/{draft_ev}/register", headers=s1_hdr)
    assert r1.status_code == 200
    assert r1.json()["registration_status"] == "REGISTERED"
    reg1_id = r1.json()["registration_id"]

    # Duplicate registration blocked
    r1_dup = client.post(f"/api/v1/registrations/events/{draft_ev}/register", headers=s1_hdr)
    assert r1_dup.status_code == 400

    # Student 2 registers when full -> WAITLISTED
    r2 = client.post(f"/api/v1/registrations/events/{draft_ev}/register", headers=s2_hdr)
    assert r2.status_code == 200
    assert r2.json()["registration_status"] == "WAITLISTED"

    # Admin registration list includes roll_number and society_name
    reg_list = client.get(f"/api/v1/registrations/?event_id={draft_ev}", headers=admin_hdr)
    assert reg_list.status_code == 200
    rows = reg_list.json()["registrations"]
    assert len(rows) == 2
    assert rows[0]["society_name"] == "QA Registration Society"
    assert {row["roll_number"] for row in rows} == {"REG-001", "REG-002"}

    # Student 1 cancels -> Student 2 automatically promoted to REGISTERED
    c1 = client.patch(f"/api/v1/registrations/{reg1_id}/cancel", headers=s1_hdr)
    assert c1.status_code == 200
    assert c1.json()["promoted_user_id"] == s2

    s2_my = client.get("/api/v1/registrations/my", headers=s2_hdr).json()["registrations"]
    assert s2_my[0]["registration_status"] == "REGISTERED"

    # Student 2 submits feedback
    fb = client.post(
        f"/api/v1/feedback/events/{draft_ev}",
        headers=s2_hdr,
        json={"rating": 5, "comments": "Great event!"},
    )
    assert fb.status_code == 201
    # Duplicate feedback returns 409
    assert (
        client.post(
            f"/api/v1/feedback/events/{draft_ev}",
            headers=s2_hdr,
            json={"rating": 4, "comments": "Again"},
        ).status_code
        == 409
    )
