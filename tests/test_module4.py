import os
from datetime import datetime, timedelta, timezone

os.environ["SECRET_KEY"] = "test-secret-key-test-secret-key-0123456789"
os.environ["BCRYPT_ROUNDS"] = "4"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.main import create_app
from app.users.models import Role, RoleName, User
from app.users.seed import seed_roles
from app.events.models import Category, Event
from app.calendar_notifications.models import Registration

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


app = create_app()
app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def auth_header(user_id: int, role: str) -> dict[str, str]:
    token = create_access_token(user_id=user_id, role=role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    seed_roles(db)

    role_part = db.query(Role).filter_by(name=RoleName.PARTICIPANT.value).one()
    role_org = db.query(Role).filter_by(name=RoleName.ORGANIZER.value).one()

    u1 = User(
        id=1,
        email="user1@uczelnia.pl",
        password_hash=hash_password("Haslo1234"),
        first_name="Jan",
        last_name="Kowalski",
        role=role_part,
    )
    u2 = User(
        id=2,
        email="user2@uczelnia.pl",
        password_hash=hash_password("Haslo1234"),
        first_name="Anna",
        last_name="Nowak",
        role=role_part,
    )
    org = User(
        id=10,
        email="org@uczelnia.pl",
        password_hash=hash_password("Haslo1234"),
        first_name="Piotr",
        last_name="Organizator",
        role=role_org,
    )
    db.add_all([u1, u2, org])
    db.flush()

    cat1 = Category(id=1, name="Warsztaty", description="Warsztaty", is_active=True)
    cat2 = Category(id=2, name="Konferencja", description="Konferencje", is_active=True)
    db.add_all([cat1, cat2])
    db.flush()

    now = datetime.now(timezone.utc)
    ev1 = Event(
        id=1,
        title="Warsztaty FastAPI",
        status="published",
        visibility="public",
        start_time=now + timedelta(hours=5),
        end_time=now + timedelta(hours=7),
        location="FTIMS - Aula A",
        category_id=1,
        organizer_id=10,
    )
    ev2 = Event(
        id=2,
        title="Spotkanie dla studentów",
        status="published",
        visibility="logged_in",
        start_time=now + timedelta(hours=10),
        end_time=now + timedelta(hours=12),
        location="FTIMS - Sala 102",
        category_id=2,
        organizer_id=10,
    )
    ev3 = Event(
        id=3,
        title="Szkic wydarzenia",
        status="draft",
        visibility="public",
        start_time=now + timedelta(days=1),
        end_time=now + timedelta(days=1, hours=2),
        location="FTIMS - Aula A",
        category_id=2,
        organizer_id=10,
    )
    db.add_all([ev1, ev2, ev3])
    db.flush()

    db.add_all([
        Registration(user_id=1, event_id=1, status="confirmed"),
        Registration(user_id=1, event_id=2, status="confirmed"),
    ])
    db.commit()
    db.close()

    yield

    Base.metadata.drop_all(bind=test_engine)


def _date_range_params():
    now = datetime.now(timezone.utc)
    return {
        "date_from": (now - timedelta(days=1)).isoformat(),
        "date_to": (now + timedelta(days=7)).isoformat(),
    }


def test_guest_sees_only_public_published_events():
    response = client.get("/calendar", params=_date_range_params())
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == 1
    assert data[0]["title"] == "Warsztaty FastAPI"
    assert data[0]["is_registered"] is False


def test_logged_in_user_sees_public_and_logged_in_with_registration_flag():
    response = client.get(
        "/calendar",
        params=_date_range_params(),
        headers=auth_header(1, "participant"),
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert all(item["is_registered"] is True for item in data)


def test_calendar_filters_by_category_and_location():
    params = {**_date_range_params(), "category_id": 2, "location": "Sala 102"}
    response = client.get(
        "/calendar",
        params=params,
        headers=auth_header(1, "participant"),
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == 2
    assert data[0]["category_name"] == "Konferencja"


def test_module2_event_creation_appears_in_module4_calendar():
    now = datetime.now(timezone.utc)
    org_headers = auth_header(10, "organizer")

    create_res = client.post(
        "/events",
        json={
            "title": "Wykład gościnny AI",
            "description": "Integracja M2 i M4",
            "category_id": 2,
            "start_time": (now + timedelta(days=2)).isoformat(),
            "end_time": (now + timedelta(days=2, hours=2)).isoformat(),
            "location": "FTIMS - Aula B",
            "status": "published",
            "visibility": "public",
        },
        headers=org_headers,
    )
    assert create_res.status_code == 201

    cal_res = client.get("/calendar", params=_date_range_params())
    titles = [ev["title"] for ev in cal_res.json()]
    assert "Wykład gościnny AI" in titles


def test_my_calendar_requires_auth_and_returns_registered_only():
    unauth = client.get("/calendar/my", params=_date_range_params())
    assert unauth.status_code == 401

    user2 = client.get(
        "/calendar/my",
        params=_date_range_params(),
        headers=auth_header(2, "participant"),
    )
    assert user2.status_code == 200
    assert user2.json() == []

    user1 = client.get(
        "/calendar/my",
        params=_date_range_params(),
        headers=auth_header(1, "participant"),
    )
    assert user1.status_code == 200
    assert len(user1.json()) == 2


def test_conflict_detection_normalizes_location_and_respects_exclude_id():
    now = datetime.now(timezone.utc)
    payload = {
        "start_time": (now + timedelta(hours=6)).isoformat(),
        "end_time": (now + timedelta(hours=8)).isoformat(),
        "location": "  ftims - AULA a ",
        "exclude_event_id": None,
    }
    headers = auth_header(10, "organizer")

    res_conflict = client.post("/calendar/check-conflicts", json=payload, headers=headers)
    assert res_conflict.status_code == 200
    assert res_conflict.json() == {"has_conflict": True, "conflicting_event_ids": [1]}

    payload["exclude_event_id"] = 1
    res_edit = client.post("/calendar/check-conflicts", json=payload, headers=headers)
    assert res_edit.status_code == 200
    assert res_edit.json() == {"has_conflict": False, "conflicting_event_ids": []}


def test_conflict_check_forbidden_for_participant():
    now = datetime.now(timezone.utc)
    payload = {
        "start_time": (now + timedelta(hours=6)).isoformat(),
        "end_time": (now + timedelta(hours=8)).isoformat(),
        "location": "FTIMS - Aula A",
    }
    res = client.post(
        "/calendar/check-conflicts",
        json=payload,
        headers=auth_header(1, "participant"),
    )
    assert res.status_code == 403


def test_notifications_lifecycle_and_ownership_security():
    create_res = client.post(
        "/notifications",
        json={
            "user_id": 1,
            "event_id": 1,
            "type": "signup",
            "message": "Zapisano na Warsztaty FastAPI",
        },
        headers=auth_header(1, "participant"),
    )
    assert create_res.status_code == 201
    notif_id = create_res.json()["id"]
    assert create_res.json()["is_read"] is False

    count_res = client.get("/notifications/unread-count", headers=auth_header(1, "participant"))
    assert count_res.json() == {"unread_count": 1}

    forbidden_res = client.patch(
        f"/notifications/{notif_id}/read",
        headers=auth_header(2, "participant"),
    )
    assert forbidden_res.status_code == 403

    read_res = client.patch(
        f"/notifications/{notif_id}/read",
        headers=auth_header(1, "participant"),
    )
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True

    assert client.get("/notifications/unread-count", headers=auth_header(1, "participant")).json() == {
        "unread_count": 0
    }


def test_reminders_are_generated_at_most_once():
    headers = auth_header(10, "organizer")

    first_run = client.post("/notifications/trigger-reminders?hours_before=24", headers=headers)
    assert first_run.status_code == 200
    assert first_run.json() == {"created_reminders": 2}

    second_run = client.post("/notifications/trigger-reminders?hours_before=24", headers=headers)
    assert second_run.status_code == 200
    assert second_run.json() == {"created_reminders": 0}