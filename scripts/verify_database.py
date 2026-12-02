"""Verify ssems_db population counts, distributions, and relational integrity."""

import sys
from pathlib import Path
from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.database import engine  # noqa: E402


def run_verification() -> dict:
    results: dict = {"counts": {}, "distributions": {}, "integrity_violations": {}}

    with engine.connect() as conn:
        counts_queries = {
            "total_societies": "SELECT COUNT(*) FROM societies",
            "total_users": "SELECT COUNT(*) FROM users",
            "total_students": """
                SELECT COUNT(DISTINCT u.user_id)
                FROM users u
                JOIN user_role_assignments ura ON ura.user_id = u.user_id
                JOIN roles r ON r.role_id = ura.role_id
                WHERE r.role_name = 'Student'
            """,
            "total_administrators": """
                SELECT COUNT(DISTINCT ura.user_id)
                FROM user_role_assignments ura
                JOIN roles r ON r.role_id = ura.role_id
                WHERE r.role_name = 'Admin' AND ura.society_id IS NULL
            """,
            "total_presidents": """
                SELECT COUNT(DISTINCT ura.user_id)
                FROM user_role_assignments ura
                JOIN roles r ON r.role_id = ura.role_id
                WHERE r.role_name = 'President'
            """,
            "total_event_team_members": """
                SELECT COUNT(DISTINCT ura.user_id)
                FROM user_role_assignments ura
                JOIN roles r ON r.role_id = ura.role_id
                WHERE r.role_name = 'Event Team'
            """,
            "total_events": "SELECT COUNT(*) FROM events",
            "total_memberships": "SELECT COUNT(*) FROM society_memberships",
            "total_positions": "SELECT COUNT(*) FROM society_positions",
            "total_event_team_assignments": "SELECT COUNT(*) FROM event_team_assignments",
            "total_registrations": "SELECT COUNT(*) FROM event_registrations",
            "total_attendance": "SELECT COUNT(*) FROM attendance",
            "total_resources": "SELECT COUNT(*) FROM resources",
            "total_resource_allocations": "SELECT COUNT(*) FROM resource_allocations",
            "total_budgets": "SELECT COUNT(*) FROM event_budgets",
            "total_budget_amount_pkr": "SELECT COALESCE(SUM(approved_amount), 0) FROM event_budgets",
            "total_expenses": "SELECT COUNT(*) FROM expenses",
            "total_approved_expense_amount_pkr": "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE approval_status = 'APPROVED'",
            "total_guests": "SELECT COUNT(*) FROM guests",
            "total_event_guests": "SELECT COUNT(*) FROM event_guests",
            "feedback_count": "SELECT COUNT(*) FROM event_feedback",
            "notification_count": "SELECT COUNT(*) FROM notifications",
            "audit_log_count": "SELECT COUNT(*) FROM audit_logs",
        }

        for k, sql in counts_queries.items():
            val = conn.execute(text(sql)).scalar()
            results["counts"][k] = float(val) if "pkr" in k else int(val)

        results["distributions"]["events_per_month"] = [
            dict(r)
            for r in conn.execute(text("""
                SELECT DATE_FORMAT(start_datetime, '%Y-%m') AS month, COUNT(*) AS total
                FROM events
                GROUP BY DATE_FORMAT(start_datetime, '%Y-%m')
                ORDER BY month ASC
            """)).mappings()
        ]

        results["distributions"]["events_per_society"] = [
            dict(r)
            for r in conn.execute(text("""
                SELECT s.society_name, COUNT(e.event_id) AS total
                FROM societies s
                LEFT JOIN events e ON e.society_id = s.society_id
                GROUP BY s.society_id, s.society_name
                ORDER BY s.society_id ASC
            """)).mappings()
        ]

        results["distributions"]["event_status"] = [
            dict(r)
            for r in conn.execute(text("""
                SELECT status, COUNT(*) AS total FROM events GROUP BY status ORDER BY status
            """)).mappings()
        ]

        results["distributions"]["registration_status"] = [
            dict(r)
            for r in conn.execute(text("""
                SELECT registration_status, COUNT(*) AS total
                FROM event_registrations
                GROUP BY registration_status
                ORDER BY registration_status
            """)).mappings()
        ]

        results["distributions"]["attendance_status"] = [
            dict(r)
            for r in conn.execute(text("""
                SELECT attendance_status, COUNT(*) AS total
                FROM attendance
                GROUP BY attendance_status
                ORDER BY attendance_status
            """)).mappings()
        ]

        results["distributions"]["resource_allocations_status"] = [
            dict(r)
            for r in conn.execute(text("""
                SELECT allocation_status, COUNT(*) AS total
                FROM resource_allocations
                GROUP BY allocation_status
                ORDER BY allocation_status
            """)).mappings()
        ]

        results["distributions"]["expenses_status"] = [
            dict(r)
            for r in conn.execute(text("""
                SELECT approval_status, COUNT(*) AS total, COALESCE(SUM(amount), 0) AS total_pkr
                FROM expenses
                GROUP BY approval_status
                ORDER BY approval_status
            """)).mappings()
        ]

        integrity_queries = {
            "duplicate_registrations": """
                SELECT COUNT(*) FROM (
                    SELECT event_id, user_id, COUNT(*) AS c
                    FROM event_registrations
                    GROUP BY event_id, user_id
                    HAVING c > 1
                ) dup
            """,
            "invalid_event_dates": """
                SELECT COUNT(*) FROM events
                WHERE end_datetime <= start_datetime
                   OR (registration_deadline IS NOT NULL AND registration_deadline > start_datetime)
            """,
            "over_capacity_events": """
                SELECT COUNT(*) FROM (
                    SELECT e.event_id
                    FROM events e
                    LEFT JOIN event_registrations er
                      ON er.event_id = e.event_id AND er.registration_status = 'REGISTERED'
                    GROUP BY e.event_id, e.capacity
                    HAVING COUNT(er.registration_id) > e.capacity
                ) oc
            """,
            "events_exceeding_venue_capacity": """
                SELECT COUNT(*) FROM events e
                JOIN venues v ON v.venue_id = e.venue_id
                WHERE e.capacity > v.capacity
            """,
            "venue_time_overlaps": """
                SELECT COUNT(*) FROM events e1
                JOIN events e2
                  ON e1.event_id < e2.event_id
                 AND e1.venue_id = e2.venue_id
                 AND e1.status IN ('DRAFT', 'PUBLISHED', 'COMPLETED')
                 AND e2.status IN ('DRAFT', 'PUBLISHED', 'COMPLETED')
                 AND e1.start_datetime < e2.end_datetime
                 AND e1.end_datetime > e2.start_datetime
            """,
            "registrations_on_draft_or_cancelled": """
                SELECT COUNT(*) FROM event_registrations er
                JOIN events e ON e.event_id = er.event_id
                WHERE e.status IN ('DRAFT', 'CANCELLED')
            """,
            "registrations_after_deadline": """
                SELECT COUNT(*) FROM event_registrations er
                JOIN events e ON e.event_id = er.event_id
                WHERE e.registration_deadline IS NOT NULL
                  AND er.registered_at > e.registration_deadline
            """,
            "attendance_on_future_or_non_completed": """
                SELECT COUNT(*) FROM attendance a
                JOIN event_registrations er ON er.registration_id = a.registration_id
                JOIN events e ON e.event_id = er.event_id
                WHERE e.status != 'COMPLETED'
                   OR er.registration_status != 'REGISTERED'
                   OR e.start_datetime > '2026-12-01 23:59:59'
            """,
            "invalid_resource_allocations": """
                SELECT COUNT(*) FROM resource_allocations ra
                JOIN events e ON e.event_id = ra.event_id
                WHERE ra.allocation_end <= ra.allocation_start
                   OR ra.allocation_start < e.start_datetime
                   OR ra.allocation_end > e.end_datetime
                   OR ra.quantity <= 0
            """,
            "overallocated_reserved_resources": """
                SELECT COUNT(*) FROM (
                    SELECT ra1.allocation_id
                    FROM resource_allocations ra1
                    JOIN resources r ON r.resource_id = ra1.resource_id
                    JOIN resource_allocations ra2
                      ON ra2.resource_id = ra1.resource_id
                     AND ra2.allocation_status = 'RESERVED'
                     AND ra2.allocation_start < ra1.allocation_end
                     AND ra2.allocation_end > ra1.allocation_start
                    WHERE ra1.allocation_status = 'RESERVED'
                    GROUP BY ra1.allocation_id, r.quantity_available
                    HAVING SUM(ra2.quantity) > r.quantity_available
                ) oa
            """,
            "budget_overruns": """
                SELECT COUNT(*) FROM (
                    SELECT eb.event_id
                    FROM event_budgets eb
                    LEFT JOIN expenses ex
                      ON ex.event_id = eb.event_id AND ex.approval_status = 'APPROVED'
                    GROUP BY eb.event_id, eb.approved_amount
                    HAVING COALESCE(SUM(ex.amount), 0) > eb.approved_amount
                ) bo
            """,
            "unapproved_society_role_holders": """
                SELECT COUNT(*) FROM user_role_assignments ura
                JOIN roles r ON r.role_id = ura.role_id
                LEFT JOIN society_memberships sm
                  ON sm.user_id = ura.user_id
                 AND sm.society_id = ura.society_id
                 AND sm.membership_status = 'APPROVED'
                WHERE r.role_name IN ('President', 'Event Team')
                  AND (ura.society_id IS NULL OR sm.membership_id IS NULL)
            """,
            "preserved_existing_events_missing": """
                SELECT 4 - COUNT(*) FROM events
                WHERE title IN (
                    'Open Mic Evening 2026-27',
                    'Creative Writing Workshop',
                    'Inter-Society Quiz Championship',
                    'Bazm eAdab'
                )
            """,
        }

        for k, sql in integrity_queries.items():
            results["integrity_violations"][k] = int(conn.execute(text(sql)).scalar())

    return results


if __name__ == "__main__":
    data = run_verification()
    print("=== COUNTS ===")
    for k, v in data["counts"].items():
        print(f"  {k}: {v}")
    print("\n=== DISTRIBUTIONS ===")
    for k, rows in data["distributions"].items():
        print(f"  {k}: {rows}")
    print("\n=== INTEGRITY VIOLATIONS (ALL MUST BE 0) ===")
    any_fail = False
    for k, v in data["integrity_violations"].items():
        print(f"  {k}: {v}")
        if v != 0:
            any_fail = True
    if any_fail:
        sys.exit(1)
    print("\nALL INTEGRITY CHECKS PASSED (0 violations).")
