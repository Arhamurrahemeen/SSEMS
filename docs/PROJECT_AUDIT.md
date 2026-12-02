# SSEMS — Phase 1: Complete Project Audit

**Project:** Student Society & Event Management System (SSEMS)  
**Audit Date:** 2026-12-01  
**Workspace:** `c:\Users\Ali\SSEMS`  
**Stack Verified:** React 19.3.1 + Vite 6.4.6 (Frontend) | Python + FastAPI 0.163.0 + SQLAlchemy 2.1.9 + PyMySQL 1.2.4 (Backend) | MySQL 8.0.46 (`ssems_db`) | PyJWT 2.15.1 + pwdlib/Argon2 (Auth)  
**API Prefix:** `/api/v1`

> **Audit Integrity Note:** Every finding below was verified directly against workspace source files, `.venv` package metadata, `ssems_schema.sql`, live MySQL `ssems_db` inspection, read-only ASGI smoke tests across all endpoints, and `npm run lint` / `npm run build` execution. No credentials or secrets are disclosed.

---

## 1. Workspace & Architecture Summary

### Actual Folder Structure
```text
SSEMS/
├── .env                          # Local config (13 keys; includes unused ORDS_* keys)
├── .gitignore                    # Ignores .env, .venv/, __pycache__/, *.py[cod]
├── .venv/                        # Python virtualenv (no requirements.txt / pyproject.toml)
├── ssems_schema.sql              # MySQL 8.0.46 DDL dump (24 tables, 0 routines/triggers)
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI app, CORS, 8 routers under /api/v1, / and /health
│   ├── api/
│   │   ├── admin.py              # Pending user approval & admin dashboard stats
│   │   ├── auth.py               # Register & login
│   │   ├── events.py             # Events CRUD + options + status
│   │   ├── members.py            # Society membership & role assignment
│   │   ├── registrations.py      # Event registrations & attendance
│   │   ├── reports.py            # Summary, event, society, monthly registration reports
│   │   ├── resources.py          # Resource inventory & allocations
│   │   └── societies.py          # Societies CRUD + status
│   ├── core/
│   │   ├── config.py             # Pydantic BaseSettings
│   │   ├── database.py           # SQLAlchemy engine, SessionLocal, Base, get_db()
│   │   ├── dependencies.py       # get_current_user, require_permission (unused), require_admin
│   │   └── security.py           # Argon2 hashing, HS256 JWT encode/decode
│   ├── db/                       # EMPTY
│   ├── models/                   # EMPTY (no SQLAlchemy ORM models defined)
│   ├── schemas/
│   │   └── auth.py               # Auth request/response Pydantic models only
│   └── services/                 # EMPTY
└── frontend/
    ├── eslint.config.js
    ├── index.html                # Title still "frontend"
    ├── package.json              # react 19.3.1, lucide-react 1.81.0, vite 6.4.6
    ├── README.md                 # Default Vite template README
    ├── vite.config.js
    ├── dist/                     # Built bundle
    └── src/
        ├── App.css               # 407 lines (filters, tables, modals)
        ├── App.jsx               # 3,622-line monolith containing all views & modals
        ├── api.js                # 299 lines (fetch wrapper + endpoint functions)
        ├── index.css             # 124 lines (layout, sidebar, dashboard styling)
        └── main.jsx
```

---

## 2. Module Status Breakdown

### A. Completed Modules (Working Core, Subject to Issues Noted Below)
| Module | Backend (`app/api/`) | Frontend (`frontend/src/`) | Live Smoke Test Status |
| :--- | :--- | :--- | :--- |
| **Health & Root** | `GET /`, `GET /health` in `main.py` | N/A | `200 OK` |
| **Authentication (Core)** | `POST /auth/register`, `POST /auth/login` in `auth.py` | Login form only in `App.jsx` | Routes registered; JWT decode + `get_current_user` verified |
| **Admin Dashboard** | `GET /admin/dashboard` in `admin.py` | `Overview` tab in `App.jsx` | `200 OK` (Admin), `401` unauth, `403` Student |
| **Societies Management** | `GET/POST/PUT/PATCH` in `societies.py` (5 endpoints) | `Societies` tab + modal in `App.jsx` | `200 OK` (Admin), `403` Student |
| **Events Management** | `GET/POST/PUT/PATCH` + `/options` in `events.py` (6 endpoints) | `Events` tab + modal in `App.jsx` | `200 OK` (Admin), `403` Student |
| **Resources & Allocations** | `GET/POST/PUT/PATCH` in `resources.py` (7 endpoints) | `Resources` tab + inventory & allocation modals | `200 OK` (Admin), `403` Student |
| **Reports & Analytics** | `GET /summary`, `/events`, `/societies`, `/monthly-registrations` in `reports.py` | `Reports` tab (cards, bar list, tables) | `200 OK` (Admin), `403` Student |

