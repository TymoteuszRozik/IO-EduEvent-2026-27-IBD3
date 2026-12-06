from app.users.models import RoleName
from tests.conftest import PASSWORD, auth_header, login, make_user, register, role_id


def test_update_profile_changes_only_names(client):
    register(client)
    h = auth_header(client)
    r = client.patch("/users/me", json={"first_name": "  Adam "}, headers=h)
    assert r.status_code == 200
    assert r.json()["first_name"] == "Adam"
    assert r.json()["last_name"] == "Kowalski"
    assert r.json()["email"] == "jan@uczelnia.pl"


def test_update_profile_cannot_change_role_or_email(client):
    register(client)
    h = auth_header(client)
    r = client.patch(
        "/users/me", json={"first_name": "Jan", "role_id": 1, "email": "x@y.pl"}, headers=h
    )
    assert r.status_code == 200
    assert r.json()["role_name"] == "participant"
    assert r.json()["email"] == "jan@uczelnia.pl"


def test_change_password(client):
    register(client)
    h = auth_header(client)
    wrong = client.put(
        "/users/me/password", json={"old_password": "Zle12345", "new_password": "Nowe12345"}, headers=h
    )
    assert wrong.status_code == 400
    ok = client.put(
        "/users/me/password", json={"old_password": PASSWORD, "new_password": "Nowe12345"}, headers=h
    )
    assert ok.status_code == 204
    assert login(client, password=PASSWORD).status_code == 401
    assert login(client, password="Nowe12345").status_code == 200


def test_participant_cannot_list_users_or_change_roles(client, session_factory):
    register(client)
    h = auth_header(client)
    assert client.get("/users", headers=h).status_code == 403
    assert client.get("/roles", headers=h).status_code == 403
    r = client.patch("/users/1/role", json={"role_id": 1}, headers=h)
    assert r.status_code == 403


def test_guest_cannot_use_admin_endpoints(client):
    assert client.get("/users").status_code == 401
    assert client.patch("/users/1/role", json={"role_id": 1}).status_code == 401


def test_admin_lists_users_and_roles(client, session_factory):
    make_user(session_factory, "admin@uczelnia.pl", RoleName.ADMIN)
    register(client)
    h = auth_header(client, "admin@uczelnia.pl")
    users = client.get("/users", headers=h)
    assert users.status_code == 200
    assert {u["email"] for u in users.json()} == {"admin@uczelnia.pl", "jan@uczelnia.pl"}
    roles = client.get("/roles", headers=h).json()
    assert {r["name"] for r in roles} == {"admin", "organizer", "participant"}
    assert client.get("/users?limit=1", headers=h).json().__len__() == 1


def test_admin_gets_user_by_id_and_404(client, session_factory):
    make_user(session_factory, "admin@uczelnia.pl", RoleName.ADMIN)
    h = auth_header(client, "admin@uczelnia.pl")
    assert client.get("/users/1", headers=h).status_code == 200
    assert client.get("/users/999", headers=h).status_code == 404


def test_admin_assigns_role_and_it_works_immediately(client, session_factory):
    make_user(session_factory, "admin@uczelnia.pl", RoleName.ADMIN)
    register(client)
    user_h = auth_header(client)  # token wydany, gdy użytkownik był jeszcze "participant"
    assert client.post("/_demo/events", headers=user_h).status_code == 403

    admin_h = auth_header(client, "admin@uczelnia.pl")
    org_id = role_id(session_factory, RoleName.ORGANIZER)
    r = client.patch("/users/2/role", json={"role_id": org_id}, headers=admin_h)
    assert r.status_code == 200
    assert r.json()["role_name"] == "organizer"

    # ten sam, stary token ma już nowe uprawnienia (rola brana z bazy)
    assert client.post("/_demo/events", headers=user_h).status_code == 200


def test_assign_unknown_role_or_user(client, session_factory):
    make_user(session_factory, "admin@uczelnia.pl", RoleName.ADMIN)
    h = auth_header(client, "admin@uczelnia.pl")
    assert client.patch("/users/1/role", json={"role_id": 999}, headers=h).status_code == 404
    assert client.patch("/users/999/role", json={"role_id": 1}, headers=h).status_code == 404


def test_cannot_remove_last_admin(client, session_factory):
    make_user(session_factory, "admin@uczelnia.pl", RoleName.ADMIN)
    h = auth_header(client, "admin@uczelnia.pl")
    part_id = role_id(session_factory, RoleName.PARTICIPANT)
    r = client.patch("/users/1/role", json={"role_id": part_id}, headers=h)
    assert r.status_code == 400


def test_can_demote_admin_when_another_admin_exists(client, session_factory):
    make_user(session_factory, "a1@uczelnia.pl", RoleName.ADMIN)
    make_user(session_factory, "a2@uczelnia.pl", RoleName.ADMIN)
    h = auth_header(client, "a1@uczelnia.pl")
    part_id = role_id(session_factory, RoleName.PARTICIPANT)
    r = client.patch("/users/2/role", json={"role_id": part_id}, headers=h)
    assert r.status_code == 200
    assert r.json()["role_name"] == "participant"
