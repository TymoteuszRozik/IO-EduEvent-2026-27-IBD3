"""Hashowanie haseł (bcrypt) i tokeny JWT."""
import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt

from app.core.config import get_settings


class TokenError(Exception):
    """Token jest nieprawidłowy, uszkodzony lub wygasł."""


# ---------- hasła ----------
def hash_password(plain: str) -> str:
    rounds = get_settings().bcrypt_rounds
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=rounds)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


@lru_cache
def dummy_hash() -> str:
    """Sztuczny hash do porównania, gdy e-mail nie istnieje.

    Dzięki temu logowanie trwa tyle samo dla istniejącego i nieistniejącego
    konta (utrudnia sprawdzanie, które e-maile są zarejestrowane).
    """
    return hash_password("dummy-password-for-timing")


# ---------- JWT ----------
def create_access_token(user_id: int, role: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,  # tylko informacyjnie; źródłem prawdy jest baza
        "jti": uuid.uuid4().hex,  # unikalny ID tokenu (potrzebny do wylogowania)
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "jti"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError(str(exc)) from exc
