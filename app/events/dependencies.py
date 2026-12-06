from dataclasses import dataclass
from typing import Optional
from fastapi import Header, HTTPException, status


@dataclass
class DummyUser:
    id: int
    role: str = "participant"


def get_optional_user(
    x_user_id: Optional[int] = Header(default=None, alias="X-User-Id"),
    x_user_role: str = Header(default="participant", alias="X-User-Role"),
) -> Optional[DummyUser]:
    if x_user_id is None:
        return None
    return DummyUser(id=x_user_id, role=x_user_role.lower())


def get_current_user(
    x_user_id: Optional[int] = Header(default=None, alias="X-User-Id"),
    x_user_role: str = Header(default="participant", alias="X-User-Role"),
) -> DummyUser:
    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Brak autoryzacji (podaj nagłówek X-User-Id).",
        )
    return DummyUser(id=x_user_id, role=x_user_role.lower())


def require_organizer(
    x_user_id: Optional[int] = Header(default=None, alias="X-User-Id"),
    x_user_role: str = Header(default="organizer", alias="X-User-Role"),
) -> DummyUser:
    user = get_current_user(x_user_id, x_user_role)
    if user.role not in ("organizer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Wymagana rola organizer lub admin.",
        )
    return user
