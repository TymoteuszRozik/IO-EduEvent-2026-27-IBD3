"""Publiczny interfejs modułu 1 dla INNYCH modułów (wywołania w tym samym procesie).

Inne moduły nie powinny same pisać zapytań do tabeli `users` — używają tych funkcji:

    from app.users import get_user_contacts
    contacts = get_user_contacts(db, [1, 2, 3])   # {1: UserContact(...), ...}
"""
from dataclasses import dataclass
from typing import Iterable

from sqlalchemy.orm import Session

from app.users.models import User
from app.users.repository import UserRepository


@dataclass(frozen=True)
class UserContact:
    """Dane potrzebne m.in. do powiadomień (moduł 4) i list uczestników (moduły 5, 6)."""

    id: int
    email: str
    first_name: str
    last_name: str
    role: str

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


def _to_contact(user: User) -> UserContact:
    return UserContact(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role_name,
    )


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return UserRepository(db).get_by_id(user_id)


def user_exists(db: Session, user_id: int) -> bool:
    return UserRepository(db).get_by_id(user_id) is not None


def get_user_contact(db: Session, user_id: int) -> UserContact | None:
    user = UserRepository(db).get_by_id(user_id)
    return _to_contact(user) if user else None


def get_user_contacts(db: Session, user_ids: Iterable[int]) -> dict[int, UserContact]:
    """Jedno zapytanie dla wielu użytkowników (np. lista zapisanych na wydarzenie)."""
    return {u.id: _to_contact(u) for u in UserRepository(db).get_by_ids(user_ids)}
