"""Idempotent, transactional database seeder for SSEMS (Academic Year Aug 2026 - Jul 2027).

Safety guarantees:
- Additive only: never drops, truncates, or deletes existing records.
- Preserves existing users, passwords, Dawoodian Literary Society, and all 4 existing events.
- Deterministic via fixed PRNG seed so reruns produce zero duplicates.
"""

from datetime import date, datetime, timedelta
from decimal import Decimal
import json
import random
import sys
from pathlib import Path
from app.core.config import settings


from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402

NOW_REF = datetime(2026, 12, 1, 21, 0, 0)

SOCIETIES_DATA = [
    ("Dawoodian Literary Society", "Literary, poetry, creative writing, and book club society.", "literary@ssems.edu.pk"),
    ("Computing Society", "Competitive programming, software engineering, and tech community.", "computing@ssems.edu.pk"),
    ("Artificial Intelligence Society", "Machine learning, deep learning, and AI research initiatives.", "ai.society@ssems.edu.pk"),
    ("Robotics Society", "Autonomous systems, embedded hardware, and robotics competitions.", "robotics@ssems.edu.pk"),
    ("Media & Photography Society", "Campus journalism, photography, videography, and design.", "media@ssems.edu.pk"),
    ("Debating Society", "Parliamentary debates, declamations, and Model UN.", "debating@ssems.edu.pk"),
    ("Entrepreneurship Society", "Startups, business pitch competitions, and incubation.", "entrepreneurship@ssems.edu.pk"),
    ("Sports Society", "Inter-departmental sports tournaments, athletics, and fitness.", "sports@ssems.edu.pk"),
    ("Cultural Society", "Heritage festivals, music, drama, and cultural showcases.", "cultural@ssems.edu.pk"),
    ("Environmental Society", "Sustainability drives, tree plantation, and green campus campaigns.", "environment@ssems.edu.pk"),
]

EXTRA_VENUES = [
    ("CS Innovation Lab", "Block B, 2nd Floor", 50),
    ("Engineering Conference Hall", "Block A, Ground Floor", 150),
    ("Open Air Amphitheater", "Central Lawn", 250),
    ("Sports Complex Ground", "University Sports Wing", 400),
]

EXTRA_CATEGORIES = [
    ("Hackathon", "Team-based coding and innovation sprint"),
    ("Sports", "Athletic and sports tournament"),
]

EXTRA_RESOURCES = [
    ("PA Speaker System", "Audio Equipment", 6),
    ("Laptop", "Computing Equipment", 15),
    ("Extension Board", "Electrical Equipment", 20),
    ("Stage Lighting Kit", "Lighting Equipment", 4),
    ("Folding Chairs", "Furniture", 200),
    ("Display Tables", "Furniture", 30),
    ("Portable Whiteboard", "Presentation Equipment", 6),
    ("DSLR Tripod", "Media Equipment", 6),
]

CORE_ROLES = {
    "Admin": "System administrator",
    "President": "Society president",
    "Event Team": "Society event team member",
    "Student": "Student account",
}

CORE_PERMISSIONS = {
    "EVENT_BROWSE": "Browse published events",
    "EVENT_CREATE": "Create events",
    "EVENT_UPDATE": "Update society events",
    "EVENT_PUBLISH": "Publish society events",
    "REGISTRATION_VIEW": "View event registrations",
    "ATTENDANCE_MANAGE": "View and mark event attendance",
    "RESOURCE_MANAGE": "Manage resources and event allocations",
    "FINANCE_MANAGE": "Manage event budgets and expenses",
    "MEMBERSHIP_MANAGE": "Manage society memberships and positions",
    "SOCIETY_MANAGE": "Manage societies",
    "FEEDBACK_VIEW": "View event feedback",
}

ROLE_PERMISSIONS = {
    "President": {
        "EVENT_BROWSE",
        "EVENT_CREATE",
        "EVENT_UPDATE",
        "EVENT_PUBLISH",
        "REGISTRATION_VIEW",
        "ATTENDANCE_MANAGE",
        "RESOURCE_MANAGE",
        "FINANCE_MANAGE",
        "MEMBERSHIP_MANAGE",
        "SOCIETY_MANAGE",
        "FEEDBACK_VIEW",
    },
    "Event Team": {
        "EVENT_BROWSE",
        "REGISTRATION_VIEW",
        "ATTENDANCE_MANAGE",
    },
    "Student": {"EVENT_BROWSE"},
}

DEPARTMENTS = [
    ("Artificial Intelligence", "BS Artificial Intelligence", "BSAI"),
    ("Computer Science", "BS Computer Science", "BSCS"),
    ("Software Engineering", "BS Software Engineering", "BSSE"),
    ("Cyber Security", "BS Cyber Security", "BSCYS"),
    ("Computer Engineering", "BE Computer Engineering", "BECE"),
    ("Electrical Engineering", "BE Electrical Engineering", "BEEE"),
    ("Business Administration", "BBA", "BBA"),
]

FIRST_NAMES_M = [
    "Muhammad", "Ahmed", "Ali", "Hamza", "Bilal", "Usman", "Hassan", "Hussain",
    "Zain", "Saad", "Umer", "Fawad", "Salman", "Daniyal", "Taha", "Farhan",
    "Talha", "Haris", "Kashif", "Imran", "Waqas", "Nabeel", "Adnan", "Arsalan",
    "Shahzaib", "Sohaib", "Junaid", "Muneeb", "Raza", "Asad",
]

FIRST_NAMES_F = [
    "Ayesha", "Fatima", "Zainab", "Hira", "Mariam", "Sana", "Amna", "Areeba",
    "Laiba", "Maham", "Noor", "Iqra", "Mahnoor", "Nimra", "Komal", "Sidra",
    "Sadia", "Bushra", "Hafsa", "Eman", "Rida", "Khadija", "Anum", "Sumaiya",
]

LAST_NAMES = [
    "Khan", "Ahmed", "Siddiqui", "Malik", "Qureshi", "Raza", "Sheikh", "Butt",
    "Chaudhry", "Abbasi", "Javed", "Mirza", "Tariq", "Mehmood", "Farooq",
    "Ansari", "Hashmi", "Naqvi", "Baig", "Zaidi", "Awan", "Ghumman", "Soomro", "Memon",
]

# Monthly target totals across Aug 2026 - Jul 2027 (including existing 4 events: 3 in Dec, 1 in Jan)
MONTHLY_TOTAL_TARGETS = [
    (2026, 8, 5),
    (2026, 9, 7),
    (2026, 10, 8),
    (2026, 11, 7),
    (2026, 12, 8),
    (2027, 1, 6),
    (2027, 2, 7),
    (2027, 3, 8),
    (2027, 4, 7),
    (2027, 5, 8),
    (2027, 6, 5),
    (2027, 7, 4),
]

