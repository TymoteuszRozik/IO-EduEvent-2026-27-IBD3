from pydantic import BaseModel


class ActivityDTO(BaseModel):
    user_id: int
    email: str
    role: str
    events_created: int
    registrations: int
