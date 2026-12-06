"""Warstwa dostępu do danych (ORM) modułu 1."""
from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.users.exceptions import EmailAlreadyRegistered
from app.users.models import RevokedToken, Role, RoleName, User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def get_by_ids(self, user_ids: Iterable[int]) -> list[User]:
        ids = list(set(user_ids))
        if not ids:
            return []
        return list(self.db.scalars(select(User).where(User.id.in_(ids)).order_by(User.id)))

    def list_all(self, skip: int = 0, limit: int = 50) -> list[User]:
        stmt = select(User).order_by(User.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def count_by_role(self, role_name: RoleName) -> int:
        stmt = (
            select(func.count(User.id))
            .select_from(User)
            .join(Role, User.role_id == Role.id)
            .where(Role.name == role_name.value)
        )
        return self.db.scalar(stmt) or 0

    def create(self, user: User) -> User:
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError:
            # wyścig: ktoś zdążył zarejestrować ten sam e-mail (unikalny indeks w bazie)
            self.db.rollback()
            raise EmailAlreadyRegistered()
        self.db.refresh(user)
        return user

    def update(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user


class RoleRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, role_id: int) -> Role | None:
        return self.db.get(Role, role_id)

    def get_by_name(self, name: str) -> Role | None:
        return self.db.scalar(select(Role).where(Role.name == name))

    def list_all(self) -> list[Role]:
        return list(self.db.scalars(select(Role).order_by(Role.id)))


class TokenRepository:
    """Lista unieważnionych tokenów (wylogowanie)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def is_revoked(self, jti: str) -> bool:
        return self.db.get(RevokedToken, jti) is not None

    def revoke(self, jti: str, expires_at: datetime) -> None:
        if self.is_revoked(jti):
            return
        self.db.add(RevokedToken(jti=jti, expires_at=expires_at))
        # przy okazji sprzątamy wpisy tokenów, które i tak już wygasły
        self.db.execute(
            delete(RevokedToken).where(RevokedToken.expires_at < datetime.now(timezone.utc))
        )
        self.db.commit()