### B. Incomplete Modules
| Module | What Exists | What Is Missing / Broken |
| :--- | :--- | :--- |
| **User Verification & Approvals** | Backend `GET /admin/users/pending`, `PATCH /admin/users/{id}/verify`, `PATCH /admin/users/{id}/reject` | Zero frontend UI or `api.js` calls; no user listing, suspension, password reset, or global role management |
| **Authentication & Session** | `POST /auth/register`, `POST /auth/login` | No frontend registration screen; no `GET /auth/me` profile/roles endpoint; no password change; frontend hardcodes `"Muhammad Miswan"` / `"Administrator"` |
| **Role-Based Access Control (RBAC)** | DB tables (`roles`, `permissions`, `role_permissions`, `user_role_assignments`) + `require_permission()` helper | `require_permission()` is unused; almost all endpoints hardcode `require_admin`, locking out `President`, `Event Team`, and `Student` roles |
| **Members Management** | `GET /members`, `GET /members/{id}`, `PATCH /status`, `PATCH /role` (Admin + Society President) | No student endpoint to apply/join or leave a society; no role revocation endpoint; `GET /members/{id}` omits `society_roles` |
| **Event Registrations** | `POST /events/{id}/register`, `GET /my`, `PATCH /{id}/cancel`, `GET /` (Admin) | No student UI (`getMyRegistrations` & `cancelRegistration` in `api.js` are unused); no waitlist auto-promotion; `GET /` omits `roll_number` and `society_name` |
| **Attendance Management** | `GET /events/{id}/attendance`, `PUT /attendance/{id}` (Admin only) | `Event Team` & `President` locked out (`require_admin`); `INSERT` omits `marked_at`; `GET` omits `roll_number` |
| **Frontend Navigation & Shell** | Sidebar, topbar, `Overview` + 7 management tabs | `Settings` & `Help` show placeholders; topbar search only filters dashboard upcoming events; notification bell is static |
| **ORM & Project Structure** | `Base` in `database.py`; empty `models/`, `db/`, `services/` | 100% raw `text()` SQL in routers; inline schemas in routers; no service layer; no Alembic migrations; no test suite |

### C. Missing Modules (Database Tables Exist, Zero Code & UI)
11 of the 24 tables in `ssems_db` have **zero** backend endpoints and **zero** frontend implementation:
1. **Venues Management (`venues`)** — Only read via `GET /events/options`; no CRUD or conflict detection.
2. **Event Categories Management (`event_categories`)** — Only read via `GET /events/options`; no CRUD.
3. **Society Positions (`society_positions`)** — Office-bearer tenure tracking not implemented.
4. **Student Society Membership Requests (`society_memberships` student flow)** — Students cannot apply to join or leave societies.
5. **Event Team Assignments (`event_team_assignments`)** — Task delegation to Event Team members not implemented.
6. **Event Budgets & Expenses (`event_budgets`, `expenses`)** — Financial planning, expense recording, and approval (`FINANCE_MANAGE`) not implemented.
7. **Event Feedback (`event_feedback`)** — Post-event student ratings (1–5) & comments (`FEEDBACK_VIEW`) not implemented.
8. **Guests & Event Guests (`guests`, `event_guests`)** — External speaker/guest directory and invitations not implemented.
9. **Notifications (`notifications`)** — In-app notification feed, unread count, and mark-as-read not implemented.
10. **Audit Logs (`audit_logs`)** — Activity trail recording and admin viewer (`AUDIT_VIEW`) not implemented.
11. **Student Portal Views** — Event discovery/browsing, event registration, my registrations, my society memberships, feedback submission.

---

## 3. Detailed Technical Audit

### 3.1 Database Audit (`ssems_db`)
Live MySQL 8.0.46 matches `ssems_schema.sql` (`24` tables, `0` DDL diffs).

