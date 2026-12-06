import os

# Ustawienia testowe MUSZĄ być ustawione przed importem aplikacji
os.environ["SECRET_KEY"] = "test-secret-key-test-secret-key-0123456789"
os.environ["BCRYPT_ROUNDS"] = "4"  # szybkie hashowanie w testach
os.environ.pop("ADMIN_EMAIL", None)
os.environ.pop("ADMIN_PASSWORD", None)

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import create_app
from app.users import User, get_optional_user, require_organizer
from app.users.models import Role, RoleName
from app.users.seed import seed_roles

PASSWORD = "Haslo1234"


@pytest.fixture()
def session_factory():
    # baza w pamięci (SQLite) — testy nie wymagają PostgreSQL
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False)
    with factory() as db:
        seed_roles(db)
    yield factory
    engine.dispose()


@pytest.fixture()
def client(session_factory):
    app = create_app()

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Przykładowe trasy "innych modułów" — pokazują jak używać zależności modułu 1
    @app.get("/_demo/guest-or-user")
    def demo_guest_or_user(user: User | None = Depends(get_optional_user)):
        return {"guest": user is None, "user_id": user.id if user else None}

    @app.post("/_demo/events")
    def demo_create_event(organizer: User = Depends(require_organizer)):
        return {"organizer_id": organizer.id}

    return TestClient(app)


# ---------- pomocnicze ----------
def register(client, email="jan@uczelnia.pl", first="Jan", last="Kowalski", password=PASSWORD):
    return client.post(
        "/auth/register",
        json={"email": email, "password": password, "first_name": first, "last_name": last},
    )


def login(client, email="jan@uczelnia.pl", password=PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


def auth_header(client, email="jan@uczelnia.pl", password=PASSWORD):
    token = login(client, email, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def make_user(session_factory, email, role: RoleName, first="Test", last="User"):
    """Tworzy konto bezpośrednio w bazie z podaną rolą (np. admin) i zwraca jego id."""
    with session_factory() as db:
        role_obj = db.query(Role).filter_by(name=role.value).one()
        user = User(
            email=email,
            password_hash=hash_password(PASSWORD),
            first_name=first,
            last_name=last,
            role=role_obj,
        )
        db.add(user)
        db.commit()
        return user.id


def role_id(session_factory, role: RoleName) -> int:
    with session_factory() as db:
        return db.query(Role).filter_by(name=role.value).one().id
