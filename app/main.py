from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI

from app.core.database import Base, SessionLocal, engine
from app.calendar_notifications.models import Category, Event, Registration
from app.calendar_notifications.routers import calendar_router, notification_router
from app.calendar_notifications.scheduler import ReminderScheduler

reminder_scheduler = ReminderScheduler()


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        if db.query(Category).first() is not None:
            return

        now = datetime.now(timezone.utc)
        cat1 = Category(name="Warsztaty")
        cat2 = Category(name="Konferencja")
        db.add_all([cat1, cat2])
        db.flush()

        ev1 = Event(
            title="Warsztaty FastAPI",
            status="published",
            visibility="public",
            start_time=now + timedelta(hours=5),
            end_time=now + timedelta(hours=7),
            location="FTIMS - Aula A",
            category_id=cat1.id,
            organizer_id=10,
        )
        ev2 = Event(
            title="Spotkanie dla studentów",
            status="published",
            visibility="logged_in",
            start_time=now + timedelta(hours=10),
            end_time=now + timedelta(hours=12),
            location="FTIMS - Sala 102",
            category_id=cat2.id,
            organizer_id=10,
        )
        ev3 = Event(
            title="Szkic wydarzenia (ukryty)",
            status="draft",
            visibility="public",
            start_time=now + timedelta(days=1),
            end_time=now + timedelta(days=1, hours=2),
            location="FTIMS - Aula A",
            category_id=cat2.id,
            organizer_id=11,
        )
        db.add_all([ev1, ev2, ev3])
        db.flush()

        db.add_all([
            Registration(user_id=1, event_id=ev1.id, status="confirmed"),
            Registration(user_id=1, event_id=ev2.id, status="confirmed"),
        ])
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_demo_data()
    reminder_scheduler.start()
    yield
    reminder_scheduler.shutdown()


app = FastAPI(
    title="EduEvent – Moduł 4 (Kalendarz i Powiadomienia)",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(calendar_router)
app.include_router(notification_router)