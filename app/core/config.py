"""Konfiguracja aplikacji (zmienne środowiskowe)."""
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    bcrypt_rounds: int
    cors_origins: list[str]
    # Konto administratora tworzone przy starcie (jeśli jeszcze nie istnieje).
    # Bez tego nikt nie mógłby nadać pierwszej roli admin.
    admin_email: str | None
    admin_password: str | None
    admin_first_name: str
    admin_last_name: str


def _load_dotenv() -> None:
    """Wczytuje plik .env z głównego folderu projektu (bez dodatkowych bibliotek).

    Zmienne już ustawione w systemie mają pierwszeństwo.
    """
    path = Path(__file__).resolve().parents[2] / ".env"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@lru_cache
def get_settings() -> Settings:
    _load_dotenv()
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://eduevent:eduevent@localhost:5432/eduevent",
        ),
        secret_key=os.getenv("SECRET_KEY", "dev-only-secret-change-me-in-production-0123456789"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")),
        bcrypt_rounds=int(os.getenv("BCRYPT_ROUNDS", "12")),
        cors_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()],
        admin_email=os.getenv("ADMIN_EMAIL") or None,
        admin_password=os.getenv("ADMIN_PASSWORD") or None,
        admin_first_name=os.getenv("ADMIN_FIRST_NAME", "Admin"),
        admin_last_name=os.getenv("ADMIN_LAST_NAME", "EduEvent"),
    )
