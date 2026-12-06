from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI

from app.core.database import Base, SessionLocal, engine
from app.events.models import Category, Event
from app.events.routers import categories_router, events_router


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        if db.query(Category).first() is not None:
            return
        cats = [
            Category(name="Naukowe"),
            Category(name="Konferencja"),
            Category(name="Warsztaty"),
            Category(name="Szkolenie"),
        ]
        db.add_all(cats)
        db.flush()

        now = datetime.now(timezone.utc)
        db.add_all([
            Event(
                organizer_id=1,
                category_id=cats[2].id,
                title="Warsztaty FastAPI",
                description="Praktyczne warsztaty z FastAPI i SQLAlchemy.",
                start_time=now + timedelta(days=2),
                end_time=now + timedelta(days=2, hours=2),
                location="FTIMS - Aula A",
                speaker="dr Jan Kowalski",
                status="published",
                visibility="public",
            ),
            Event(
                organizer_id=1,
                category_id=cats[0].id,
                title="Spotkanie koła naukowego",
                description="Spotkanie wewnętrzne dla studentów.",
                start_time=now + timedelta(days=5),
                end_time=now + timedelta(days=5, hours=2),
                location="FTIMS - Sala 102",
                status="published",
                visibility="logged_in",
            ),
        ])
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_demo_data()
    yield


app = FastAPI(title="EduEvent – Moduł 2 (Wydarzenia i Katalog)", lifespan=lifespan)
app.include_router(events_router)
app.include_router(categories_router)
