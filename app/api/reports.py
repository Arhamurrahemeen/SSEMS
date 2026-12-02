from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
)


def _president_society_filter(current_user: dict, alias: str, params: dict) -> str:
    if current_user.get("is_admin"):
        return ""
    pres_ids = current_user.get("president_society_ids", [])
    if not pres_ids:
        return " AND 1 = 0"
    placeholders = ", ".join(f":psoc_{i}" for i in range(len(pres_ids)))
    for i, sid in enumerate(pres_ids):
        params[f"psoc_{i}"] = sid
    return f" AND {alias}.society_id IN ({placeholders})"


@router.get("/dashboard")
def get_role_dashboard(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["user_id"]
    role = current_user["primary_role"]

    if current_user.get("is_admin"):
        stats = db.execute(text("""
            SELECT
                (SELECT COUNT(*) FROM events) AS total_events,
                (SELECT COUNT(DISTINCT user_id) FROM society_memberships WHERE membership_status = 'APPROVED') AS total_members,
                (SELECT COUNT(*) FROM societies WHERE status = 'ACTIVE') AS active_societies,
                (SELECT COUNT(*) FROM event_registrations WHERE registration_status != 'CANCELLED') AS total_registrations,
                (SELECT COUNT(*) FROM users WHERE account_status = 'PENDING') AS pending_approvals
        """)).mappings().first()

        upcoming_events = db.execute(text("""
            SELECT
                e.event_id, e.title, e.start_datetime, e.status,
                s.society_name, v.venue_name,
                COUNT(er.registration_id) AS registered
            FROM events e
            LEFT JOIN societies s ON s.society_id = e.society_id
            LEFT JOIN venues v ON v.venue_id = e.venue_id
            LEFT JOIN event_registrations er
                ON er.event_id = e.event_id AND er.registration_status = 'REGISTERED'
            WHERE e.start_datetime >= NOW()
              AND e.status IN ('PUBLISHED', 'DRAFT')
            GROUP BY e.event_id, e.title, e.start_datetime, e.status, s.society_name, v.venue_name
            ORDER BY e.start_datetime ASC
            LIMIT 5
        """)).mappings().all()

        return {
            "role": role,
            "stats": dict(stats),
            "upcoming_events": [dict(e) for e in upcoming_events],
        }

    if current_user.get("president_society_ids"):
        params: dict = {}
        soc_filter = _president_society_filter(current_user, "e", params)
        sm_filter = soc_filter.replace("e.society_id", "sm.society_id")

        total_events = db.execute(
            text(f"SELECT COUNT(*) FROM events e WHERE 1=1 {soc_filter}"), params
        ).scalar()
        total_members = db.execute(
            text(f"SELECT COUNT(DISTINCT user_id) FROM society_memberships sm WHERE membership_status = 'APPROVED' {sm_filter}"),
            params,
        ).scalar()
        pending_approvals = db.execute(
            text(f"SELECT COUNT(*) FROM society_memberships sm WHERE membership_status = 'PENDING' {sm_filter}"),
            params,
        ).scalar()
        total_registrations = db.execute(
            text(f"""
                SELECT COUNT(*)
                FROM event_registrations er
                JOIN events e ON e.event_id = er.event_id
                WHERE er.registration_status != 'CANCELLED' {soc_filter}
            """),
            params,
        ).scalar()

        upcoming_events = db.execute(
            text(f"""
                SELECT
                    e.event_id, e.title, e.start_datetime, e.status,
                    s.society_name, v.venue_name,
                    COUNT(er.registration_id) AS registered
                FROM events e
                LEFT JOIN societies s ON s.society_id = e.society_id
                LEFT JOIN venues v ON v.venue_id = e.venue_id
                LEFT JOIN event_registrations er
                    ON er.event_id = e.event_id AND er.registration_status = 'REGISTERED'
                WHERE e.start_datetime >= NOW()
                  AND e.status IN ('PUBLISHED', 'DRAFT')
                  {soc_filter}
                GROUP BY e.event_id, e.title, e.start_datetime, e.status, s.society_name, v.venue_name
                ORDER BY e.start_datetime ASC
                LIMIT 5
            """),
            params,
        ).mappings().all()

        return {
            "role": role,
            "stats": {
                "total_events": total_events,
                "total_members": total_members,
                "active_societies": len(current_user["president_society_ids"]),
                "total_registrations": total_registrations,
                "pending_approvals": pending_approvals,
            },
            "upcoming_events": [dict(e) for e in upcoming_events],
        }

    # Student or Event Team dashboard
    my_regs = db.execute(
        text("""
            SELECT COUNT(*)
            FROM event_registrations
            WHERE user_id = :user_id AND registration_status != 'CANCELLED'
        """),
        {"user_id": user_id},
    ).scalar()
    my_societies = db.execute(
        text("""
            SELECT COUNT(*)
            FROM society_memberships
            WHERE user_id = :user_id AND membership_status = 'APPROVED'
        """),
        {"user_id": user_id},
    ).scalar()
    published_events = db.execute(
        text("SELECT COUNT(*) FROM events WHERE status = 'PUBLISHED'")
    ).scalar()
    assigned_tasks = db.execute(
        text("SELECT COUNT(*) FROM event_team_assignments WHERE user_id = :user_id AND assignment_status != 'COMPLETED'"),
        {"user_id": user_id},
    ).scalar()

    upcoming_events = db.execute(text("""
        SELECT
            e.event_id, e.title, e.start_datetime, e.status,
            s.society_name, v.venue_name,
            COUNT(er.registration_id) AS registered
        FROM events e
        LEFT JOIN societies s ON s.society_id = e.society_id
        LEFT JOIN venues v ON v.venue_id = e.venue_id
        LEFT JOIN event_registrations er
            ON er.event_id = e.event_id AND er.registration_status = 'REGISTERED'
        WHERE e.start_datetime >= NOW()
          AND e.status = 'PUBLISHED'
        GROUP BY e.event_id, e.title, e.start_datetime, e.status, s.society_name, v.venue_name
        ORDER BY e.start_datetime ASC
        LIMIT 5
    """)).mappings().all()

    return {
        "role": role,
        "stats": {
            "total_events": published_events,
            "total_members": my_societies,
            "active_societies": my_societies,
            "total_registrations": my_regs,
            "pending_approvals": assigned_tasks,
        },
        "upcoming_events": [dict(e) for e in upcoming_events],
    }


@router.get("/summary")
def get_report_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("REGISTRATION_VIEW")),
):
    if current_user.get("is_admin"):
        query = text("""
            SELECT
                (SELECT COUNT(*) FROM events) AS total_events,
                (SELECT COUNT(*) FROM events WHERE status = 'PUBLISHED') AS published_events,
                (SELECT COUNT(*) FROM societies WHERE status = 'ACTIVE') AS active_societies,
                (SELECT COUNT(*) FROM society_memberships WHERE membership_status = 'APPROVED') AS total_members,
                (SELECT COUNT(*) FROM event_registrations WHERE registration_status != 'CANCELLED') AS total_registrations,
                (SELECT COUNT(*) FROM attendance WHERE attendance_status IN ('PRESENT', 'LATE')) AS total_attendance
        """)
        result = db.execute(query).mappings().first()
        return {"summary": dict(result)}

    pres_ids = current_user.get("president_society_ids", [])
    if not pres_ids:
        raise HTTPException(status_code=403, detail="Reports require Admin or President access")

    params: dict = {}
    ef = _president_society_filter(current_user, "e", params)
    sf = _president_society_filter(current_user, "sm", params)
    soc_f = _president_society_filter(current_user, "s", params)

    result = db.execute(
        text(f"""
            SELECT
                (SELECT COUNT(*) FROM events e WHERE 1=1 {ef}) AS total_events,
                (SELECT COUNT(*) FROM events e WHERE e.status = 'PUBLISHED' {ef}) AS published_events,
                (SELECT COUNT(*) FROM societies s WHERE s.status = 'ACTIVE' {soc_f}) AS active_societies,
                (SELECT COUNT(*) FROM society_memberships sm WHERE sm.membership_status = 'APPROVED' {sf}) AS total_members,
                (SELECT COUNT(*) FROM event_registrations er JOIN events e ON e.event_id = er.event_id WHERE er.registration_status != 'CANCELLED' {ef}) AS total_registrations,
                (SELECT COUNT(*) FROM attendance a JOIN event_registrations er ON er.registration_id = a.registration_id JOIN events e ON e.event_id = er.event_id WHERE a.attendance_status IN ('PRESENT', 'LATE') {ef}) AS total_attendance
        """),
        params,
    ).mappings().first()

    return {"summary": dict(result)}


