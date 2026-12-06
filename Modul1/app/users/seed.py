"""Dane początkowe: role systemowe i (opcjonalnie) pierwsze konto administratora."""
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password
from app.users.models import Role, RoleName, User
from app.users.repository import RoleRepository, UserRepository
from app.users.services import normalize_email


def seed_roles(db: Session) -> None:
    repo = RoleRepository(db)
    for name in RoleName:
        if repo.get_by_name(name.value) is None:
            db.add(Role(name=name.value))
    db.commit()


def seed_admin(db: Session, settings: Settings) -> None:
    """Tworzy pierwszego admina z ADMIN_EMAIL / ADMIN_PASSWORD, jeśli jeszcze nie istnieje."""
    if not settings.admin_email or not settings.admin_password:
        return
    email = normalize_email(settings.admin_email)
    users = UserRepository(db)
    if users.get_by_email(email):
        return
    admin_role = RoleRepository(db).get_by_name(RoleName.ADMIN.value)
    users.create(
        User(
            email=email,
            password_hash=hash_password(settings.admin_password),
            first_name=settings.admin_first_name,
            last_name=settings.admin_last_name,
            role=admin_role,
        )
    )
