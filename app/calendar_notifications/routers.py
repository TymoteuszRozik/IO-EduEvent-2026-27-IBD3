from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.calendar_notifications.dependencies import (
    DummyUser as User,
    get_current_user,
    get_optional_user,
    require_organizer,
)
from app.calendar_notifications.repositories import CalendarRepository, NotificationRepository
from app.calendar_notifications.schemas import (
    CalendarEventDTO,
    CalendarFilterDTO,
    CalendarViewMode,
    ConflictCheckDTO,
    ConflictResponseDTO,
    NotificationCreateDTO,
    NotificationResponseDTO,
)
from app.calendar_notifications.services import CalendarService, NotificationService

calendar_router = APIRouter(prefix="/calendar", tags=["Moduł 4: Kalendarz"])
notification_router = APIRouter(prefix="/notifications", tags=["Moduł 4: Powiadomienia"])


def get_calendar_service(db: Session = Depends(get_db)) -> CalendarService:
    return CalendarService(CalendarRepository(db))


def get_notification_service(db: Session = Depends(get_db)) -> NotificationService:
    return NotificationService(NotificationRepository(db))


@calendar_router.get("", response_model=List[CalendarEventDTO])
def get_calendar(
    date_from: datetime = Query(..., description="Początek zakresu (ISO 8601)"),
    date_to: datetime = Query(..., description="Koniec zakresu (ISO 8601)"),
    view_mode: CalendarViewMode = Query(default=CalendarViewMode.month),
    category_id: Optional[int] = Query(default=None),
    location: Optional[str] = Query(default=None),
    organizer_id: Optional[int] = Query(default=None),
    only_registered: bool = Query(default=False),
    user: Optional[User] = Depends(get_optional_user),
    service: CalendarService = Depends(get_calendar_service),
):
    if date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from nie może być późniejsze niż date_to",
        )
    filters = CalendarFilterDTO(
        view_mode=view_mode,
        date_from=date_from,
        date_to=date_to,
        category_id=category_id,
        location=location,
        organizer_id=organizer_id,
        only_registered=only_registered,
    )
    return service.get_calendar_events(filters=filters, user_id=user.id if user else None)


@calendar_router.get("/my", response_model=List[CalendarEventDTO])
def get_my_calendar(
    date_from: datetime = Query(...),
    date_to: datetime = Query(...),
    user: User = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    if date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from nie może być późniejsze niż date_to",
        )
    filters = CalendarFilterDTO(
        view_mode=CalendarViewMode.month,
        date_from=date_from,
        date_to=date_to,
        only_registered=True,
    )
    return service.get_calendar_events(filters=filters, user_id=user.id)


@calendar_router.post("/check-conflicts", response_model=ConflictResponseDTO)
def check_conflicts(
    data: ConflictCheckDTO,
    _organizer: User = Depends(require_organizer),
    service: CalendarService = Depends(get_calendar_service),
):
    return service.detect_conflicts(data)


@notification_router.get("", response_model=List[NotificationResponseDTO])
def get_my_notifications(
    user: User = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    return service.get_user_history(user.id)


@notification_router.get("/unread-count")
def get_unread_count(
    user: User = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    return {"unread_count": service.get_unread_count(user.id)}


@notification_router.patch("/{notification_id}/read", response_model=NotificationResponseDTO)
def mark_as_read(
    notification_id: int,
    user: User = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    return service.mark_notification_read(notification_id, user.id)


@notification_router.post(
    "",
    response_model=NotificationResponseDTO,
    status_code=status.HTTP_201_CREATED,
)
def create_notification(
    data: NotificationCreateDTO,
    _user: User = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    return service.send_notification(data)


@notification_router.post("/trigger-reminders")
def trigger_reminders_manual(
    hours_before: int = 24,
    _organizer: User = Depends(require_organizer),
    service: NotificationService = Depends(get_notification_service),
):
    created = service.generate_upcoming_reminders(hours_before=hours_before)
    return {"created_reminders": created}