EVENT_TEMPLATES_BY_SOCIETY = {
    "Dawoodian Literary Society": [
        ("Urdu Poetry & Mushaira Night", "Cultural", "Evening of classical and modern Urdu poetry."),
        ("Book Review & Critique Circle", "Seminar", "Monthly literary critique and discussion session."),
        ("Short Story Writing Contest", "Competition", "Campus-wide short fiction writing competition."),
        ("Calligraphy & Literary Arts Expo", "Cultural", "Exhibition celebrating Urdu and English calligraphy."),
        ("Editorial & Campus Magazine Workshop", "Workshop", "Hands-on training for campus magazine contributors."),
        ("Classic Literature Symposium", "Seminar", "Panel talk on South Asian literary heritage."),
    ],
    "Computing Society": [
        ("Python Development Bootcamp", "Workshop", "Practical Python backend and scripting bootcamp."),
        ("Inter-University Hackathon", "Hackathon", "24-hour software product building competition."),
        ("Full-Stack React & FastAPI Lab", "Workshop", "Modern web application architecture workshop."),
        ("Competitive Programming Sprint", "Competition", "Algorithmic problem-solving contest."),
        ("Open Source Contribution Day", "Workshop", "Git workflow and open-source sprint for students."),
        ("Cloud & DevOps Career Seminar", "Seminar", "Industry engineers share cloud deployment practices."),
        ("Database Design & SQL Challenge", "Competition", "Relational modeling and query optimization challenge."),
        ("Freshmen Tech Orientation", "Social", "Welcome meetup for computing freshmen."),
    ],
    "Artificial Intelligence Society": [
        ("AI Innovation Challenge", "Competition", "Applied machine learning problem-solving competition."),
        ("Data Science Workshop", "Workshop", "Exploratory data analysis and predictive modeling."),
        ("Deep Learning & Computer Vision Lab", "Workshop", "Hands-on neural networks with PyTorch."),
        ("Generative AI & LLM Seminar", "Seminar", "Exploring real-world LLM applications and ethics."),
        ("NLP Research Colloquium", "Seminar", "Student paper presentations in natural language processing."),
        ("AI Ethics & Governance Forum", "Seminar", "Interactive debate on responsible AI."),
        ("Kaggle Campus Datathon", "Hackathon", "Data modeling hackathon for undergraduate teams."),
        ("AI Society Spring Meetup", "Social", "Networking mixer for AI researchers and learners."),
    ],
    "Robotics Society": [
        ("Robotics Competition", "Competition", "Autonomous line-follower and obstacle-avoidance challenge."),
        ("Arduino & Embedded Systems Lab", "Workshop", "Microcontroller programming and sensor interfacing."),
        ("Autonomous Drone Demo Day", "Seminar", "Flight control showcase and hardware walkthrough."),
        ("PCB Design & Soldering Bootcamp", "Workshop", "Hands-on hardware prototyping session."),
        ("Robo-Wars Engineering Showdown", "Competition", "Student-built combat and sumo robot tournament."),
        ("ROS2 Simulation Workshop", "Workshop", "Robot Operating System fundamentals."),
        ("Industrial Automation Talk", "Seminar", "Guest lecture on smart manufacturing robotics."),
        ("Hardware Makers Showcase", "Social", "Open exhibition of student hardware builds."),
    ],
    "Media & Photography Society": [
        ("Photography Exhibition", "Cultural", "Annual curated campus photography gallery."),
        ("Visual Storytelling & Filmmaking Workshop", "Workshop", "Cinematography, lighting, and editing basics."),
        ("Campus Photo Walk", "Social", "Guided outdoor photography walk around campus."),
        ("Short Film Screening Night", "Cultural", "Student-directed short film festival and critique."),
        ("Digital Journalism & Podcasting Seminar", "Seminar", "Media production in the digital era."),
        ("Adobe Premiere & Color Grading Lab", "Workshop", "Post-production workshop for student editors."),
        ("Campus Reel & Documentary Contest", "Competition", "Creative video storytelling competition."),
        ("Media Club Annual Showcase", "Cultural", "Year-end celebration of student media projects."),
    ],
    "Debating Society": [
        ("Annual Debate Championship", "Competition", "Inter-university parliamentary debate tournament."),
        ("Public Speaking & Rhetoric Workshop", "Workshop", "Voice modulation, persuasion, and stage confidence."),
        ("Campus Model United Nations", "Competition", "Two-day diplomatic simulation and committee sessions."),
        ("Bilingual Declamation Contest", "Competition", "English and Urdu declamation competition."),
        ("Policy & Current Affairs Panel", "Seminar", "Student-moderated panel on national policy."),
        ("Argumentation & Logic Masterclass", "Workshop", "Structured rebuttal and case-building workshop."),
        ("Freshers Parliamentary Debate", "Competition", "Introductory debate tournament for first-year students."),
        ("Orators Reunion Social", "Social", "Informal networking evening for debaters."),
    ],
    "Entrepreneurship Society": [
        ("Entrepreneurship Summit", "Seminar", "Founders, investors, and startup ecosystem summit."),
        ("Startup Idea Pitch Competition", "Competition", "Student teams pitch ventures to industry judges."),
        ("Lean Canvas & Product Validation Lab", "Workshop", "From problem discovery to MVP testing."),
        ("Career Development Seminar", "Seminar", "Resume building, interviews, and career strategy."),
        ("Digital Marketing & Growth Workshop", "Workshop", "Acquisition channels for early-stage startups."),
        ("Fintech & E-Commerce Forum", "Seminar", "Panel on emerging digital business models."),
        ("Founder Fireside Chat", "Seminar", "Candid Q&A with university alumni founders."),
        ("Founder & Mentor Networking Mixer", "Social", "Connecting student builders with mentors."),
    ],
    "Sports Society": [
        ("Annual Sports Gala", "Sports", "Week-long inter-departmental athletics and games."),
        ("Inter-Department Cricket Cup", "Sports", "Knockout tape-ball cricket tournament."),
        ("Futsal Championship", "Sports", "Evening floodlit futsal league."),
        ("Table Tennis & Badminton Open", "Sports", "Indoor racket sports championship."),
        ("Chess & Mind Sports Tournament", "Competition", "Swiss-system rapid chess tournament."),
        ("Sports Fitness & Nutrition Seminar", "Seminar", "Athletic conditioning and injury prevention."),
        ("Basketball 3x3 Jam", "Sports", "Fast-paced 3-on-3 campus basketball tournament."),
        ("Athletes Awards Evening", "Social", "Recognizing top student athletes of the year."),
    ],
    "Cultural Society": [
        ("Cultural Festival", "Cultural", "Annual celebration of regional traditions, art, and food."),
        ("Acoustic Music & Sufi Night", "Cultural", "Live student acoustic music showcase."),
        ("Annual Drama & Theatre Production", "Cultural", "Student-written stage play performance."),
        ("Traditional Crafts & Art Bazaar", "Cultural", "Student artisans showcase handmade crafts."),
        ("Independence & Heritage Tribute", "Cultural", "Patriotic performances and historical exhibition."),
        ("Stage Acting & Script Workshop", "Workshop", "Theatre blocking and character workshop."),
        ("Spring Cultural Carnival", "Social", "Outdoor stalls, games, and cultural performances."),
        ("Farewell Cultural Gala", "Social", "End-of-year celebration for graduating batch."),
    ],
    "Environmental Society": [
        ("Environmental Awareness Campaign", "Seminar", "Campus-wide sustainability and climate awareness drive."),
        ("Monsoon Tree Plantation Drive", "Social", "Planting native saplings across campus grounds."),
        ("Zero-Waste Campus Workshop", "Workshop", "Practical recycling and plastic reduction workshop."),
        ("Renewable Energy & Solar Seminar", "Seminar", "Clean energy engineering talk and demonstration."),
        ("Green Innovation Poster Contest", "Competition", "Sustainability research poster competition."),
        ("Water Conservation Symposium", "Seminar", "Addressing urban water management challenges."),
        ("Eco-Photography & Nature Walk", "Social", "Documenting campus biodiversity."),
        ("Earth Day Green Pledge", "Social", "Community clean-up and sustainability pledge event."),
    ],
}

