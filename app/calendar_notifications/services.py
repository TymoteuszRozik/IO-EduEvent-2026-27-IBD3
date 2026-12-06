import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.calendar_notifications.models import Notification
from app.calendar_notifications.repositories import CalendarRepository, NotificationRepository
from app.calendar_notifications.schemas import (
    CalendarEventDTO,
    CalendarFilterDTO,
    ConflictCheckDTO,
    ConflictResponseDTO,
    NotificationCreateDTO,
    NotificationType,
)


def normalize_location(location: Optional[str]) -> Optional[str]:
    if not location:
        return None
    cleaned = re.sub(r"\s+", " ", location.strip().lower())
    if not cleaned:
        return None
    if cleaned.startswith("online") or cleaned.startswith("inne") or "http" in cleaned:
        return None
    return cleaned


class CalendarService:
    def __init__(self, calendar_repo: CalendarRepository):
        self.calendar_repo = calendar_repo

    def get_calendar_events(
        self,
        filters: CalendarFilterDTO,
        user_id: Optional[int] = None,
    ) -> List[CalendarEventDTO]:
        rows = self.calendar_repo.find_published_events(
            filters=filters,
            include_logged_in=user_id is not None,
        )

        registered_ids = (
            set(self.calendar_repo.find_registered_event_ids(user_id))
            if user_id is not None
            else set()
        )

        result: List[CalendarEventDTO] = []
        for event, category_name in rows:
            is_reg = event.id in registered_ids
            if filters.only_registered and not is_reg:
                continue

            result.append(
                CalendarEventDTO(
                    id=event.id,
                    title=event.title,
                    start_time=event.start_time,
                    end_time=event.end_time,
                    location=event.location,
                    category_name=category_name or "Brak kategorii",
                    is_registered=is_reg,
                )
            )
        return result

    def detect_conflicts(self, data: ConflictCheckDTO) -> ConflictResponseDTO:
        normalized_loc = normalize_location(data.location)
        if normalized_loc is None:
            return ConflictResponseDTO(has_conflict=False, conflicting_event_ids=[])

        overlapping = self.calendar_repo.find_overlapping_events(
            start_time=data.start_time,
            end_time=data.end_time,
            normalized_location=normalized_loc,
            exclude_id=data.exclude_event_id,
        )
        conflicting_ids = [event.id for event in overlapping]
        return ConflictResponseDTO(
            has_conflict=len(conflicting_ids) > 0,
            conflicting_event_ids=conflicting_ids,
        )


class NotificationService:
    def __init__(self, notification_repo: NotificationRepository):
        self.notification_repo = notification_repo

    def send_notification(self, data: NotificationCreateDTO) -> Notification:
        notification = Notification(
            user_id=data.user_id,
            event_id=data.event_id,
            type=data.type.value,
            message=data.message,
            is_read=False,
        )
        return self.notification_repo.save(notification)

    def get_user_history(self, user_id: int) -> List[Notification]:
        return self.notification_repo.find_by_user(user_id)

    def get_unread_count(self, user_id: int) -> int:
        return self.notification_repo.count_unread(user_id)

    def mark_notification_read(self, notification_id: int, user_id: int) -> Notification:
        notification = self.notification_repo.find_by_id(notification_id)
        if notification is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Powiadomienie nie istnieje.",
            )
        if notification.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Brak dostępu do powiadomienia innego użytkownika.",
            )
        notification.mark_as_read()
        return self.notification_repo.save(notification)

    def generate_upcoming_reminders(self, hours_before: int = 24) -> int:
        now = datetime.now(timezone.utc)
        window_end = now + timedelta(hours=hours_before)

        pairs = self.notification_repo.find_upcoming_registrations(now, window_end)
        created_count = 0

        for user_id, event_id, title, start_time in pairs:
            if self.notification_repo.exists_reminder(user_id, event_id):
                continue

            reminder = Notification(
                user_id=user_id,
                event_id=event_id,
                type=NotificationType.reminder.value,
                message=f"Przypomnienie: wydarzenie '{title}' rozpoczyna się {start_time.strftime('%Y-%m-%d %H:%M')}.",
                is_read=False,
            )
            try:
                self.notification_repo.save(reminder)
                created_count += 1
            except IntegrityError:
                self.notification_repo.db_session.rollback()

        return created_count