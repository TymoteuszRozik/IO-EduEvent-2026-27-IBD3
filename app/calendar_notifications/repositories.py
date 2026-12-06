from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy import exists, func
from sqlalchemy.orm import Session

from app.events.models import Category, Event
from app.calendar_notifications.models import Notification, Registration
from app.calendar_notifications.schemas import CalendarFilterDTO, NotificationType


class CalendarRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def find_published_events(
        self,
        filters: CalendarFilterDTO,
        include_logged_in: bool,
    ) -> List[Tuple[Event, Optional[str]]]:
        query = (
            self.db_session.query(Event, Category.name)
            .outerjoin(Category, Event.category_id == Category.id)
            .filter(Event.status == "published")
            .filter(Event.start_time <= filters.date_to)
            .filter(Event.end_time >= filters.date_from)
        )

        if include_logged_in:
            query = query.filter(Event.visibility.in_(["public", "logged_in"]))
        else:
            query = query.filter(Event.visibility == "public")

        if filters.category_id is not None:
            query = query.filter(Event.category_id == filters.category_id)
        if filters.organizer_id is not None:
            query = query.filter(Event.organizer_id == filters.organizer_id)
        if filters.location:
            query = query.filter(Event.location.ilike(f"%{filters.location.strip()}%"))

        return query.order_by(Event.start_time.asc()).all()

    def find_registered_event_ids(self, user_id: int) -> List[int]:
        rows = (
            self.db_session.query(Registration.event_id)
            .filter(Registration.user_id == user_id)
            .filter(Registration.status == "confirmed")
            .all()
        )
        return [row[0] for row in rows]

    def find_overlapping_events(
        self,
        start_time: datetime,
        end_time: datetime,
        normalized_location: str,
        exclude_id: Optional[int] = None,
    ) -> List[Event]:
        query = (
            self.db_session.query(Event)
            .filter(Event.status == "published")
            .filter(Event.location.isnot(None))
            .filter(func.lower(func.trim(Event.location)) == normalized_location)
            .filter(Event.start_time < end_time)
            .filter(Event.end_time > start_time)
        )

        if exclude_id is not None:
            query = query.filter(Event.id != exclude_id)

        return query.all()


class NotificationRepository:
    def __init__(self, db_session: Session):
        self.db_session = db_session

    def save(self, notification: Notification) -> Notification:
        self.db_session.add(notification)
        self.db_session.commit()
        self.db_session.refresh(notification)
        return notification

    def find_by_user(self, user_id: int) -> List[Notification]:
        return (
            self.db_session.query(Notification)
            .filter(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .all()
        )

    def find_by_id(self, notification_id: int) -> Optional[Notification]:
        return (
            self.db_session.query(Notification)
            .filter(Notification.id == notification_id)
            .first()
        )

    def count_unread(self, user_id: int) -> int:
        return (
            self.db_session.query(Notification)
            .filter(Notification.user_id == user_id)
            .filter(Notification.is_read.is_(False))
            .count()
        )

    def exists_reminder(self, user_id: int, event_id: int) -> bool:
        return self.db_session.query(
            exists().where(
                Notification.user_id == user_id,
                Notification.event_id == event_id,
                Notification.type == NotificationType.reminder.value,
            )
        ).scalar()

    def find_upcoming_registrations(
        self,
        now: datetime,
        window_end: datetime,
    ) -> List[Tuple[int, int, str, datetime]]:
        return (
            self.db_session.query(
                Registration.user_id,
                Event.id,
                Event.title,
                Event.start_time,
            )
            .join(Event, Registration.event_id == Event.id)
            .filter(Event.status == "published")
            .filter(Registration.status == "confirmed")
            .filter(Event.start_time > now)
            .filter(Event.start_time <= window_end)
            .all()
        )