**Live Table Row Counts:**
- Seeded/Populated (11 tables): `permissions` (14), `role_permissions` (28), `event_categories` (5), `resources` (5), `roles` (4), `events` (4), `user_role_assignments` (4), `users` (3 — all `VERIFIED`), `student_profiles` (3), `venues` (3), `societies` (1 — `Dawoodian Literary Society`).
- Empty (13 tables): `attendance`, `audit_logs`, `event_budgets`, `event_feedback`, `event_guests`, `event_registrations`, `event_team_assignments`, `expenses`, `guests`, `notifications`, `resource_allocations`, `society_memberships`, `society_positions`.
- **Triggers:** `0` | **Stored Procedures:** `0` | **Functions:** `0` | **Views:** `0`.

**Database Issues:**
1. **`NULL` Uniqueness Bypass in `user_role_assignments`**: `UNIQUE KEY uq_user_role_society (user_id, role_id, society_id)` allows duplicate global role rows when `society_id IS NULL` because MySQL treats `NULL != NULL` in unique indexes.
2. **`NULL` Uniqueness Bypass in `venues`**: `UNIQUE KEY uq_venue_name_location (venue_name, location_details)` allows duplicate venue names when `location_details IS NULL`.
3. **No Venue Double-Booking Protection**: `events` has `(venue_id, start_datetime, end_datetime)` with no overlap constraint, trigger, or service validation; `events.capacity` is not bounded by `venues.capacity`.
4. **Resource Inventory vs. Time-Windowed Allocations Mismatch**: `resources.quantity_available` is never updated when `resource_allocations` are created, released, or returned; no DB trigger or transactional sync maintains consistency.
5. **No Automatic Waitlist Promotion**: Cancelling a `REGISTERED` row in `event_registrations` does not promote the earliest `WAITLISTED` user.
6. **Seed Data / Dump Drift**: `ssems_schema.sql` contains DDL only (no `INSERT` seed script) and reflects an older state (`events AUTO_INCREMENT=3`, `resources AUTO_INCREMENT=5`) than live `ssems_db` (4 events, 5 resources). Also `societies.created_by` is `NULL` on society #1 and `student_profiles.batch_year` is `NULL` on all 3 profiles.

### 3.2 Backend & API Issues (`app/`)
1. **All 8 API routers tested via ASGI**:
   - Unauthenticated `GET` requests to protected routes correctly return `401`.
   - Admin (`user_id=3`) `GET` requests across all 17 tested endpoints return `200 OK`.
   - Student (`user_id=1`) `GET /registrations/my` returns `200 OK`, while `GET /events`, `GET /societies`, `GET /resources`, `GET /admin/dashboard` all return `403 Admin access required`.
2. **Broken RBAC / Overuse of `require_admin`**:
   - `President` and `Event Team` have explicit permissions in `role_permissions` (`EVENT_CREATE`, `EVENT_UPDATE`, `EVENT_PUBLISH`, `EVENT_BROWSE`, `REGISTRATION_VIEW`, `ATTENDANCE_MANAGE`, `RESOURCE_MANAGE`), yet `events.py`, `societies.py`, `resources.py`, `reports.py`, and the admin/staff routes in `registrations.py` all hardcode `Depends(require_admin)`.
   - `require_permission()` in `app/core/dependencies.py` is unused **and** flawed: it checks `user_role_assignments` globally without verifying `society_id` scope for society-scoped roles (`President`, `Event Team`).
   - Students cannot even list published events (`GET /events`) or active societies (`GET /societies`).
3. **API-Frontend Contract Mismatches**:
   - `GET /admin/dashboard` omits `venues.venue_name` from `upcoming_events`, causing Overview cards to always show `"Venue not listed"`.
   - `GET /members/{membership_id}` omits `society_roles`, causing the Member Details Modal to always show `—`.
   - `GET /registrations/` omits `student_profiles.roll_number` and `societies.society_name`, causing those table columns to always show `—`.
   - `GET /registrations/events/{event_id}/attendance` omits `student_profiles.roll_number`, causing that column to always show `—`.
