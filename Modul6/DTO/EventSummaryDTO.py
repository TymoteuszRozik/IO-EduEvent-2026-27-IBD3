
from datetime import date
from pydantic import BaseModel

class EventSummaryDTO(BaseModel):
    id: int
    title: str
    date: date
    category: str
    organizer: str
    registrations: int