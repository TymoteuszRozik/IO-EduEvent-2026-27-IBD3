from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.events.models import Category
from app.main import app

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    db.add_all([Category(id=1, name="Naukowe"), Category(id=2, name="Warsztaty")])
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)
ORG1 = {"X-User-Id": "1", "X-User-Role": "organizer"}
ORG2 = {"X-User-Id": "2", "X-User-Role": "organizer"}
USER = {"X-User-Id": "5", "X-User-Role": "participant"}
ADMIN = {"X-User-Id": "9", "X-User-Role": "admin"}


def _event_payload(**overrides):
    now = datetime.now(timezone.utc)
    data = {
        "title": "Konferencja AI",
        "description": "Opis konferencji",
        "category_id": 1,
        "start_time": (now + timedelta(days=3)).isoformat(),
        "end_time": (now + timedelta(days=3, hours=2)).isoformat(),
        "location": "Aula A",
        "speaker": "Jan Kowalski",
        "price": "0.00",
        "registration_required": True,
        "capacity": 50,
        "status": "draft",
        "visibility": "public",
    }
    data.update(overrides)
    return data


def test_create_event_and_permissions():
    assert client.post("/events", json=_event_payload()).status_code == 401
    assert client.post("/events", json=_event_payload(), headers=USER).status_code == 403

    res = client.post("/events", json=_event_payload(), headers=ORG1)
    assert res.status_code == 201
    assert res.json()["organizer_id"] == 1
    assert res.json()["category_name"] == "Naukowe"


def test_catalog_visibility_and_filters():
    client.post("/events", json=_event_payload(title="Publiczne", status="published"), headers=ORG1)
    client.post("/events", json=_event_payload(title="Dla studentów", status="published", visibility="logged_in", category_id=2), headers=ORG1)
    client.post("/events", json=_event_payload(title="Szkic", status="draft"), headers=ORG1)

    guest_res = client.get("/events")
    assert len(guest_res.json()) == 1
    assert guest_res.json()[0]["title"] == "Publiczne"

    user_res = client.get("/events", headers=USER)
    assert len(user_res.json()) == 2

    filtered = client.get("/events", params={"category_id": 2}, headers=USER)
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["title"] == "Dla studentów"


def test_status_lifecycle_and_edit_protection():
    created = client.post("/events", json=_event_payload(status="draft"), headers=ORG1).json()
    eid = created["id"]

    assert client.patch(f"/events/{eid}/status", json={"status": "published"}, headers=ORG2).status_code == 403
    assert client.patch(f"/events/{eid}/status", json={"status": "published"}, headers=ORG1).status_code == 200
    assert client.patch(f"/events/{eid}/status", json={"status": "archived"}, headers=ADMIN).status_code == 200
    assert client.patch(f"/events/{eid}/status", json={"status": "published"}, headers=ORG1).status_code == 409
