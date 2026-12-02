from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.api.events import router as events_router
from app.api.societies import router as societies_router
from app.api.members import router as members_router
from app.api.resources import router as resources_router
from app.api.reports import router as reports_router
from app.api.registrations import router as registrations_router
from app.api.venues import router as venues_router
from app.api.categories import router as categories_router
from app.api.positions import router as positions_router
from app.api.team import router as team_router
from app.api.finance import router as finance_router
from app.api.feedback import router as feedback_router
from app.api.guests import router as guests_router
from app.api.notifications import router as notifications_router
from app.api.audit import router as audit_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Student Society Event Management System Backend",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (
    auth_router,
    admin_router,
    events_router,
    societies_router,
    members_router,
    resources_router,
    reports_router,
    registrations_router,
    venues_router,
    categories_router,
    positions_router,
    team_router,
    finance_router,
    feedback_router,
    guests_router,
    notifications_router,
    audit_router,
):
    app.include_router(r, prefix=settings.API_V1_PREFIX)


@app.get("/")
def home():
    return {
        "message": "Welcome to SSEMS API",
        "status": "running",
        "project": "Student Society Event Management System",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
