"""Zależności FastAPI do ochrony endpointów — używane też przez moduły 2–6.

    from app.users import get_current_user, get_optional_user, require_organizer

    @router.post("/events")
    def create_event(..., organizer: User = Depends(require_organizer)): ...
"""
from typing import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.users.exceptions import NotAuthenticated, PermissionDenied
from app.users.models import RoleName, User
from app.users.services import AuthService

# auto_error=False: sami zwracamy spójne 401 (a dla "gościa" brak tokenu jest dozwolony)
bearer_scheme = HTTPBearer(auto_error=False, description="Token JWT z POST /auth/login")


def get_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise NotAuthenticated()
    return credentials.credentials


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Zalogowany użytkownik (dowolna rola). Brak/zły token -> 401."""
    if credentials is None:
        raise NotAuthenticated()
    return AuthService(db).verify_token(credentials.credentials)


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """None = Gość (bez tokenu). Token podany, ale zły -> 401 (nie traktujemy jak gościa)."""
    if credentials is None:
        return None
    return AuthService(db).verify_token(credentials.credentials)


def require_roles(*allowed: RoleName) -> Callable[..., User]:
    """Fabryka zależności: wpuszcza tylko użytkowników z jedną z podanych ról."""
    allowed_names = {r.value for r in allowed}

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role_name not in allowed_names:
            raise PermissionDenied()
        return user

    return checker


# Gotowe skróty
require_admin = require_roles(RoleName.ADMIN)
# Organizator tworzy/edytuje wydarzenia; admin też może nimi zarządzać (moduł 6)
require_organizer = require_roles(RoleName.ORGANIZER, RoleName.ADMIN)