GUESTS_DATA = [
    ("Dr. Tariq Mahmood", "tariq.mahmood@techuniv.edu.pk", "+92-300-8214501", "National AI Research Center"),
    ("Engr. Ayesha Siddiqui", "ayesha.siddiqui@robolabs.pk", "+92-321-4109822", "PakRobotics Industries"),
    ("Mr. Kamran Rizvi", "kamran.rizvi@venturepk.com", "+92-333-2190441", "Indus Venture Partners"),
    ("Ms. Farah Jabeen", "farah.jabeen@literarypress.pk", "+92-301-5521098", "Karachi Literary Guild"),
    ("Mr. Salman Haider", "salman.haider@cloudstack.pk", "+92-345-8871203", "CloudStack Solutions"),
    ("Dr. Nadia Qureshi", "nadia.qureshi@ecopak.org", "+92-302-9914231", "Green Pakistan Foundation"),
    ("Mr. Bilal Mansoor", "bilal.mansoor@framecraft.pk", "+92-312-7745120", "FrameCraft Media Studio"),
    ("Ms. Huma Abbasi", "huma.abbasi@debatepk.org", "+92-334-6620189", "Pakistan Debate Council"),
    ("Coach Waqar Younis Jr.", "waqar.sports@athletics.pk", "+92-300-3348912", "Sindh Sports Board"),
    ("Mr. Zainul Abidin", "zain.abidin@cyberguard.pk", "+92-322-9102344", "CyberGuard PK"),
    ("Dr. Sadia Mirza", "sadia.mirza@biotech.edu.pk", "+92-331-5518820", "Institute of Applied Sciences"),
    ("Ms. Mehwish Hayat-Khan", "mehwish.k@artscouncil.pk", "+92-304-7781290", "Campus Cultural Council"),
    ("Engr. Fahad Mustafa", "fahad.m@energypk.com", "+92-335-4410923", "SolarGrid Pakistan"),
    ("Mr. Omar Farooq", "omar.farooq@devhub.pk", "+92-315-8820411", "DevHub Karachi"),
    ("Ms. Sanaullah Begum", "sana.b@designlab.pk", "+92-346-1192045", "DesignLab Studio"),
]

FEEDBACK_COMMENTS = [
    "Well organized event with great speaker engagement.",
    "Very informative session and smooth registration check-in.",
    "Venue acoustics and schedule management were excellent.",
    "Learned practical skills I can apply in my coursework.",
    "Great energy from the society team; would love a longer Q&A.",
    "Good event overall, though seating filled up quickly.",
    "Inspiring talks and helpful networking afterward.",
    "Clear communication and punctual start.",
]


def slugify(text_val: str) -> str:
    return (
        text_val.lower()
        .replace("&", "and")
        .replace(" ", ".")
        .replace("..", ".")
    )


