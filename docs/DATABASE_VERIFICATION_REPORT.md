# SSEMS — Database Verification Report (Phase 3)

**Database:** `ssems_db` (MySQL 8.0.46)  
**Pre-Seed Backup:** `backups/ssems_db_backup_20261201_213702.sql` (35,766 bytes)  
**Seeding Script:** [seed_database.py](file:///c:/Users/Ali/SSEMS/scripts/seed_database.py)  
**Verification Script:** [verify_database.py](file:///c:/Users/Ali/SSEMS/scripts/verify_database.py)  
**Backup Script:** [backup_database.py](file:///c:/Users/Ali/SSEMS/scripts/backup_database.py)  
**Demo Credentials:** [DEMO_CREDENTIALS.md](file:///c:/Users/Ali/SSEMS/docs/DEMO_CREDENTIALS.md)

---

## 1. Execution & Idempotency Verification

| Check | Result | Exit Code |
| :--- | :--- | :--- |
| Pre-seed timestamped backup (`backup_database.py`) | Created `ssems_db_backup_20261201_213702.sql` (35,766 bytes) | `0` |
| Initial Seed Run (`seed_database.py`) | Completed transactionally | `0` |
| Verification Run 1 (`verify_database.py`) | `0` integrity violations | `0` |
| Rerun Seed Idempotency Check (`seed_database.py`) | Re-executed cleanly with identical counts | `0` |
| Verification Run 2 (`verify_database.py`) | `0` integrity violations; zero duplicate records | `0` |
| Existing Data Preservation | `Dawoodian Literary Society`, all 4 original events, original 3 users, roles, permissions, venues, categories, and resources preserved intact | Verified |

---

## 2. Actual Query Results (Observed from `verify_database.py`)

### Core Entity Counts
| Metric | Count / Value |
| :--- | ---: |
| Total Societies (`ACTIVE`) | 10 |
| Total Users | 189 |
| Total Student Role Assignments | 189 |
| Total Administrators | 2 |
| Total Society Presidents | 10 |
| Total Event Team Members | 20 |
| Total Events (Aug 2026 – Jul 2027) | 80 |
| Total Society Memberships | 270 |
| Total Society Positions | 50 |
| Total Event Team Assignments | 154 |
| Total Event Registrations | 1,109 |
| Total Attendance Records | 421 |
| Total Resources | 13 |
| Total Resource Allocations | 146 |
| Total Event Budgets | 76 |
| Total Approved Budget Amount (PKR) | 3,435,000.00 |
| Total Expenses | 178 |
| Total Approved Expense Amount (PKR) | 1,255,978.57 |
| Total Guests | 15 |
| Total Event Guest Invitations | 37 |
| Total Event Feedback Entries | 124 |
| Total Notifications | 123 |
| Total Audit Logs (including `[SEEDED_DEMO]` records) | 35 |

### Events per Month (Academic Year Aug 2026 – Jul 2027)
| Month | Events |
| :--- | ---: |
| `2026-08` | 5 |
| `2026-09` | 7 |
| `2026-10` | 8 |
| `2026-11` | 7 |
| `2026-12` | 8 |
| `2027-01` | 6 |
| `2027-02` | 7 |
| `2027-03` | 8 |
| `2027-04` | 7 |
| `2027-05` | 8 |
| `2027-06` | 5 |
| `2027-07` | 4 |
| **Total** | **80** |

### Events per Society
| Society | Events |
| :--- | ---: |
| Dawoodian Literary Society *(4 original + 8 seeded)* | 12 |
| Computing Society | 8 |
| Artificial Intelligence Society | 8 |
| Robotics Society | 8 |
| Media & Photography Society | 8 |
| Debating Society | 8 |
| Entrepreneurship Society | 7 |
| Sports Society | 7 |
| Cultural Society | 7 |
| Environmental Society | 7 |
| **Total** | **80** |

### Status Distributions
- **Events (`events.status`):** `PUBLISHED`: 47 | `COMPLETED`: 26 | `CANCELLED`: 4 | `DRAFT`: 3
- **Registrations (`event_registrations.registration_status`):** `REGISTERED`: 1,036 | `CANCELLED`: 37 | `WAITLISTED`: 36
- **Attendance (`attendance.attendance_status`):** `PRESENT`: 312 | `ABSENT`: 57 | `LATE`: 35 | `EXCUSED`: 17
- **Resource Allocations (`resource_allocations.allocation_status`):** `RESERVED`: 94 | `RETURNED`: 52
- **Expenses (`expenses.approval_status`):** `APPROVED`: 125 (PKR 1,255,978.57) | `PENDING`: 50 (PKR 416,612.63) | `REJECTED`: 3 (PKR 27,888.07)

---

## 3. Relational & Business-Rule Integrity Checks

All 13 automated SQL integrity checks returned **`0` violations**:
1. `duplicate_registrations`: **0**
2. `invalid_event_dates`: **0**
3. `over_capacity_events`: **0**
4. `events_exceeding_venue_capacity`: **0**
5. `venue_time_overlaps`: **0**
6. `registrations_on_draft_or_cancelled`: **0**
7. `registrations_after_deadline`: **0**
8. `attendance_on_future_or_non_completed`: **0**
9. `invalid_resource_allocations`: **0**
10. `overallocated_reserved_resources`: **0**
11. `budget_overruns`: **0**
12. `unapproved_society_role_holders`: **0**
13. `preserved_existing_events_missing`: **0**

---

## 4. Live Role-Based API Verification

All 19 read-only ASGI checks against the populated `ssems_db` returned **`200 OK`**:
- **Admin (`admin.demo@ssems.edu.pk`):** `/admin/dashboard`, `/reports/dashboard`, `/reports/summary`, `/reports/events`, `/reports/societies`, `/reports/monthly-registrations`, `/audit`
- **President (`president.computing.society@ssems.edu.pk`):** `/reports/dashboard`, `/reports/summary`, `/reports/societies`, `/finance/expenses` (scoped to Computing Society)
- **Event Team (`team.computing.society1@ssems.edu.pk`):** `/reports/dashboard`, `/event-team/my`
- **Student (`student001@ssems.edu.pk`):** `/reports/dashboard`, `/events`, `/societies`, `/registrations/my`, `/members/my`, `/notifications`