4. **Logic & Validation Bugs**:
   - `resources.py`: `create_resource` and `update_resource` catch `IntegrityError` under `except Exception: db.rollback(); raise`, returning `500` on duplicate `resource_name` instead of `409`. `create_allocation` checks time-overlapping reservations against `quantity_available` instead of `quantity_total`, and does not reject `CANCELLED`/`COMPLETED` events.
   - `registrations.py`: `mark_attendance` omits `marked_at = CURRENT_TIMESTAMP` on `INSERT` (only sets it on `UPDATE`). `register_for_event` locks event row with `FOR UPDATE` without explicit transaction context control; `cancel_registration` does not promote waitlisted students.
   - `reports.py`: `total_registrations` in `/summary`, `/events`, `/societies`, and `/monthly-registrations` counts `CANCELLED` registrations; `total_attendance` counts `ABSENT` rows as attended.
   - `societies.py`: Uses custom regex email validator instead of `EmailStr` and does not strip `contact_email`.
   - `events.py`: No venue overlap validation, no venue capacity check, and no valid status transition enforcement on `PUT /events/{event_id}`.
   - `auth.py`: `login` selects a single arbitrary highest-priority role (`LIMIT 1`) into JWT without society scope or full role list; `get_current_user` does not attach roles.

### 3.3 Frontend Issues (`frontend/`)
1. **Linting Fails (`npm run lint` -> exit 1: 31 errors, 5 warnings)**:
   - Unused imports (`ShieldCheck`, `UserPlus` in `App.jsx`).
   - `react-hooks/set-state-in-effect` error (`App.jsx:247`, synchronous `setLoading(true)` inside `useEffect`).
   - 5 `react-hooks/exhaustive-deps` warnings (`App.jsx:265, 277, 283, 298, 312`).
   - `eslint.config.js` lacks React JSX component usage tracking, flagging used Lucide icons and helper components (`FormField`, `MessageBox`, `StatCard`, `DetailRow`, `StrictMode`, `App`) as `no-unused-vars`.
   - `npm run build` passes (production bundle compiles cleanly).
2. **Admin-Only Lockout & Hardcoded User**:
   - `App.jsx` hardcodes `"Muhammad Miswan"`, `"MM"`, and `"Administrator"` (`lines 1264-1269, 1332, 1348`).
   - On login, `App.jsx` immediately calls `getDashboard()` (`/admin/dashboard`). Any non-Admin receives `403`, which triggers `catch -> logout() -> setToken(null)` (`lines 252-257`), immediately kicking Students/Presidents/Event Team back to login.
3. **Unused APIs & Missing Screens**:
   - `api.js` exports `getMyRegistrations` and `cancelRegistration`, which are never imported or used.
   - No Sign Up / Student Registration screen (`/auth/register`).
   - No Pending Student Approvals UI (`/admin/users/pending`, `/verify`, `/reject`).
   - `Settings` and `Help` tabs are placeholder panels.
4. **Broken / Dead UI Controls & State Bugs**:
   - Topbar search (`search` state) only filters `Overview` upcoming events — does nothing on `Events`, `Societies`, `Members`, etc. `Ctrl K` badge has no keyboard handler.
   - Notification bell button has no click handler and displays a static dot.
   - `StatCard` dots button has no click handler.
   - Shared message state (`eventMessage`, `societyMessage`, `resourceMessage`) leaks between modal error banners and page-level success banners.
   - `EventModal` status `<select>` (`lines 3055-3063`) only includes `DRAFT` and `PUBLISHED`, silently resetting `CANCELLED` or `COMPLETED` events to `DRAFT` if edited and saved.
   - `handleLogout` does not clear `registrationList`, `attendanceList`, `resourceList`, `allocationList`, `reportSummary`, or error/message states.
   - `handleCreateAllocation` lacks a loading/submitting state (double-submit risk).
   - `API_BASE` is hardcoded to `http://127.0.0.1:8000/api/v1` in `api.js`.
   - Missing CSS classes in `index.css`/`App.css`: `section-heading`, `secondary-button`, and `.status.*` styles for `cancelled`, `completed`, `active`, `inactive`, `pending`, `approved`, `rejected`, `registered`, `waitlisted`, `available`, `unavailable`, `reserved`, `released`, `returned`.
   - Monolithic `App.jsx` (3,622 lines) with no `react-router-dom` URL routing.

