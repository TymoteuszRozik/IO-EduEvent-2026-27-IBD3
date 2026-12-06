from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.calendar_notifications.models import Category, Event, Registration

SQLALCHEMY_TEST_URL = "sqlite://"

test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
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
def setup_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    now = datetime.now(timezone.utc)

    cat1 = Category(id=1, name="Warsztaty")
    cat2 = Category(id=2, name="Konferencja")
    db.add_all([cat1, cat2])
    db.flush()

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
        organizer_id=11,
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


client = TestClient(app)


def _date_range_params():
    now = datetime.now(timezone.utc)
    return {
        "date_from": (now - timedelta(days=1)).isoformat(),
        "date_to": (now + timedelta(days=7)).isoformat(),
    }


#TESTY KALENDARZA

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
        headers={"X-User-Id": "1"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert all(item["is_registered"] is True for item in data)


def test_calendar_filters_by_category_and_location():
    params = {**_date_range_params(), "category_id": 2, "location": "Sala 102"}
    response = client.get("/calendar", params=params, headers={"X-User-Id": "1"})
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == 2
    assert data[0]["category_name"] == "Konferencja"


def test_calendar_rejects_invalid_date_range():
    now = datetime.now(timezone.utc)
    response = client.get(
        "/calendar",
        params={
            "date_from": (now + timedelta(days=5)).isoformat(),
            "date_to": now.isoformat(),
        },
    )
    assert response.status_code == 422


def test_my_calendar_requires_auth_and_returns_registered_only():
    unauth = client.get("/calendar/my", params=_date_range_params())
    assert unauth.status_code == 401

    user2 = client.get(
        "/calendar/my",
        params=_date_range_params(),
        headers={"X-User-Id": "2"},
    )
    assert user2.status_code == 200
    assert user2.json() == []

    user1 = client.get(
        "/calendar/my",
        params=_date_range_params(),
        headers={"X-User-Id": "1"},
    )
    assert user1.status_code == 200
    assert len(user1.json()) == 2


#TESTY WYKRYWANIA KONFLIKTÓW

def test_conflict_detection_normalizes_location_and_respects_exclude_id():
    now = datetime.now(timezone.utc)
    payload = {
        "start_time": (now + timedelta(hours=6)).isoformat(),
        "end_time": (now + timedelta(hours=8)).isoformat(),
        "location": "  ftims - AULA a ",
        "exclude_event_id": None,
    }
    headers = {"X-User-Id": "10", "X-User-Role": "organizer"}

    #wykrywa konflikt z wydarzeniem nr 1
    res_conflict = client.post("/calendar/check-conflicts", json=payload, headers=headers)
    assert res_conflict.status_code == 200
    assert res_conflict.json() == {"has_conflict": True, "conflicting_event_ids": [1]}

    #ignoruje samo siebie podczas edycji
    payload["exclude_event_id"] = 1
    res_edit = client.post("/calendar/check-conflicts", json=payload, headers=headers)
    assert res_edit.status_code == 200
    assert res_edit.json() == {"has_conflict": False, "conflicting_event_ids": []}

    #online nie powoduje konfliktu
    payload["exclude_event_id"] = None
    payload["location"] = "Online - MS Teams"
    res_online = client.post("/calendar/check-conflicts", json=payload, headers=headers)
    assert res_online.status_code == 200
    assert res_online.json()["has_conflict"] is False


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
        headers={"X-User-Id": "1", "X-User-Role": "participant"},
    )
    assert res.status_code == 403


#TESTY POWIADOMIEŃ I PRZYPOMNIEŃ

def test_notifications_lifecycle_and_ownership_security():
    #utworzenie powiadomienia dla użytkownika 1
    create_res = client.post(
        "/notifications",
        json={
            "user_id": 1,
            "event_id": 1,
            "type": "signup",
            "message": "Zapisano na Warsztaty FastAPI",
        },
        headers={"X-User-Id": "1"},
    )
    assert create_res.status_code == 201
    notif_id = create_res.json()["id"]
    assert create_res.json()["is_read"] is False

    #licznik nieprzeczytanych= 1
    count_res = client.get("/notifications/unread-count", headers={"X-User-Id": "1"})
    assert count_res.json() == {"unread_count": 1}

    #inny użytkownik nie może oznaczyć nie swojefo powiadomienia
    forbidden_res = client.patch(
        f"/notifications/{notif_id}/read",
        headers={"X-User-Id": "2"},
    )
    assert forbidden_res.status_code == 403

    #wlaściciel oznacza jako przeczytane
    read_res = client.patch(
        f"/notifications/{notif_id}/read",
        headers={"X-User-Id": "1"},
    )
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True

    #licznik spada do 0 ale wpis zostaje w historii
    assert client.get("/notifications/unread-count", headers={"X-User-Id": "1"}).json() == {
        "unread_count": 0
    }
    history = client.get("/notifications", headers={"X-User-Id": "1"}).json()
    assert len(history) == 1
    assert history[0]["id"] == notif_id


def test_reminders_are_generated_at_most_once():
    headers = {"X-User-Id": "10", "X-User-Role": "organizer"}

    first_run = client.post("/notifications/trigger-reminders?hours_before=24", headers=headers)
    assert first_run.status_code == 200
    assert first_run.json() == {"created_reminders": 2}

    second_run = client.post("/notifications/trigger-reminders?hours_before=24", headers=headers)
    assert second_run.status_code == 200
    assert second_run.json() == {"created_reminders": 0}