@router.get("/events")
def get_event_reports(
    society_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("REGISTRATION_VIEW")),
):
    if not current_user.get("is_admin") and not current_user.get("president_society_ids"):
        raise HTTPException(status_code=403, detail="Reports require Admin or President access")

    params: dict = {"society_id": society_id}
    scope_sql = _president_society_filter(current_user, "e", params)

    results = db.execute(
        text(f"""
            SELECT
                e.event_id,
                e.title,
                e.start_datetime,
                e.end_datetime,
                e.capacity,
                e.status,
                s.society_name,
                COUNT(DISTINCT CASE WHEN er.registration_status != 'CANCELLED' THEN er.registration_id END) AS total_registrations,
                COUNT(DISTINCT CASE WHEN a.attendance_status IN ('PRESENT', 'LATE') THEN a.attendance_id END) AS total_attendance
            FROM events e
            LEFT JOIN societies s ON s.society_id = e.society_id
            LEFT JOIN event_registrations er ON er.event_id = e.event_id
            LEFT JOIN attendance a ON a.registration_id = er.registration_id
            WHERE (:society_id IS NULL OR e.society_id = :society_id)
              {scope_sql}
            GROUP BY
                e.event_id, e.title, e.start_datetime, e.end_datetime,
                e.capacity, e.status, s.society_name
            ORDER BY e.start_datetime DESC
        """),
        params,
    ).mappings().all()

    return {
        "total": len(results),
        "events": [dict(row) for row in results],
    }