### 3.4 Security Issues
1. **Config Drift in `app/core/security.py`**: Hardcodes `ALGORITHM = "HS256"` and `ACCESS_TOKEN_EXPIRE_MINUTES = 30` instead of reading `settings.JWT_ALGORITHM` and `settings.ACCESS_TOKEN_EXPIRE_MINUTES`.
2. **Unnecessary Legacy Credentials & Package**: `.env` contains `ORDS_CLIENT_ID` and `ORDS_CLIENT_SECRET`, and `.venv` has `oracledb==26.1.0` installed from prior Oracle APEX/ORDS setup.
3. **Over-privileged / Missing Authorization Checks**: Overuse of `require_admin` combined with missing society-scoped permission enforcement in `dependencies.py`.
4. **Missing Security Hardening**: No rate limiting on `/auth/login` or `/auth/register`; `DEBUG=True` default in `config.py`; bare `except Exception` re-raises in `resources.py` and `registrations.py`; CORS origins hardcoded in `main.py`; no audit logging on sensitive actions.

### 3.5 Dependency Issues
1. **No `requirements.txt` or `pyproject.toml`**: Python dependencies are undocumented and unpinned outside `.venv`.
2. **Unused Dependency**: `oracledb==26.1.0` in `.venv`.
3. **Missing Test Tooling**: `httpx` and `pytest` are not installed in `.venv` (so FastAPI `TestClient` cannot run), and there is no `tests/` directory.
4. **Frontend Routing Missing**: No `react-router-dom` in `frontend/package.json`.
5. **ESLint Misconfiguration**: `frontend/eslint.config.js` fails on React JSX component references and React 19 hook rules.

---

## 4. Exact Implementation Priorities

1. **Priority 1 — Foundation, Auth, RBAC & Hygiene (Unblock Multi-Role System)**
   - Create `requirements.txt` (remove unused `oracledb`, add `pytest` & `httpx` for tests) and `.env.example`; clean legacy `ORDS_*` keys from `.env` if confirmed unused.
   - Fix `app/core/security.py` to use `settings.JWT_ALGORITHM` and `settings.ACCESS_TOKEN_EXPIRE_MINUTES`.
   - Add `GET /auth/me` returning user profile, global roles, society-scoped roles, and effective permissions; add `POST /auth/change-password`.
   - Implement society-aware `require_permission` / role-checking helpers in `app/core/dependencies.py` so `Admin`, `President` (society-scoped), `Event Team` (society-scoped), and `Student` work properly.
   - Fix `frontend` ESLint config & errors, add `GET /auth/me` bootstrap in `App.jsx`, replace hardcoded user info, and route non-Admin users cleanly without logging them out on `403`.
2. **Priority 2 — Fix Existing API, DB & UI Bugs**
   - Fix SQL joins/fields: `venue_name` in `/admin/dashboard`, `society_roles` in `/members/{id}`, `roll_number` & `society_name` in `/registrations/`, `roll_number` in attendance list, `marked_at` on attendance `INSERT`.
   - Fix `resources.py` `409` duplicate handling and allocation availability/event-status checks.
   - Fix `reports.py` active registration (`!= 'CANCELLED'`) and present/late attendance metrics.
   - Add venue overlap + capacity validation in `events.py`; add waitlist promotion on registration cancellation in `registrations.py`.
   - Build Pending User Approvals UI (`/admin/users/pending`, verify/reject) and Student Registration UI (`/auth/register`); fix `EventModal` status options, shared message state, status badge CSS, and topbar search.
3. **Priority 3 — Complete Core Campus & Student Flows**
   - Public/authenticated Event & Society browsing for Students (`GET /events`, `GET /societies`).
   - Student Event Registration, My Registrations, and Cancel Registration UI.
   - Student Society Membership Join/Leave endpoints + UI, plus society role revocation.
   - Venues CRUD & Event Categories CRUD (`/venues`, `/categories`).
   - Refactor `App.jsx` monolith into modular pages/components with `react-router-dom` and role-based layouts.
4. **Priority 4 — Remaining Database Modules (11 Unimplemented Tables)**
   - **Operations**: `event_team_assignments`, `society_positions`, `guests` & `event_guests`.
   - **Finance**: `event_budgets` & `expenses` (with approval workflow).
   - **Engagement & Governance**: `event_feedback`, `notifications` (wired to topbar bell), `audit_logs` (automatic logging + viewer).
