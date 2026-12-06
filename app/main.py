"""Punkt wejścia aplikacji EduEvent (FastAPI).

Uruchomienie:  py -m uvicorn app.main:app --reload
Dokumentacja:  http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import Base, get_engine, get_session_factory
from app.core.security import hash_password

from app.users import models as _users_models  # noqa: F401
from app.users.models import Role, RoleName, User
from app.users.routers import auth_router, role_router, user_router
from app.users.seed import seed_admin, seed_roles

from app.events import models as _events_models  # noqa: F401
from app.events.models import Category, Event
from app.events.routers import categories_router, events_router

from app.calendar_notifications import models as _cal_models  # noqa: F401
from app.calendar_notifications.models import Registration
from app.calendar_notifications.routers import calendar_router, notification_router
from app.calendar_notifications.scheduler import ReminderScheduler

reminder_scheduler = ReminderScheduler()


def seed_demo_data(db: Session) -> None:
    if db.query(Category).first() is not None:
        return

    org = db.query(User).filter_by(email="organizer@eduevent.pl").first()
    if org is None:
        org_role = db.query(Role).filter_by(name=RoleName.ORGANIZER.value).one()
        org = User(
            email="organizer@eduevent.pl",
            password_hash=hash_password("Haslo1234"),
            first_name="Jan",
            last_name="Organizator",
            role=org_role,
        )
        db.add(org)
        db.flush()

    cats = [
        Category(name="Warsztaty", description="Praktyczne zajęcia warsztatowe", is_active=True),
        Category(name="Konferencja", description="Wydarzenia konferencyjne", is_active=True),
    ]
    db.add_all(cats)
    db.flush()

    now = datetime.now(timezone.utc)
    ev1 = Event(
        organizer_id=org.id,
        category_id=cats[0].id,
        title="Warsztaty FastAPI",
        description="Praktyczne warsztaty z FastAPI i SQLAlchemy.",
        start_time=now + timedelta(hours=5),
        end_time=now + timedelta(hours=7),
        location="FTIMS - Aula A",
        status="published",
        visibility="public",
    )
    ev2 = Event(
        organizer_id=org.id,
        category_id=cats[1].id,
        title="Spotkanie koła naukowego",
        description="Wydarzenie wewnętrzne dla studentów.",
        start_time=now + timedelta(hours=10),
        end_time=now + timedelta(hours=12),
        location="FTIMS - Sala 102",
        status="published",
        visibility="logged_in",
    )
    db.add_all([ev1, ev2])
    db.flush()

    first_user = db.query(User).order_by(User.id.asc()).first()
    if first_user:
        db.add_all([
            Registration(user_id=first_user.id, event_id=ev1.id, status="confirmed"),
            Registration(user_id=first_user.id, event_id=ev2.id, status="confirmed"),
        ])
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=get_engine())
    with get_session_factory()() as db:
        seed_roles(db)
        seed_admin(db, get_settings())
        seed_demo_data(db)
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

    # Moduł 1
    app.include_router(auth_router)
    app.include_router(user_router)
    app.include_router(role_router)

    # Moduł 2
    app.include_router(events_router)
    app.include_router(categories_router)

    # Moduł 4
    app.include_router(calendar_router)
    app.include_router(notification_router)

    @app.get("/health", tags=["System"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()