from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class EventStatus(str, Enum):
    draft = "draft"
    published = "published"
    archived = "archived"
    cancelled = "cancelled"


class EventVisibility(str, Enum):
    public = "public"
    logged_in = "logged_in"


class CategoryResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class EventCreateDTO(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    category_id: int = Field(gt=0)
    start_time: datetime
    end_time: datetime
    location: Optional[str] = Field(default=None, max_length=255)
    speaker: Optional[str] = Field(default=None, max_length=255)
    price: Decimal = Field(default=Decimal("0.00"), ge=0)
    registration_required: bool = True
    capacity: Optional[int] = Field(default=None, gt=0)
    status: EventStatus = EventStatus.draft
    visibility: EventVisibility = EventVisibility.public

    @model_validator(mode="after")
    def validate_rules(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time musi być późniejsze niż start_time")
        if not self.registration_required and self.capacity is not None:
            raise ValueError("capacity można ustawić tylko przy registration_required = true")
        if self.status not in (EventStatus.draft, EventStatus.published):
            raise ValueError("Nowe wydarzenie może mieć status tylko draft lub published")
        return self


class EventUpdateDTO(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    category_id: int = Field(gt=0)
    start_time: datetime
    end_time: datetime
    location: Optional[str] = Field(default=None, max_length=255)
    speaker: Optional[str] = Field(default=None, max_length=255)
    price: Decimal = Field(default=Decimal("0.00"), ge=0)
    registration_required: bool = True
    capacity: Optional[int] = Field(default=None, gt=0)
    visibility: EventVisibility = EventVisibility.public

    @model_validator(mode="after")
    def validate_rules(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time musi być późniejsze niż start_time")
        if not self.registration_required and self.capacity is not None:
            raise ValueError("capacity można ustawić tylko przy registration_required = true")
        return self


class StatusChangeDTO(BaseModel):
    status: EventStatus


class EventResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organizer_id: int
    category_id: int
    category_name: Optional[str] = None
    title: str
    description: str
    start_time: datetime
    end_time: datetime
    location: Optional[str] = None
    speaker: Optional[str] = None
    price: Decimal
    registration_required: bool
    capacity: Optional[int] = None
    status: EventStatus
    visibility: EventVisibility