def seed_all():
    rng = random.Random(20260801)
    db = SessionLocal()
    try:
        # 1. Roles, permissions, categories, venues, and resources lookup
        roles = {}
        for role_name, description in CORE_ROLES.items():
            role_id = db.execute(
                text("SELECT role_id FROM roles WHERE role_name = :name"),
                {"name": role_name},
            ).scalar()
            if role_id is None:
                role_id = db.execute(
                    text("INSERT INTO roles (role_name, description) VALUES (:name, :description)"),
                    {"name": role_name, "description": description},
                ).lastrowid
            roles[role_name] = role_id

        permission_ids = {}
        for permission_code, description in CORE_PERMISSIONS.items():
            permission_id = db.execute(
                text("SELECT permission_id FROM permissions WHERE permission_code = :code"),
                {"code": permission_code},
            ).scalar()
            if permission_id is None:
                permission_id = db.execute(
                    text("INSERT INTO permissions (permission_code, description) VALUES (:code, :description)"),
                    {"code": permission_code, "description": description},
                ).lastrowid
            permission_ids[permission_code] = permission_id

        for permission_code, permission_id in permission_ids.items():
            db.execute(
                text("""
                    INSERT INTO role_permissions (role_id, permission_id)
                    SELECT :role_id, :permission_id
                    WHERE NOT EXISTS (
                        SELECT 1 FROM role_permissions
                        WHERE role_id = :role_id AND permission_id = :permission_id
                    )
                """),
                {"role_id": roles["Admin"], "permission_id": permission_id},
            )

        for role_name, permission_codes in ROLE_PERMISSIONS.items():
            for permission_code in permission_codes:
                permission_id = permission_ids[permission_code]
                db.execute(
                    text("""
                        INSERT INTO role_permissions (role_id, permission_id)
                        SELECT :role_id, :permission_id
                        WHERE NOT EXISTS (
                            SELECT 1 FROM role_permissions
                            WHERE role_id = :role_id AND permission_id = :permission_id
                        )
                    """),
                    {"role_id": roles[role_name], "permission_id": permission_id},
                )

        roles = {
            r["role_name"]: r["role_id"]
            for r in db.execute(text("SELECT role_id, role_name FROM roles")).mappings()
        }
        assert {"Admin", "President", "Event Team", "Student"}.issubset(roles.keys()), "Missing core roles"

        for v_name, loc, cap in EXTRA_VENUES:
            exists = db.execute(
                text("SELECT venue_id FROM venues WHERE LOWER(venue_name) = LOWER(:n)"),
                {"n": v_name},
            ).first()
            if not exists:
                db.execute(
                    text("INSERT INTO venues (venue_name, location_details, capacity, venue_status) VALUES (:n, :l, :c, 'AVAILABLE')"),
                    {"n": v_name, "l": loc, "c": cap},
                )

        for c_name, desc in EXTRA_CATEGORIES:
            exists = db.execute(
                text("SELECT category_id FROM event_categories WHERE LOWER(category_name) = LOWER(:n)"),
                {"n": c_name},
            ).first()
            if not exists:
                db.execute(
                    text("INSERT INTO event_categories (category_name, description) VALUES (:n, :d)"),
                    {"n": c_name, "d": desc},
                )

        for r_name, r_type, qty in EXTRA_RESOURCES:
            exists = db.execute(
                text("SELECT resource_id FROM resources WHERE LOWER(resource_name) = LOWER(:n)"),
                {"n": r_name},
            ).first()
            if not exists:
                db.execute(
                    text("""
                        INSERT INTO resources (resource_name, resource_type, quantity_total, quantity_available, resource_status)
                        VALUES (:n, :t, :q, :q, 'AVAILABLE')
                    """),
                    {"n": r_name, "t": r_type, "q": qty},
                )

        db.flush()

        venues = list(
            db.execute(text("SELECT venue_id, venue_name, capacity FROM venues WHERE venue_status = 'AVAILABLE' ORDER BY venue_id")).mappings()
        )
        categories = {
            c["category_name"]: c["category_id"]
            for c in db.execute(text("SELECT category_id, category_name FROM event_categories")).mappings()
        }
        resources = list(
            db.execute(text("SELECT resource_id, resource_name, quantity_total, quantity_available FROM resources WHERE resource_status = 'AVAILABLE' ORDER BY resource_id")).mappings()
        )

        # Hash demo password once per distinct role tier or per user via security.hash_password
        # To keep proper Argon2 hashing without delaying excessively, hash using app.core.security.hash_password.
        if not settings.DEMO_PASSWORD:
            raise RuntimeError(
                "DEMO_PASSWORD is missing. Set it in your .env file before seeding."
            )

        demo_hash_cache = hash_password(settings.DEMO_PASSWORD)

        def ensure_user(full_name: str, email: str, roll_number: str, dept: str, prog: str, sem: int, batch: int, phone: str, status: str = "VERIFIED") -> int:
            existing = db.execute(
                text("SELECT user_id FROM users WHERE email = :email"),
                {"email": email.lower()},
            ).scalar()
            if existing:
                return existing

            res = db.execute(
                text("""
                    INSERT INTO users (full_name, email, password_hash, phone, account_status)
                    VALUES (:fn, :em, :ph, :phone, :st)
                """),
                {
                    "fn": full_name,
                    "em": email.lower(),
                    "ph": demo_hash_cache,
                    "phone": phone,
                    "st": status,
                },
            )
            uid = res.lastrowid

            roll_exists = db.execute(
                text("SELECT user_id FROM student_profiles WHERE roll_number = :rn"),
                {"rn": roll_number},
            ).scalar()
            if not roll_exists:
                db.execute(
                    text("""
                        INSERT INTO student_profiles (user_id, roll_number, department, program, semester, batch_year)
                        VALUES (:uid, :rn, :dept, :prog, :sem, :batch)
                    """),
                    {"uid": uid, "rn": roll_number, "dept": dept, "prog": prog, "sem": sem, "batch": batch},
                )

            db.execute(
                text("INSERT INTO user_role_assignments (user_id, role_id, society_id) VALUES (:uid, :rid, NULL)"),
                {"uid": uid, "rid": roles["Student"]},
            )
            return uid

        # 2. Demo Admin (does not alter existing admin user_id=3!)
        demo_admin_id = ensure_user(
            "Tariq Mehmood (Demo Admin)",
            "admin.demo@ssems.edu.pk",
            "ADMIN-DEMO-01",
            "Computer Science",
            "BS Computer Science",
            8,
            2023,
            "+92-300-1000001",
            "VERIFIED",
        )
        has_admin_role = db.execute(
            text("""
                SELECT 1 FROM user_role_assignments
                WHERE user_id = :uid AND role_id = :rid AND society_id IS NULL
            """),
            {"uid": demo_admin_id, "rid": roles["Admin"]},
        ).first()
        if not has_admin_role:
            db.execute(
                text("INSERT INTO user_role_assignments (user_id, role_id, society_id, assigned_by) VALUES (:uid, :rid, NULL, :ab)"),
                {"uid": demo_admin_id, "rid": roles["Admin"], "ab": demo_admin_id},
            )

        # 3. Ensure 10 Societies
        society_ids: dict[str, int] = {}
        for s_name, s_desc, s_email in SOCIETIES_DATA:
            sid = db.execute(
                text("SELECT society_id FROM societies WHERE LOWER(society_name) = LOWER(:name)"),
                {"name": s_name},
            ).scalar()
            if not sid:
                res = db.execute(
                    text("""
                        INSERT INTO societies (society_name, description, contact_email, status, created_by)
                        VALUES (:name, :desc, :email, 'ACTIVE', :cb)
                    """),
                    {"name": s_name, "desc": s_desc, "email": s_email, "cb": demo_admin_id},
                )
                sid = res.lastrowid
            society_ids[s_name] = sid

        # 4. Presidents (10), Event Team (20), and 150 Students (Total 181 new accounts)
        president_by_society: dict[int, int] = {}
        team_by_society: dict[int, list[int]] = {}
        verified_student_ids: list[int] = []

        def ensure_membership(sid: int, uid: int, status: str, approver: int | None):
            exists = db.execute(
                text("SELECT membership_id FROM society_memberships WHERE society_id = :sid AND user_id = :uid"),
                {"sid": sid, "uid": uid},
            ).first()
            if not exists:
                db.execute(
                    text("""
                        INSERT INTO society_memberships (society_id, user_id, membership_status, approved_by)
                        VALUES (:sid, :uid, :st, :ab)
                    """),
                    {"sid": sid, "uid": uid, "st": status, "ab": approver if status == "APPROVED" else None},
                )

        def ensure_society_role(uid: int, role_name: str, sid: int, assigner: int):
            exists = db.execute(
                text("""
                    SELECT assignment_id FROM user_role_assignments
                    WHERE user_id = :uid AND role_id = :rid AND society_id = :sid
                """),
                {"uid": uid, "rid": roles[role_name], "sid": sid},
            ).first()
            if not exists:
                db.execute(
                    text("""
                        INSERT INTO user_role_assignments (user_id, role_id, society_id, assigned_by)
                        VALUES (:uid, :rid, :sid, :ab)
                    """),
                    {"uid": uid, "rid": roles[role_name], "sid": sid, "ab": assigner},
                )

        def ensure_position(sid: int, uid: int, title: str, start_d: date):
            exists = db.execute(
                text("""
                    SELECT position_id FROM society_positions
                    WHERE society_id = :sid AND user_id = :uid AND position_title = :title
                """),
                {"sid": sid, "uid": uid, "title": title},
            ).first()
            if not exists:
                db.execute(
                    text("""
                        INSERT INTO society_positions (society_id, user_id, position_title, start_date, is_active)
                        VALUES (:sid, :uid, :title, :sd, 1)
                    """),
                    {"sid": sid, "uid": uid, "title": title, "sd": start_d},
                )

        for idx, (s_name, _, _) in enumerate(SOCIETIES_DATA, start=1):
            sid = society_ids[s_name]
            slug = slugify(s_name)
            dept, prog, code = DEPARTMENTS[(idx - 1) % len(DEPARTMENTS)]

            pres_first = FIRST_NAMES_M[idx % len(FIRST_NAMES_M)] if idx % 2 else FIRST_NAMES_F[idx % len(FIRST_NAMES_F)]
            pres_last = LAST_NAMES[idx % len(LAST_NAMES)]
            pres_uid = ensure_user(
                f"{pres_first} {pres_last}",
                f"president.{slug}@ssems.edu.pk",
                f"{code}-23-P{idx:02d}",
                dept,
                prog,
                7,
                2023,
                f"+92-300-200{idx:04d}",
                "VERIFIED",
            )
            ensure_membership(sid, pres_uid, "APPROVED", demo_admin_id)
            ensure_society_role(pres_uid, "President", sid, demo_admin_id)
            ensure_position(sid, pres_uid, "President", date(2026, 8, 1))
            president_by_society[sid] = pres_uid

            team_by_society[sid] = []
            for t_i in (1, 2):
                tf = FIRST_NAMES_F[(idx * 3 + t_i) % len(FIRST_NAMES_F)] if t_i == 1 else FIRST_NAMES_M[(idx * 3 + t_i) % len(FIRST_NAMES_M)]
                tl = LAST_NAMES[(idx * 2 + t_i) % len(LAST_NAMES)]
                t_uid = ensure_user(
                    f"{tf} {tl}",
                    f"team.{slug}{t_i}@ssems.edu.pk",
                    f"{code}-24-T{idx:02d}{t_i}",
                    dept,
                    prog,
                    5,
                    2024,
                    f"+92-321-300{idx:02d}{t_i:02d}",
                    "VERIFIED",
                )
                ensure_membership(sid, t_uid, "APPROVED", pres_uid)
                ensure_society_role(t_uid, "Event Team", sid, pres_uid)
                ensure_position(sid, t_uid, "Event Coordinator", date(2026, 8, 15))
                team_by_society[sid].append(t_uid)

        # Create 155 regular fictional students (mix of verified + a few pending/rejected/suspended)
        for i in range(1, 156):
            is_female = (i % 2 == 0)
            fn = FIRST_NAMES_F[i % len(FIRST_NAMES_F)] if is_female else FIRST_NAMES_M[i % len(FIRST_NAMES_M)]
            ln = LAST_NAMES[(i * 7) % len(LAST_NAMES)]
            dept, prog, code = DEPARTMENTS[i % len(DEPARTMENTS)]
            batch = 2023 + (i % 4)
            sem = min(12, max(1, (2027 - batch) * 2 - (i % 2)))
            if i <= 145:
                st = "VERIFIED"
            elif i <= 151:
                st = "PENDING"
            elif i <= 153:
                st = "REJECTED"
            else:
                st = "SUSPENDED"

            uid = ensure_user(
                f"{fn} {ln}",
                f"student{i:03d}@ssems.edu.pk",
                f"{code}-{str(batch)[2:]}-{i:03d}",
                dept,
                prog,
                sem,
                batch,
                f"+92-33{i % 5}-{4000000 + i * 137:07d}",
                st,
            )
            if st == "VERIFIED":
                verified_student_ids.append(uid)

        db.flush()

        # 5. Society General Memberships & Secretaries (~240+ memberships across 10 societies)
        soc_list = [society_ids[name] for name, _, _ in SOCIETIES_DATA]
        for s_idx, sid in enumerate(soc_list):
            pres_uid = president_by_society[sid]
            # Assign 1 General Secretary and 1 Treasurer per society from verified students
            sec_uid = verified_student_ids[(s_idx * 14) % len(verified_student_ids)]
            tres_uid = verified_student_ids[(s_idx * 14 + 1) % len(verified_student_ids)]
            ensure_membership(sid, sec_uid, "APPROVED", pres_uid)
            ensure_position(sid, sec_uid, "General Secretary", date(2026, 8, 10))
            ensure_membership(sid, tres_uid, "APPROVED", pres_uid)
            ensure_position(sid, tres_uid, "Treasurer", date(2026, 8, 10))

            # Add ~22 members per society (18 APPROVED, 2 PENDING, 1 REJECTED, 1 LEFT)
            for m_offset in range(2, 24):
                stu_uid = verified_student_ids[(s_idx * 14 + m_offset) % len(verified_student_ids)]
                if m_offset <= 19:
                    m_st = "APPROVED"
                elif m_offset <= 21:
                    m_st = "PENDING"
                elif m_offset == 22:
                    m_st = "REJECTED"
                else:
                    m_st = "LEFT"
                ensure_membership(sid, stu_uid, m_st, pres_uid)

        db.flush()

        # 6. Build 80 Academic-Year Events (Aug 2026 - Jul 2027) respecting existing 4 events & zero venue overlaps
        existing_events = list(
            db.execute(text("""
                SELECT event_id, society_id, venue_id, title, start_datetime, end_datetime, capacity, status
                FROM events
            """)).mappings()
        )
        # Track occupied venue intervals: list of (venue_id, start, end)
        occupied_slots: list[tuple[int, datetime, datetime]] = [
            (e["venue_id"], e["start_datetime"], e["end_datetime"])
            for e in existing_events
            if e["venue_id"] is not None and e["status"] in ("DRAFT", "PUBLISHED", "COMPLETED")
        ]
        existing_titles = {e["title"].strip().lower(): e["event_id"] for e in existing_events}

        # Count existing events per (year, month) in Aug 2026 - Jul 2027
        existing_month_counts: dict[tuple[int, int], int] = {}
        for e in existing_events:
            dt = e["start_datetime"]
            existing_month_counts[(dt.year, dt.month)] = existing_month_counts.get((dt.year, dt.month), 0) + 1

        # Flatten society templates into a balanced cyclic schedule across all 10 societies
        soc_template_cursors = {name: 0 for name, _, _ in SOCIETIES_DATA}
        soc_names = [name for name, _, _ in SOCIETIES_DATA]
        soc_cursor = 0

        def find_free_slot(year: int, month: int, day_hint: int, v_idx_hint: int, cap_target: int):
            # Try days 2..27 and venues until non-overlapping slot found
            for day_delta in range(0, 25):
                day = ((day_hint + day_delta - 2) % 26) + 2
                for hour in (10, 14, 17):
                    for v_offset in range(len(venues)):
                        venue = venues[(v_idx_hint + v_offset) % len(venues)]
                        if venue["capacity"] < 40 and cap_target > venue["capacity"]:
                            continue
                        start_dt = datetime(year, month, day, hour, 0)
                        end_dt = start_dt + timedelta(hours=2 if hour != 10 else 3)
                        conflict = any(
                            vid == venue["venue_id"] and start_dt < o_end and end_dt > o_start
                            for vid, o_start, o_end in occupied_slots
                        )
                        if not conflict:
                            occupied_slots.append((venue["venue_id"], start_dt, end_dt))
                            return venue, start_dt, end_dt
            raise RuntimeError(f"Could not find free venue slot in {year}-{month:02d}")

        seeded_event_ids: list[int] = []
        event_num_global = 0
        for year, month, target_total in MONTHLY_TOTAL_TARGETS:
            already = existing_month_counts.get((year, month), 0)
            needed = max(0, target_total - already)
            for k in range(needed):
                event_num_global += 1
                s_name = soc_names[soc_cursor % len(soc_names)]
                soc_cursor += 1
                sid = society_ids[s_name]
                templates = EVENT_TEMPLATES_BY_SOCIETY[s_name]
                t_idx = soc_template_cursors[s_name]
                soc_template_cursors[s_name] += 1
                base_title, cat_name, base_desc = templates[t_idx % len(templates)]
                title = base_title if t_idx < len(templates) else f"{base_title} (Spring Edition)"

                # If title already exists, skip creating duplicate
                if title.lower() in existing_titles:
                    seeded_event_ids.append(existing_titles[title.lower()])
                    continue

                cap_want = rng.choice([45, 50, 60, 80, 100, 120])
                venue, start_dt, end_dt = find_free_slot(
                    year, month, day_hint=3 + k * 3, v_idx_hint=(event_num_global + k) % len(venues), cap_target=cap_want
                )
                capacity = min(cap_want, int(venue["capacity"]))
                deadline = start_dt - timedelta(days=1, hours=4)

                # Realistic status based on NOW_REF = 2026-12-01
                if start_dt < NOW_REF:
                    status = "CANCELLED" if (event_num_global in (11, 24)) else "COMPLETED"
                else:
                    if event_num_global % 17 == 0:
                        status = "DRAFT"
                    elif event_num_global % 23 == 0:
                        status = "CANCELLED"
                    else:
                        status = "PUBLISHED"

                cat_id = categories.get(cat_name)
                creator = president_by_society[sid]

                res = db.execute(
                    text("""
                        INSERT INTO events (
                            society_id, category_id, venue_id, title, description,
                            start_datetime, end_datetime, registration_deadline,
                            capacity, status, created_by
                        )
                        VALUES (
                            :sid, :cid, :vid, :title, :desc,
                            :start_dt, :end_dt, :deadline,
                            :cap, :status, :creator
                        )
                    """),
                    {
                        "sid": sid,
                        "cid": cat_id,
                        "vid": venue["venue_id"],
                        "title": title,
                        "desc": base_desc,
                        "start_dt": start_dt,
                        "end_dt": end_dt,
                        "deadline": deadline,
                        "cap": capacity,
                        "status": status,
                        "creator": creator,
                    },
                )
                eid = res.lastrowid
                existing_titles[title.lower()] = eid
                seeded_event_ids.append(eid)

        db.flush()

        # Fetch all events cleanly for downstream relationships
        all_events = list(
            db.execute(text("""
                SELECT event_id, society_id, venue_id, title, start_datetime, end_datetime,
                       registration_deadline, capacity, status, created_by
                FROM events
                ORDER BY start_datetime ASC
            """)).mappings()
        )

        # 7. Event Team Assignments
        task_titles = ["Registration Desk", "Stage & AV Coordination", "Guest Hospitality", "Logistics & Seating"]
        for ev in all_events:
            if ev["status"] == "DRAFT":
                continue
            sid = ev["society_id"]
            team_uids = team_by_society.get(sid, [])
            pres_uid = president_by_society.get(sid, demo_admin_id)
            for idx_t, t_uid in enumerate(team_uids):
                task_title = task_titles[(ev["event_id"] + idx_t) % len(task_titles)]
                exists = db.execute(
                    text("""
                        SELECT 1 FROM event_team_assignments
                        WHERE event_id = :eid AND user_id = :uid AND task_title = :tt
                    """),
                    {"eid": ev["event_id"], "uid": t_uid, "tt": task_title},
                ).first()
                if not exists:
                    a_status = "COMPLETED" if ev["status"] == "COMPLETED" and ev["start_datetime"] < NOW_REF else (
                        "IN_PROGRESS" if ev["start_datetime"] <= NOW_REF + timedelta(days=15) else "ASSIGNED"
                    )
                    db.execute(
                        text("""
                            INSERT INTO event_team_assignments
                                (event_id, user_id, task_title, task_description, assignment_status, assigned_by)
                            VALUES (:eid, :uid, :tt, :td, :st, :ab)
                        """),
                        {
                            "eid": ev["event_id"],
                            "uid": t_uid,
                            "tt": task_title,
                            "td": f"Coordinate {task_title.lower()} for {ev['title']}",
                            "st": a_status,
                            "ab": pres_uid,
                        },
                    )

        db.flush()

        # 8. Registrations (~550+ across COMPLETED and PUBLISHED events) + Attendance for past COMPLETED events
        for ev in all_events:
            if ev["status"] not in ("PUBLISHED", "COMPLETED"):
                continue

            existing_reg_count = db.execute(
                text("SELECT COUNT(*) FROM event_registrations WHERE event_id = :eid"),
                {"eid": ev["event_id"]},
            ).scalar()
            if existing_reg_count > 0:
                continue

            cap = int(ev["capacity"])
            is_past_completed = ev["status"] == "COMPLETED" and ev["start_datetime"] < NOW_REF

            # Choose realistic registrant count: some full with waitlist, others 8-14 attendees
            if ev["event_id"] % 5 == 0 and cap <= 60:
                reg_target = min(cap, 45)
                waitlist_target = 3
            else:
                reg_target = min(cap, rng.randint(6, 11))
                waitlist_target = 0

            cancel_target = 1 if ev["event_id"] % 2 == 0 else 0
            total_needed = reg_target + waitlist_target + cancel_target
            sample_students = rng.sample(verified_student_ids, k=min(total_needed, len(verified_student_ids)))

            deadline = ev["registration_deadline"] or (ev["start_datetime"] - timedelta(days=1))
            reg_time_base = min(NOW_REF - timedelta(hours=2), deadline - timedelta(days=2))
            team_uids = team_by_society.get(ev["society_id"], [demo_admin_id])

            for idx_s, uid in enumerate(sample_students):
                if idx_s < reg_target:
                    r_status = "REGISTERED"
                elif idx_s < reg_target + waitlist_target:
                    r_status = "WAITLISTED"
                else:
                    r_status = "CANCELLED"

                reg_ts = reg_time_base - timedelta(hours=idx_s * 2)
                res_r = db.execute(
                    text("""
                        INSERT INTO event_registrations (event_id, user_id, registration_status, registered_at)
                        VALUES (:eid, :uid, :st, :ts)
                    """),
                    {"eid": ev["event_id"], "uid": uid, "st": r_status, "ts": reg_ts},
                )
                reg_id = res_r.lastrowid

                # Mark attendance ONLY for past COMPLETED events and REGISTERED participants
                if is_past_completed and r_status == "REGISTERED":
                    roll = rng.random()
                    if roll < 0.72:
                        att_st = "PRESENT"
                    elif roll < 0.87:
                        att_st = "ABSENT"
                    elif roll < 0.97:
                        att_st = "LATE"
                    else:
                        att_st = "EXCUSED"

                    db.execute(
                        text("""
                            INSERT INTO attendance (registration_id, attendance_status, marked_by, marked_at, remarks)
                            VALUES (:rid, :st, :mb, :ma, :rem)
                        """),
                        {
                            "rid": reg_id,
                            "st": att_st,
                            "mb": team_uids[idx_s % len(team_uids)],
                            "ma": ev["end_datetime"],
                            "rem": "Checked in on time" if att_st == "PRESENT" else None,
                        },
                    )

        db.flush()

        # 9. Resource Allocations (respecting concurrent overlaps & event status)
        for ev in all_events:
            if ev["status"] not in ("PUBLISHED", "COMPLETED"):
                continue
            has_alloc = db.execute(
                text("SELECT 1 FROM resource_allocations WHERE event_id = :eid LIMIT 1"),
                {"eid": ev["event_id"]},
            ).first()
            if has_alloc:
                continue

            pres_uid = president_by_society.get(ev["society_id"], demo_admin_id)
            alloc_status = "RETURNED" if ev["status"] == "COMPLETED" else "RESERVED"
            chosen_res = rng.sample(resources, k=min(2, len(resources)))
            for r_item in chosen_res:
                overlapping = db.execute(
                    text("""
                        SELECT COALESCE(SUM(quantity), 0)
                        FROM resource_allocations
                        WHERE resource_id = :rid
                          AND allocation_status = 'RESERVED'
                          AND allocation_start < :end_dt
                          AND allocation_end > :start_dt
                    """),
                    {
                        "rid": r_item["resource_id"],
                        "start_dt": ev["start_datetime"],
                        "end_dt": ev["end_datetime"],
                    },
                ).scalar()
                avail = int(r_item["quantity_available"]) - int(overlapping)
                if avail <= 0:
                    continue
                qty = min(avail, rng.randint(1, min(3, avail)))
                db.execute(
                    text("""
                        INSERT INTO resource_allocations
                            (resource_id, event_id, quantity, allocation_start, allocation_end, allocation_status, allocated_by)
                        VALUES (:rid, :eid, :qty, :sd, :ed, :st, :ab)
                    """),
                    {
                        "rid": r_item["resource_id"],
                        "eid": ev["event_id"],
                        "qty": qty,
                        "sd": ev["start_datetime"],
                        "ed": ev["end_datetime"],
                        "st": alloc_status,
                        "ab": pres_uid,
                    },
                )

        db.flush()

        # 10. Finance: Event Budgets & Expenses (PKR, expenses consistent with budgets)
        expense_categories = [
            "Venue Setup & Sound",
            "Refreshments & Catering",
            "Printing & Event Banners",
            "Equipment & Logistics",
            "Transportation",
            "Marketing & Social Media",
            "Stage Decorations",
            "Miscellaneous Supplies",
        ]
        for ev in all_events:
            if ev["status"] == "CANCELLED":
                continue
            has_budget = db.execute(
                text("SELECT budget_id FROM event_budgets WHERE event_id = :eid"),
                {"eid": ev["event_id"]},
            ).first()
            if has_budget:
                continue

            pres_uid = president_by_society.get(ev["society_id"], demo_admin_id)
            budget_amt = Decimal(rng.choice([15000, 25000, 35000, 50000, 75000, 100000]))
            db.execute(
                text("""
                    INSERT INTO event_budgets (event_id, approved_amount, currency, approved_by, approved_at, notes)
                    VALUES (:eid, :amt, 'PKR', :ab, :at, :notes)
                """),
                {
                    "eid": ev["event_id"],
                    "amt": budget_amt,
                    "ab": demo_admin_id,
                    "at": min(NOW_REF, ev["start_datetime"] - timedelta(days=7)),
                    "notes": f"Approved academic year budget for {ev['title']}",
                },
            )

            # Generate 2-3 expenses summing below budget_amt
            num_exp = 3 if ev["status"] == "COMPLETED" else 2
            remaining = float(budget_amt) * 0.85
            titles = rng.sample(expense_categories, k=num_exp)
            for idx_ex, ex_title in enumerate(titles):
                if remaining < 1500:
                    break
                amt = round(min(remaining * 0.55, rng.uniform(1500, remaining * 0.6)), 2)
                remaining -= amt
                if ev["status"] == "COMPLETED":
                    ex_status = "REJECTED" if (ev["event_id"] % 9 == 0 and idx_ex == num_exp - 1) else "APPROVED"
                else:
                    ex_status = "APPROVED" if idx_ex == 0 else "PENDING"

                ex_date = min(NOW_REF.date(), ev["start_datetime"].date())
                db.execute(
                    text("""
                        INSERT INTO expenses
                            (event_id, expense_title, amount, expense_date, receipt_reference, recorded_by, approval_status)
                        VALUES (:eid, :title, :amt, :edate, :rec, :rb, :st)
                    """),
                    {
                        "eid": ev["event_id"],
                        "title": ex_title,
                        "amt": Decimal(f"{amt:.2f}"),
                        "edate": ex_date,
                        "rec": f"RCPT-{ev['event_id']:03d}-{idx_ex + 1:02d}",
                        "rb": pres_uid,
                        "st": ex_status,
                    },
                )

        db.flush()

        # 11. Guests & Event Guests
        guest_ids: list[int] = []
        for g_name, g_email, g_phone, g_org in GUESTS_DATA:
            gid = db.execute(
                text("SELECT guest_id FROM guests WHERE email = :email"),
                {"email": g_email},
            ).scalar()
            if not gid:
                res_g = db.execute(
                    text("INSERT INTO guests (full_name, email, phone, organization) VALUES (:n, :e, :p, :o)"),
                    {"n": g_name, "e": g_email, "p": g_phone, "o": g_org},
                )
                gid = res_g.lastrowid
            guest_ids.append(gid)

        guest_roles = ["Keynote Speaker", "Panelist", "Chief Guest", "Competition Judge", "Workshop Trainer"]
        for ev in all_events:
            if ev["status"] not in ("PUBLISHED", "COMPLETED"):
                continue
            if ev["event_id"] % 2 != 0:
                continue
            has_eg = db.execute(
                text("SELECT 1 FROM event_guests WHERE event_id = :eid LIMIT 1"),
                {"eid": ev["event_id"]},
            ).first()
            if not has_eg:
                gid = guest_ids[ev["event_id"] % len(guest_ids)]
                inv_st = "ATTENDED" if ev["status"] == "COMPLETED" and ev["start_datetime"] < NOW_REF else "CONFIRMED"
                db.execute(
                    text("""
                        INSERT INTO event_guests (event_id, guest_id, guest_role, invitation_status)
                        VALUES (:eid, :gid, :role, :st)
                    """),
                    {
                        "eid": ev["event_id"],
                        "gid": gid,
                        "role": guest_roles[ev["event_id"] % len(guest_roles)],
                        "st": inv_st,
                    },
                )

        db.flush()

        # 12. Event Feedback (for past COMPLETED events from PRESENT/LATE attendees)
        for ev in all_events:
            if not (ev["status"] == "COMPLETED" and ev["start_datetime"] < NOW_REF):
                continue
            has_fb = db.execute(
                text("SELECT 1 FROM event_feedback WHERE event_id = :eid LIMIT 1"),
                {"eid": ev["event_id"]},
            ).first()
            if has_fb:
                continue

            attendees = db.execute(
                text("""
                    SELECT er.user_id
                    FROM event_registrations er
                    JOIN attendance a ON a.registration_id = er.registration_id
                    WHERE er.event_id = :eid
                      AND er.registration_status = 'REGISTERED'
                      AND a.attendance_status IN ('PRESENT', 'LATE')
                    LIMIT 5
                """),
                {"eid": ev["event_id"]},
            ).scalars().all()

            for idx_fb, uid in enumerate(attendees):
                rating = rng.choices([5, 4, 3, 2], weights=[45, 35, 15, 5])[0]
                db.execute(
                    text("""
                        INSERT INTO event_feedback (event_id, user_id, rating, comments, submitted_at)
                        VALUES (:eid, :uid, :rat, :com, :sub)
                    """),
                    {
                        "eid": ev["event_id"],
                        "uid": uid,
                        "rat": rating,
                        "com": FEEDBACK_COMMENTS[(ev["event_id"] + idx_fb) % len(FEEDBACK_COMMENTS)],
                        "sub": ev["end_datetime"] + timedelta(hours=3 + idx_fb),
                    },
                )

        db.flush()

        # 13. Notifications & Clearly Labeled Demo Audit Logs
        notif_seeded = db.execute(
            text("SELECT 1 FROM notifications WHERE title = 'Event Published' LIMIT 1")
        ).first()
        if not notif_seeded:
            scenarios = [
                ("Event Published", "A new campus event has been published and is open for registration.", "EVENT"),
                ("Registration Confirmed", "Your spot for the upcoming society event is confirmed.", "REGISTRATION"),
                ("Registration Cancelled", "Your event registration cancellation has been processed.", "REGISTRATION"),
                ("Event Updated", "Schedule or venue details were updated for an event you follow.", "EVENT"),
                ("Membership Approved", "Your society membership application has been approved.", "MEMBERSHIP"),
                ("Event Cancelled", "An event you registered for has been cancelled by the organizers.", "EVENT"),
                ("Attendance Marked", "Your attendance for a completed event has been recorded.", "ATTENDANCE"),
            ]
            target_users = [demo_admin_id] + list(president_by_society.values()) + verified_student_ids[:30]
            for idx_n, uid in enumerate(target_users):
                for s_i in range(3):
                    t_title, t_msg, t_type = scenarios[(idx_n + s_i) % len(scenarios)]
                    db.execute(
                        text("""
                            INSERT INTO notifications (user_id, title, message, notification_type, is_read)
                            VALUES (:uid, :title, :msg, :ntype, :read)
                        """),
                        {
                            "uid": uid,
                            "title": t_title,
                            "msg": t_msg,
                            "ntype": t_type,
                            "read": 1 if s_i == 0 else 0,
                        },
                    )

        audit_seeded = db.execute(
            text("SELECT 1 FROM audit_logs WHERE action = 'DEMO_SEED_SOCIETY_POPULATED' LIMIT 1")
        ).first()
        if not audit_seeded:
            demo_audits = [
                (demo_admin_id, "DEMO_SEED_SOCIETY_POPULATED", "societies", sid, {"seeded_demo": True, "society_id": sid})
                for sid in soc_list
            ] + [
                (president_by_society[ev["society_id"]], "DEMO_SEED_EVENT_CREATED", "events", ev["event_id"], {"seeded_demo": True, "title": ev["title"], "status": ev["status"]})
                for ev in all_events[:25]
            ]
            for actor_id, act, ent, eid, payload in demo_audits:
                db.execute(
                    text("""
                        INSERT INTO audit_logs (user_id, action, entity_name, entity_id, new_values, ip_address)
                        VALUES (:uid, :act, :ent, :eid, :nv, '127.0.0.1')
                    """),
                    {
                        "uid": actor_id,
                        "act": act,
                        "ent": ent,
                        "eid": eid,
                        "nv": json.dumps(payload),
                    },
                )

        db.commit()
        print("Database seeding completed successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
