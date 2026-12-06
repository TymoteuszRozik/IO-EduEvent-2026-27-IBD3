"""Schematy (DTO) modułu 1: dane wejściowe i wyjściowe API."""
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _clean_name(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Pole nie może być puste")
    return value


def _check_password(value: str) -> str:
    # bcrypt obsługuje maks. 72 bajty hasła
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Hasło jest za długie (maks. 72 bajty)")
    if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("Hasło musi zawierać co najmniej jedną literę i jedną cyfrę")
    return value


class UserCreate(BaseModel):
    """Rejestracja: imię, nazwisko, e-mail, hasło."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)

    _v_names = field_validator("first_name", "last_name")(_clean_name)
    _v_password = field_validator("password")(_check_password)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class UserUpdate(BaseModel):
    """Edycja profilu: tylko imię i nazwisko (pola opcjonalne)."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("first_name", "last_name")
    @classmethod
    def _names(cls, value: str | None) -> str | None:
        return None if value is None else _clean_name(value)


class PasswordChange(BaseModel):
    old_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=72)

    _v_password = field_validator("new_password")(_check_password)


class RoleUpdate(BaseModel):
    role_id: int


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class UserResponse(BaseModel):
    """Bezpieczny schemat zwracany klientowi (bez hasła i hasha)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str  # bez walidacji przy zwrocie (adres był już zwalidowany przy rejestracji)
    first_name: str
    last_name: str
    role_name: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
