"""Punkt wejścia aplikacji EduEvent (FastAPI).

Uruchomienie:  uvicorn app.main:app --reload
Dokumentacja:  http://localhost:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import Base, get_engine, get_session_factory
from app.users import models as _users_models  # noqa: F401
from app.users.routers import auth_router, role_router, user_router
from app.users.seed import seed_admin, seed_roles
from app.calendar_notifications import models as _cal_models  # noqa: F401
from app.calendar_notifications.routers import calendar_router, notification_router
from app.calendar_notifications.scheduler import ReminderScheduler

reminder_scheduler = ReminderScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=get_engine())
    with get_session_factory()() as db:
        seed_roles(db)
        seed_admin(db, get_settings())
    reminder_scheduler.start()
    yield
    reminder_scheduler.shutdown()


def create_app() -> FastAPI:
    app = FastAPI(title="EduEvent API", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    #modul1
    app.include_router(auth_router)
    app.include_router(user_router)
    app.include_router(role_router)

    #modul4
    app.include_router(calendar_router)
    app.include_router(notification_router)

    @app.get("/health", tags=["System"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()