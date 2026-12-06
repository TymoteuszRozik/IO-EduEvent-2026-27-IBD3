"""Testy interfejsu dla innych modułów: Gość vs Użytkownik, role, kontakty."""
from app.users import get_user_contact, get_user_contacts, user_exists
from app.users.models import RoleName
from tests.conftest import auth_header, make_user, register


def test_guest_vs_logged_user(client):
    guest = client.get("/_demo/guest-or-user")
    assert guest.json() == {"guest": True, "user_id": None}

    register(client)
    user = client.get("/_demo/guest-or-user", headers=auth_header(client))
    assert user.json() == {"guest": False, "user_id": 1}


def test_invalid_token_is_not_treated_as_guest(client):
    r = client.get("/_demo/guest-or-user", headers={"Authorization": "Bearer zly.token.abc"})
    assert r.status_code == 401


def test_organizer_endpoint_roles(client, session_factory):
    make_user(session_factory, "org@uczelnia.pl", RoleName.ORGANIZER)
    make_user(session_factory, "admin@uczelnia.pl", RoleName.ADMIN)
    register(client)

    assert client.post("/_demo/events").status_code == 401  # gość
    assert client.post("/_demo/events", headers=auth_header(client)).status_code == 403  # uczestnik
    assert client.post("/_demo/events", headers=auth_header(client, "org@uczelnia.pl")).status_code == 200
    assert client.post("/_demo/events", headers=auth_header(client, "admin@uczelnia.pl")).status_code == 200


def test_public_api_contacts(session_factory):
    id1 = make_user(session_factory, "a@uczelnia.pl", RoleName.PARTICIPANT, "Anna", "Nowak")
    id2 = make_user(session_factory, "b@uczelnia.pl", RoleName.ORGANIZER, "Bartek", "Lis")
    with session_factory() as db:
        assert user_exists(db, id1) and not user_exists(db, 999)
        contact = get_user_contact(db, id1)
        assert (contact.email, contact.full_name, contact.role) == (
            "a@uczelnia.pl",
            "Anna Nowak",
            "participant",
        )
        assert get_user_contact(db, 999) is None
        many = get_user_contacts(db, [id1, id2, id1, 999])
        assert set(many) == {id1, id2}
        assert get_user_contacts(db, []) == {}
