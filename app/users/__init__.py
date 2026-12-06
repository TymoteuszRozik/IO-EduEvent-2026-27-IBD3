"""Moduł 1: Zarządzanie użytkownikami i autoryzacja.

To jest PUBLICZNY interfejs modułu — inne moduły importują tylko stąd:

    from app.users import User, RoleName, get_current_user, require_organizer
"""
from app.users.models import Role, RoleName, User  # noqa: F401
from app.users.dependencies import (  # noqa: F401
    get_current_user,
    get_optional_user,
    require_admin,
    require_organizer,
    require_roles,
)
from app.users.public_api import (  # noqa: F401
    UserContact,
    get_user_by_id,
    get_user_contact,
    get_user_contacts,
    user_exists,
)
