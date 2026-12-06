"""Logika biznesowa modułu 1: AuthService i UserService."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    dummy_hash,
    hash_password,
    verify_password,
)
from app.users.exceptions import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    LastAdminError,
    NotAuthenticated,
    RoleNotFound,
    UserNotFound,
    WrongPassword,
)
from app.users.models import RoleName, User
from app.users.repository import RoleRepository, TokenRepository, UserRepository
from app.users.schemas import PasswordChange, Token, UserCreate, UserLogin, UserUpdate


def normalize_email(email: str) -> str:
    return email.strip().lower()


class AuthService:
    """Rejestracja, logowanie, wylogowanie, weryfikacja tokenu."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.roles = RoleRepository(db)
        self.tokens = TokenRepository(db)

    def register_user(self, data: UserCreate) -> User:
        email = normalize_email(data.email)
        if self.users.get_by_email(email):
            raise EmailAlreadyRegistered()

        # Samodzielna rejestracja zawsze daje rolę "participant".
        # Wyższe role nadaje wyłącznie administrator (UserService.assign_role).
        role = self.roles.get_by_name(RoleName.PARTICIPANT.value)
        user = User(
            email=email,
            password_hash=hash_password(data.password),  # nigdy nie zapisujemy jawnego hasła
            first_name=data.first_name,
            last_name=data.last_name,
            role=role,
        )
        return self.users.create(user)

    def login_user(self, data: UserLogin) -> Token:
        user = self.users.get_by_email(normalize_email(data.email))
        if user is None:
            verify_password(data.password, dummy_hash())  # wyrównanie czasu odpowiedzi
            raise InvalidCredentials()
        if not verify_password(data.password, user.password_hash):
            raise InvalidCredentials()
        return Token(access_token=create_access_token(user.id, user.role_name))

    def verify_token(self, token: str) -> User:
        """Zwraca użytkownika z bazy albo rzuca 401.

        Rola jest zawsze brana z bazy (nie z tokenu), więc zmiana roli przez
        administratora działa od razu, bez ponownego logowania.
        """
        try:
            payload = decode_access_token(token)
            user_id = int(payload["sub"])
        except (TokenError, ValueError):
            raise NotAuthenticated("Token jest nieprawidłowy lub wygasł")
        if self.tokens.is_revoked(payload["jti"]):
            raise NotAuthenticated("Sesja została zakończona (wylogowano)")
        user = self.users.get_by_id(user_id)
        if user is None:
            raise NotAuthenticated("Konto nie istnieje")
        return user

    def logout(self, token: str) -> None:
        """Unieważnia token (dopisuje jego jti do listy unieważnionych)."""
        try:
            payload = decode_access_token(token)
        except TokenError:
            return  # token i tak nieważny
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        self.tokens.revoke(payload["jti"], expires_at)


class UserService:
    """Profil, hasło, lista użytkowników i role."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.roles = RoleRepository(db)

    def get_user(self, user_id: int) -> User:
        user = self.users.get_by_id(user_id)
        if user is None:
            raise UserNotFound()
        return user

    def list_users(self, skip: int = 0, limit: int = 50) -> list[User]:
        return self.users.list_all(skip=skip, limit=limit)

    def update_profile(self, user_id: int, data: UserUpdate) -> User:
        user = self.get_user(user_id)
        if data.first_name is not None:
            user.first_name = data.first_name
        if data.last_name is not None:
            user.last_name = data.last_name
        return self.users.update(user)

    def change_password(self, user_id: int, data: PasswordChange) -> bool:
        user = self.get_user(user_id)
        if not verify_password(data.old_password, user.password_hash):
            raise WrongPassword()
        user.password_hash = hash_password(data.new_password)
        self.users.update(user)
        return True

    def assign_role(self, user_id: int, role_id: int) -> User:
        """Zmiana roli. Dostęp ograniczony do admina w routerze (require_admin)."""
        user = self.get_user(user_id)
        role = self.roles.get_by_id(role_id)
        if role is None:
            raise RoleNotFound()

        # Zabezpieczenie: system nie może zostać bez żadnego administratora.
        if (
            user.role_name == RoleName.ADMIN.value
            and role.name != RoleName.ADMIN.value
            and self.users.count_by_role(RoleName.ADMIN) <= 1
        ):
            raise LastAdminError()

        user.role = role
        return self.users.update(user)

    def list_roles(self):
        return self.roles.list_all()
