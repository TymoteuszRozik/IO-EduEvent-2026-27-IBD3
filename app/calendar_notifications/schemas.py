from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, model_validator


class CalendarViewMode(str, Enum):
    day = "day"
    week = "week"
    month = "month"


class NotificationType(str, Enum):
    signup = "signup"
    waitlist_promoted = "waitlist_promoted"
    event_updated = "event_updated"
    cancelled = "cancelled"
    reminder = "reminder"


class CalendarFilterDTO(BaseModel):
    view_mode: CalendarViewMode = CalendarViewMode.month
    date_from: datetime
    date_to: datetime
    category_id: Optional[int] = None
    location: Optional[str] = None
    organizer_id: Optional[int] = None
    only_registered: bool = False


class CalendarEventDTO(BaseModel):
    id: int
    title: str
    start_time: datetime
    end_time: datetime
    location: Optional[str] = None
    category_name: str
    is_registered: bool = False


class ConflictCheckDTO(BaseModel):
    start_time: datetime
    end_time: datetime
    location: Optional[str] = None
    exclude_event_id: Optional[int] = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_time >= self.end_time:
            raise ValueError("start_time musi być wcześniejsze niż end_time")
        return self


class ConflictResponseDTO(BaseModel):
    has_conflict: bool
    conflicting_event_ids: List[int]


class NotificationCreateDTO(BaseModel):
    user_id: int
    event_id: Optional[int] = None
    type: NotificationType
    message: str


class NotificationResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: Optional[int] = None
    type: NotificationType
    message: str
    is_read: bool
    created_at: datetime