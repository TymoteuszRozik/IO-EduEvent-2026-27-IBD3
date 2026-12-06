from datetime import datetime
from typing import List, Optional
from fastapi import HTTPException, status

from app.events.dependencies import DummyUser
from app.events.models import Event
from app.events.repositories import CategoryRepository, EventRepository
from app.events.schemas import (
    EventCreateDTO,
    EventResponseDTO,
    EventStatus,
    EventUpdateDTO,
)

ALLOWED_TRANSITIONS = {
    "draft": {"published", "cancelled"},
    "published": {"archived", "cancelled"},
    "archived": set(),
    "cancelled": set(),
}


def _to_dto(event: Event, category_name: Optional[str]) -> EventResponseDTO:
    dto = EventResponseDTO.model_validate(event)
    dto.category_name = category_name
    return dto


class EventService:
    def __init__(self, event_repo: EventRepository, category_repo: CategoryRepository):
        self.event_repo = event_repo
        self.category_repo = category_repo

    def create_event(self, data: EventCreateDTO, user: DummyUser) -> EventResponseDTO:
        category = self.category_repo.get_by_id(data.category_id)
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Podana kategoria nie istnieje.",
            )

        event = Event(
            organizer_id=user.id,
            category_id=data.category_id,
            title=data.title,
            description=data.description,
            start_time=data.start_time,
            end_time=data.end_time,
            location=data.location,
            speaker=data.speaker,
            price=data.price,
            registration_required=data.registration_required,
            capacity=data.capacity,
            status=data.status.value,
            visibility=data.visibility.value,
        )
        saved = self.event_repo.save(event)
        return _to_dto(saved, category.name)

    def get_catalog(
        self,
        user: Optional[DummyUser],
        search: Optional[str] = None,
        category_id: Optional[int] = None,
        organizer_id: Optional[int] = None,
        location: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[EventResponseDTO]:
        rows = self.event_repo.find_catalog(
            include_logged_in=user is not None,
            search=search,
            category_id=category_id,
            organizer_id=organizer_id,
            location=location,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )
        return [_to_dto(ev, cat_name) for ev, cat_name in rows]

    def get_event_details(self, event_id: int, user: Optional[DummyUser]) -> EventResponseDTO:
        row = self.event_repo.get_by_id(event_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Wydarzenie nie istnieje.")
        event, cat_name = row

        is_owner_or_admin = user is not None and (getattr(user, "role_name", user.role) == "admin" or user.id == event.organizer_id)
        if event.status == "draft" and not is_owner_or_admin:
            raise HTTPException(status_code=404, detail="Wydarzenie nie istnieje.")
        if event.visibility == "logged_in" and user is None:
            raise HTTPException(status_code=404, detail="Wydarzenie nie istnieje.")

        return _to_dto(event, cat_name)

    def _get_for_edit(self, event_id: int, user: DummyUser) -> tuple[Event, Optional[str]]:
        row = self.event_repo.get_by_id(event_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Wydarzenie nie istnieje.")
        event, cat_name = row

        if getattr(user, "role_name", user.role) != "admin" and event.organizer_id != user.id:
            raise HTTPException(status_code=403, detail="Brak uprawnień do edycji tego wydarzenia.")
        if event.status in ("archived", "cancelled"):
            raise HTTPException(status_code=409, detail="Wydarzenie jest w stanie końcowym i nie można go edytować.")
        return event, cat_name

    def update_event(self, event_id: int, data: EventUpdateDTO, user: DummyUser) -> EventResponseDTO:
        event, _ = self._get_for_edit(event_id, user)
        category = self.category_repo.get_by_id(data.category_id)
        if category is None:
            raise HTTPException(status_code=422, detail="Podana kategoria nie istnieje.")

        event.title = data.title
        event.description = data.description
        event.category_id = data.category_id
        event.start_time = data.start_time
        event.end_time = data.end_time
        event.location = data.location
        event.speaker = data.speaker
        event.price = data.price
        event.registration_required = data.registration_required
        event.capacity = data.capacity
        event.visibility = data.visibility.value

        saved = self.event_repo.save(event)
        return _to_dto(saved, category.name)

    def change_status(self, event_id: int, new_status: EventStatus, user: DummyUser) -> EventResponseDTO:
        event, cat_name = self._get_for_edit(event_id, user)
        if event.status == new_status.value:
            return _to_dto(event, cat_name)
        if new_status.value not in ALLOWED_TRANSITIONS[event.status]:
            raise HTTPException(
                status_code=409,
                detail=f"Niedozwolona zmiana statusu: {event.status} -> {new_status.value}",
            )

        event.status = new_status.value
        saved = self.event_repo.save(event)
        return _to_dto(saved, cat_name)
