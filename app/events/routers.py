from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.events.dependencies import DummyUser, get_optional_user, require_organizer
from app.events.repositories import CategoryRepository, EventRepository
from app.events.schemas import (
    CategoryResponseDTO,
    EventCreateDTO,
    EventResponseDTO,
    EventUpdateDTO,
    StatusChangeDTO,
)
from app.events.services import EventService

events_router = APIRouter(prefix="/events", tags=["Moduł 2: Wydarzenia"])
categories_router = APIRouter(prefix="/categories", tags=["Moduł 2: Kategorie"])


def get_event_service(db: Session = Depends(get_db)) -> EventService:
    return EventService(EventRepository(db), CategoryRepository(db))


@events_router.post("", response_model=EventResponseDTO, status_code=status.HTTP_201_CREATED)
def create_event(
    data: EventCreateDTO,
    organizer: DummyUser = Depends(require_organizer),
    service: EventService = Depends(get_event_service),
):
    return service.create_event(data, organizer)


@events_router.get("", response_model=List[EventResponseDTO])
def get_events_catalog(
    search: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    organizer_id: Optional[int] = Query(default=None),
    location: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: Optional[DummyUser] = Depends(get_optional_user),
    service: EventService = Depends(get_event_service),
):
    return service.get_catalog(
        user=user,
        search=search,
        category_id=category_id,
        organizer_id=organizer_id,
        location=location,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )


@events_router.get("/{event_id}", response_model=EventResponseDTO)
def get_event_by_id(
    event_id: int,
    user: Optional[DummyUser] = Depends(get_optional_user),
    service: EventService = Depends(get_event_service),
):
    return service.get_event_details(event_id, user)


@events_router.put("/{event_id}", response_model=EventResponseDTO)
def update_event(
    event_id: int,
    data: EventUpdateDTO,
    organizer: DummyUser = Depends(require_organizer),
    service: EventService = Depends(get_event_service),
):
    return service.update_event(event_id, data, organizer)


@events_router.patch("/{event_id}/status", response_model=EventResponseDTO)
def change_event_status(
    event_id: int,
    data: StatusChangeDTO,
    organizer: DummyUser = Depends(require_organizer),
    service: EventService = Depends(get_event_service),
):
    return service.change_status(event_id, data.status, organizer)


@categories_router.get("", response_model=List[CategoryResponseDTO])
def list_categories(
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return CategoryRepository(db).list_all(q)
