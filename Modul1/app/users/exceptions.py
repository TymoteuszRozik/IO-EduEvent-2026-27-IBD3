"""Wyjątki modułu 1 (dziedziczą po HTTPException, więc FastAPI zamienia je na odpowiedź HTTP)."""
from fastapi import HTTPException, status


class EmailAlreadyRegistered(HTTPException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_400_BAD_REQUEST, "Adres e-mail jest już używany")


class InvalidCredentials(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status.HTTP_401_UNAUTHORIZED,
            "Nieprawidłowy e-mail lub hasło",
            headers={"WWW-Authenticate": "Bearer"},
        )


class NotAuthenticated(HTTPException):
    """Brak tokenu, token błędny, wygasły albo unieważniony (wylogowanie)."""

    def __init__(self, detail: str = "Wymagane zalogowanie") -> None:
        super().__init__(
            status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"}
        )


class PermissionDenied(HTTPException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, "Brak uprawnień do tej operacji")


class UserNotFound(HTTPException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "Użytkownik nie istnieje")


class RoleNotFound(HTTPException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "Rola nie istnieje")


class WrongPassword(HTTPException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_400_BAD_REQUEST, "Obecne hasło jest nieprawidłowe")


class LastAdminError(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status.HTTP_400_BAD_REQUEST,
            "Nie można odebrać roli admin ostatniemu administratorowi",
        )
