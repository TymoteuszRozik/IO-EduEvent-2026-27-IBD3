from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from app.events.models import Category, Event


class CategoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self, q: Optional[str] = None) -> List[Category]:
        query = self.db.query(Category)
        if q:
            query = query.filter(Category.name.ilike(f"{q.strip()}%"))
        return query.order_by(Category.id.asc()).all()

    def get_by_id(self, category_id: int) -> Optional[Category]:
        return self.db.query(Category).filter(Category.id == category_id).first()


class EventRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, event: Event) -> Event:
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def get_by_id(self, event_id: int) -> Optional[Tuple[Event, Optional[str]]]:
        return (
            self.db.query(Event, Category.name)
            .outerjoin(Category, Event.category_id == Category.id)
            .filter(Event.id == event_id)
            .first()
        )

    def find_catalog(
        self,
        include_logged_in: bool,
        search: Optional[str] = None,
        category_id: Optional[int] = None,
        organizer_id: Optional[int] = None,
        location: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Tuple[Event, Optional[str]]]:
        query = (
            self.db.query(Event, Category.name)
            .outerjoin(Category, Event.category_id == Category.id)
            .filter(Event.status == "published")
        )
        if not include_logged_in:
            query = query.filter(Event.visibility == "public")
        if search:
            query = query.filter(Event.title.ilike(f"%{search.strip()}%"))
        if category_id is not None:
            query = query.filter(Event.category_id == category_id)
        if organizer_id is not None:
            query = query.filter(Event.organizer_id == organizer_id)
        if location:
            query = query.filter(Event.location.ilike(f"%{location.strip()}%"))
        if date_from is not None:
            query = query.filter(Event.start_time >= date_from)
        if date_to is not None:
            query = query.filter(Event.start_time <= date_to)

        return query.order_by(Event.start_time.asc()).offset(offset).limit(limit).all()
