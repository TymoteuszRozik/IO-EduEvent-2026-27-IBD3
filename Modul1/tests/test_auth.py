from tests.conftest import PASSWORD, auth_header, login, register


def test_register_creates_participant_without_password_in_response(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "jan@uczelnia.pl"
    assert body["role_name"] == "participant"
    assert "password" not in body and "password_hash" not in body


def test_register_duplicate_email_is_rejected_case_insensitive(client):
    assert register(client).status_code == 201
    r = register(client, email="JAN@Uczelnia.pl")
    assert r.status_code == 400


def test_register_validation(client):
    assert register(client, email="to-nie-email").status_code == 422
    assert register(client, password="krot1").status_code == 422  # < 8 znaków
    assert register(client, password="samelitery").status_code == 422  # brak cyfry
    assert register(client, password="12345678").status_code == 422  # brak litery
    assert register(client, first="   ").status_code == 422  # puste imię
    assert register(client, password="a1" * 40).status_code == 422  # > 72 bajty


def test_password_is_stored_as_hash(client, session_factory):
    from app.users.models import User

    register(client)
    with session_factory() as db:
        user = db.query(User).one()
        assert user.password_hash != PASSWORD
        assert user.password_hash.startswith("$2")  # bcrypt


def test_login_success_returns_bearer_token(client):
    register(client)
    r = login(client)
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]


def test_login_email_is_case_insensitive(client):
    register(client)
    assert login(client, email="JAN@UCZELNIA.PL").status_code == 200


def test_login_wrong_password_and_unknown_user_give_same_401(client):
    register(client)
    wrong = login(client, password="ZleHaslo123")
    unknown = login(client, email="nikt@uczelnia.pl")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_protected_endpoint_requires_token(client):
    assert client.get("/users/me").status_code == 401
    bad = client.get("/users/me", headers={"Authorization": "Bearer niepoprawny.token.xyz"})
    assert bad.status_code == 401


def test_me_returns_current_user(client):
    register(client)
    r = client.get("/users/me", headers=auth_header(client))
    assert r.status_code == 200
    assert r.json()["email"] == "jan@uczelnia.pl"


def test_logout_invalidates_token(client):
    register(client)
    headers = auth_header(client)
    assert client.get("/users/me", headers=headers).status_code == 200
    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/users/me", headers=headers).status_code == 401
    # po ponownym zalogowaniu działa nowy token
    assert client.get("/users/me", headers=auth_header(client)).status_code == 200


def test_logout_without_token_is_401(client):
    assert client.post("/auth/logout").status_code == 401