@router.get("/societies")
def get_society_reports(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("REGISTRATION_VIEW")),
):
    if not current_user.get("is_admin") and not current_user.get("president_society_ids"):
        raise HTTPException(status_code=403, detail="Reports require Admin or President access")

    params: dict = {}
    scope_sql = _president_society_filter(current_user, "s", params)

    results = db.execute(
        text(f"""
            SELECT
                s.society_id,
                s.society_name,
                s.status,
                COUNT(DISTINCT e.event_id) AS total_events,
                COUNT(DISTINCT sm.membership_id) AS total_members,
                COUNT(DISTINCT CASE WHEN er.registration_status != 'CANCELLED' THEN er.registration_id END) AS total_registrations
            FROM societies s
            LEFT JOIN events e ON e.society_id = s.society_id
            LEFT JOIN society_memberships sm
                ON sm.society_id = s.society_id AND sm.membership_status = 'APPROVED'
            LEFT JOIN event_registrations er ON er.event_id = e.event_id
            WHERE 1=1 {scope_sql}
            GROUP BY s.society_id, s.society_name, s.status
            ORDER BY total_events DESC
        """),
        params,
    ).mappings().all()

    return {
        "total": len(results),
        "societies": [dict(row) for row in results],
    }


@router.get("/monthly-registrations")
def get_monthly_registrations(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("REGISTRATION_VIEW")),
):
    if not current_user.get("is_admin") and not current_user.get("president_society_ids"):
        raise HTTPException(status_code=403, detail="Reports require Admin or President access")

    params: dict = {}
    scope_sql = _president_society_filter(current_user, "e", params)

    results = db.execute(
        text(f"""
            SELECT
                DATE_FORMAT(er.registered_at, '%Y-%m') AS month,
                COUNT(*) AS total_registrations
            FROM event_registrations er
            JOIN events e ON e.event_id = er.event_id
            WHERE er.registration_status != 'CANCELLED'
              {scope_sql}
            GROUP BY DATE_FORMAT(er.registered_at, '%Y-%m')
            ORDER BY month ASC
        """),
        params,
    ).mappings().all()

    return {
        "total": len(results),
        "monthly_registrations": [dict(row) for row in results],
    }