5. **Priority 5 — SQLAlchemy Models, Migrations, Tests & Docs**
   - Define SQLAlchemy 2.0 ORM models in `app/models/` matching `ssems_db` (and optionally Alembic).
   - Add automated `pytest` integration tests for RBAC, registration capacity/waitlist, resource overlap, and approvals.
   - Add `README.md` with setup, seed, and test instructions.

---

## 5. Feature Completion Checklist (Updated Post-Phase 2)

### Core Infrastructure & Security
- [x] MySQL 8.0 `ssems_db` schema (24 tables) & initial seed data
- [x] FastAPI app initialization & CORS middleware
- [x] `requirements.txt`, `.env.example`, and `pytest.ini` (root `README.md` still optional/pending)
- [x] Fix `security.py` config usage (`JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`)
- [x] Society-scoped RBAC permission dependency (`Admin`, `President`, `Event Team`, `Student`)
- [x] Shared audit & notification service (`app/services/common.py`) (SQLAlchemy ORM models in `app/models/` remain optional)
- [x] Automated test suite (`pytest` + `httpx`)

### Authentication & User Management
- [x] `POST /api/v1/auth/register` (Backend)
- [x] `POST /api/v1/auth/login` (Backend + Frontend)
- [x] Student Sign Up page in Frontend
- [x] `GET /api/v1/auth/me` + dynamic user profile/roles in Frontend
- [x] `POST /api/v1/auth/change-password` (Backend + Frontend Settings)
- [x] `GET /api/v1/admin/users/pending`, `PATCH .../verify`, `PATCH .../reject` (Backend + Frontend)
- [x] All Users list and Suspend/Reactivate management (`GET /admin/users`, `PATCH /admin/users/{id}/status`, `POST /admin/users/{id}/roles`)

### Societies, Memberships & Positions
- [x] Societies CRUD & status toggle (Admin Backend + Frontend)
- [x] Student/Public society directory browsing
- [x] Society Members list, detail, approve/reject, assign `President`/`Event Team` (Backend + Frontend)
- [x] Fix `society_roles` in `GET /members/{id}`
- [x] Student Join/Leave society endpoints & UI + Role revocation
- [x] Society Positions (`society_positions`) CRUD & UI

### Events, Venues & Categories
- [x] Events CRUD, status update & options (Admin/President Backend + Frontend)
- [x] Fix `venue_name` in `/admin/dashboard` & `EventModal` status options
- [x] Venue double-booking check & capacity check
- [x] President/Event Team/Student role access to Events
- [x] Venues CRUD (`venues`) & Event Categories CRUD (`event_categories`)

### Registrations & Attendance
- [x] Student register, view my registrations, cancel (Backend + Frontend)
- [x] Waitlist auto-promotion on cancellation
- [x] Student Event Registration & My Registrations UI (Frontend)
- [x] Admin/President/Event Team registrations list & attendance marking (Backend + Frontend)
- [x] Fix `roll_number`/`society_name` in registration/attendance responses & `marked_at` on attendance insert
- [x] Allow `Event Team` (assigned events) & `President` (own society) to view registrations & mark attendance

### Resources & Allocations
- [x] Resource inventory CRUD & time-slotted allocations (Backend + Frontend)
- [x] Fix `409` duplicate error handling & allocation availability logic
- [x] President access (`RESOURCE_MANAGE`)

### Finance, Team, Guests, Feedback, Notifications & Audit
- [x] Event Team Task Assignments (`event_team_assignments`)
- [x] Event Budgets & Expenses (`event_budgets`, `expenses`)
- [x] Guests & Event Guest Invitations (`guests`, `event_guests`)
- [x] Event Feedback & Ratings (`event_feedback`)
- [x] Notifications (`notifications`) + Topbar Bell UI
- [x] Audit Logs (`audit_logs`) + Viewer UI
- [x] Fix `reports.py` active registration & attendance counts + role-aware `/reports/dashboard`

### Frontend Quality & UX
- [x] Vite production build (`npm run build`)
- [x] Fix all ESLint errors/warnings (`npm run lint`)
- [x] Modularize frontend (`App.jsx` + `components/AuthViews.jsx`, `StudentViews.jsx`, `OperationsViews.jsx`, `EventOperationsModal.jsx`, `UI.jsx`)
- [x] Fix missing `.status.*` and `.section-heading`/`.secondary-button` CSS styles (`#5E5CE6` primary theme)
- [x] Wire topbar search & `Ctrl K` shortcut, fix modal/page message isolation
