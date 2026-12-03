from pydantic import BaseModel


class UserSummaryDTO(BaseModel):
    id: int
    email: str
    role: str


class UserRoleUpdateDTO(BaseModel):
    role_id: int
