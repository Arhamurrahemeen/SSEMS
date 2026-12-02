from tests.helpers import auth_headers, create_society, create_user


def test_resources_duplicate_409_allocation_overlap_and_reports(client, db_session):
    soc_id = create_society(db_session, "QA Resource Society")
    admin_id = create_user(db_session, "Admin Res", "adminres@ssems.local", "ADM-RES1", role_name="Admin")
    s1 = create_user(db_session, "Stud R1", "sr1@ssems.local", "SR-001")
    s2 = create_user(db_session, "Stud R2", "sr2@ssems.local", "SR-002")

    admin_hdr = auth_headers(admin_id, "Admin")
    s1_hdr = auth_headers(s1, "Student")
    s2_hdr = auth_headers(s2, "Student")

    # Create resource with quantity 4
    res = client.post(
        "/api/v1/resources",
        headers=admin_hdr,
        json={
            "resource_name": "QA Portable PA System",
            "resource_type": "Audio",
            "quantity_total": 4,
            "quantity_available": 4,
        },
    )
    assert res.status_code == 201
    resource_id = res.json()["resource_id"]

    # Duplicate resource name returns 409 (not 500)
    dup_res = client.post(
        "/api/v1/resources",
        headers=admin_hdr,
        json={
            "resource_name": "QA Portable PA System",
            "quantity_total": 2,
        },
    )
    assert dup_res.status_code == 409

    # Create venue with capacity 50
    v_id = client.post(
        "/api/v1/venues",
        headers=admin_hdr,
        json={"venue_name": "QA Venue 50", "location_details": "East Wing", "capacity": 50},
    ).json()["venue_id"]

    # Event capacity > venue capacity rejected
    over_cap = client.post(
        "/api/v1/events",
        headers=admin_hdr,
        json={
            "society_id": soc_id,
            "venue_id": v_id,
            "title": "Too Big",
            "start_datetime": "2027-06-01T10:00:00",
            "end_datetime": "2027-06-01T14:00:00",
            "capacity": 100,
            "status": "PUBLISHED",
        },
    )
    assert over_cap.status_code == 400

    ev1 = client.post(
        "/api/v1/events",
        headers=admin_hdr,
        json={
            "society_id": soc_id,
            "venue_id": v_id,
            "title": "Morning Event",
            "start_datetime": "2027-06-01T10:00:00",
            "end_datetime": "2027-06-01T14:00:00",
            "capacity": 40,
            "status": "PUBLISHED",
        },
    ).json()["event_id"]

    # Overlapping venue booking returns 409
    overlap_ev = client.post(
        "/api/v1/events",
        headers=admin_hdr,
        json={
            "society_id": soc_id,
            "venue_id": v_id,
            "title": "Conflicting Event",
            "start_datetime": "2027-06-01T12:00:00",
            "end_datetime": "2027-06-01T15:00:00",
            "capacity": 40,
            "status": "PUBLISHED",
        },
    )
    assert overlap_ev.status_code == 409

    # Non-overlapping event succeeds
    ev2 = client.post(
        "/api/v1/events",
        headers=admin_hdr,
        json={
            "society_id": soc_id,
            "venue_id": v_id,
            "title": "Afternoon Event",
            "start_datetime": "2027-06-01T15:00:00",
            "end_datetime": "2027-06-01T18:00:00",
            "capacity": 40,
            "status": "PUBLISHED",
        },
    ).json()["event_id"]

    # Allocate 3 units to ev1 (10:00-12:00)
    a1 = client.post(
        "/api/v1/resources/allocations",
        headers=admin_hdr,
        json={
            "resource_id": resource_id,
            "event_id": ev1,
            "quantity": 3,
            "allocation_start": "2027-06-01T10:00:00",
            "allocation_end": "2027-06-01T12:00:00",
        },
    )
    assert a1.status_code == 201
    alloc1_id = a1.json()["allocation_id"]

    # Overlapping allocation of 2 units (3+2=5 > 4) fails
    a_fail = client.post(
        "/api/v1/resources/allocations",
        headers=admin_hdr,
        json={
            "resource_id": resource_id,
            "event_id": ev1,
            "quantity": 2,
            "allocation_start": "2027-06-01T11:00:00",
            "allocation_end": "2027-06-01T13:00:00",
        },
    )
    assert a_fail.status_code == 400

    # Non-overlapping allocation of 3 units to ev2 (15:00-17:00) succeeds
    a2 = client.post(
        "/api/v1/resources/allocations",
        headers=admin_hdr,
        json={
            "resource_id": resource_id,
            "event_id": ev2,
            "quantity": 3,
            "allocation_start": "2027-06-01T15:00:00",
            "allocation_end": "2027-06-01T17:00:00",
        },
    )
    assert a2.status_code == 201

    # Return alloc1
    assert (
        client.patch(
            f"/api/v1/resources/allocations/{alloc1_id}/status",
            headers=admin_hdr,
            json={"allocation_status": "RETURNED"},
        ).status_code
        == 200
    )

    # Reports exclude CANCELLED registrations and ABSENT attendance
    r1 = client.post(f"/api/v1/registrations/events/{ev1}/register", headers=s1_hdr).json()
    r2 = client.post(f"/api/v1/registrations/events/{ev1}/register", headers=s2_hdr).json()
    client.put(
        f"/api/v1/registrations/attendance/{r1['registration_id']}",
        headers=admin_hdr,
        json={"attendance_status": "PRESENT"},
    )
    client.put(
        f"/api/v1/registrations/attendance/{r2['registration_id']}",
        headers=admin_hdr,
        json={"attendance_status": "ABSENT"},
    )
    client.patch(f"/api/v1/registrations/{r2['registration_id']}/cancel", headers=s2_hdr)

    rep = client.get(f"/api/v1/reports/events?society_id={soc_id}", headers=admin_hdr)
    assert rep.status_code == 200
    ev1_rep = next(e for e in rep.json()["events"] if e["event_id"] == ev1)
    assert ev1_rep["total_registrations"] == 1
    assert ev1_rep["total_attendance"] == 1
