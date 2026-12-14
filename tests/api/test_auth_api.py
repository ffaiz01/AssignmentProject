import sqlite3
from contextlib import closing
from datetime import timedelta

import jwt
import pytest

from app.security import create_access_token
from tests.conftest import PASSWORD, TEST_SECRET

OLGA = {"email": "olga@example.com", "password": PASSWORD}
WRONG_SECRET = "wrong-test-secret-not-for-deployment-987654321"

ENDPOINTS = [
    ("POST", "/posts"),
    ("GET", "/posts"),
    ("GET", "/posts/{id}"),
    ("PUT", "/posts/{id}/reaction"),
    ("POST", "/posts/{id}/comments"),
    ("GET", "/topics/Tech/most-active"),
]


def test_tc01_four_users_register(api):
    ids = set()
    for name in ("olga", "nick", "mary", "nestor"):
        email = f"{name}@example.com"
        response = api.client.post("/auth/register", json={"email": email, "password": PASSWORD})
        assert response.status_code == 201
        body = response.json()
        assert body == {"id": body["id"], "email": email}
        ids.add(body["id"])
    assert len(ids) == 4
    assert api.rows("users") == 4


def test_tc02_four_users_log_in_and_receive_tokens(api, olga, nick, mary, nestor):
    for user in (olga, nick, mary, nestor):
        response = api.client.post("/auth/login", json={"email": user.email, "password": PASSWORD})
        assert response.status_code == 200
        body = response.json()
        assert set(body) == {"access_token", "token_type"}
        assert body["token_type"] == "bearer"
        claims = jwt.decode(
            body["access_token"], TEST_SECRET, algorithms=["HS256"], options={"verify_exp": False}
        )
        assert claims["sub"] == str(user.id)
        assert claims["exp"] == (api.clock.now + timedelta(minutes=30)).timestamp()


def test_tc03_olga_without_a_token_cannot_create_a_post(api, olga):
    response = api.client.post("/posts", json=api.payload())
    assert response.status_code == 401
    assert set(response.json()) == {"detail"}
    assert api.rows("posts") == 0


def send(api, method, path, post_id, headers):
    """Send a request that would succeed with a valid token."""
    body = None
    if method == "PUT":
        body = {"value": "like"}
    elif method == "POST":
        body = {"body": "A comment"} if path.endswith("comments") else api.payload()
    return api.client.request(method, path.format(id=post_id), json=body, headers=headers)


def bad_headers(kind, user, now):
    if kind == "missing":
        return {}
    if kind == "not-bearer":
        return {"Authorization": "Basic b2xnYTpwYXNzd29yZA=="}
    tokens = {
        "malformed": "not-a-jwt",
        "expired": create_access_token(user.id, TEST_SECRET, now - timedelta(minutes=30)),
        "wrong-signature": create_access_token(user.id, WRONG_SECRET, now),
        "no-expiry": jwt.encode({"sub": str(user.id)}, TEST_SECRET, algorithm="HS256"),
        "unknown-user": create_access_token(999, TEST_SECRET, now),
    }
    return {"Authorization": f"Bearer {tokens[kind]}"}


@pytest.mark.parametrize("method, path", ENDPOINTS)
@pytest.mark.parametrize(
    "kind",
    ["missing", "not-bearer", "malformed", "expired", "wrong-signature", "no-expiry",
     "unknown-user"],
)
def test_business_endpoints_reject_bad_tokens(api, olga, nick, kind, method, path):
    post = api.post(nick)
    response = send(api, method, path, post["id"], bad_headers(kind, olga, api.clock.now))
    assert response.status_code == 401
    assert set(response.json()) == {"detail"}
    assert api.get(nick, "/posts") == [post]  # nothing was created or changed


@pytest.mark.parametrize("method, path", ENDPOINTS)
def test_business_endpoints_accept_a_valid_token(api, olga, nick, method, path):
    """Guards the test above: the same requests work once the token is valid."""
    post = api.post(nick)
    assert send(api, method, path, post["id"], olga.headers).status_code in (200, 201)


def test_login_token_expires_after_thirty_minutes(api, olga):
    api.clock.advance(minutes=29, seconds=59)
    assert api.get(olga, "/posts") == []
    api.clock.advance(seconds=1)
    assert api.client.get("/posts", headers=olga.headers).status_code == 401
    olga.headers = api.login(olga.email)
    assert api.get(olga, "/posts") == []


@pytest.mark.parametrize("email", ["olga@example.com", "OLGA@Example.com"])
def test_duplicate_registration_is_rejected(api, olga, email):
    response = api.client.post(
        "/auth/register", json={"email": email, "password": "a-different-password"}
    )
    assert response.status_code == 409
    assert api.rows("users") == 1
    api.login(olga.email)  # the original password still works


def test_email_is_lowercased_and_login_ignores_case(api):
    response = api.client.post(
        "/auth/register", json={"email": "Olga@Example.COM", "password": PASSWORD}
    )
    assert response.status_code == 201
    assert response.json()["email"] == "olga@example.com"
    api.login("OLGA@example.com")


def test_incorrect_login_is_rejected_the_same_way(api, olga):
    wrong_password = api.client.post("/auth/login", json={**OLGA, "password": "wrong-password"})
    unknown_email = api.client.post("/auth/login", json={**OLGA, "email": "nobody@example.com"})
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()  # does not reveal which emails exist
    assert "access_token" not in wrong_password.json()


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"email": "olga@example.com"},
        {"password": PASSWORD},
        {"email": "not-an-email", "password": PASSWORD},
        {"email": "olga@example.com", "password": ""},
        {"email": "olga@example.com", "password": "seven77"},
    ],
    ids=["empty", "no-password", "no-email", "bad-email", "blank-password", "seven-characters"],
)
def test_invalid_registration_is_rejected(api, body):
    assert api.client.post("/auth/register", json=body).status_code == 422
    assert api.rows("users") == 0


def test_eight_character_password_is_accepted(api):
    body = {"email": "olga@example.com", "password": "eight888"}
    assert api.client.post("/auth/register", json=body).status_code == 201


def test_passwords_are_hashed_and_never_returned(api):
    registered = api.client.post("/auth/register", json=OLGA)
    login = api.client.post("/auth/login", json=OLGA)
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    created = api.client.post("/posts", json=api.payload(), headers=headers)
    comment = api.client.post(
        f"/posts/{created.json()['id']}/comments", json={"body": "Hi"}, headers=headers
    )
    browse = api.client.get("/posts", headers=headers)

    with closing(sqlite3.connect(api.db_path)) as connection:
        stored = connection.execute("SELECT password_hash FROM users").fetchone()[0]
    assert stored.startswith("$argon2")
    assert PASSWORD.encode() not in api.db_path.read_bytes()
    for response in (registered, login, created, comment, browse):
        assert response.is_success
        for private in (PASSWORD, stored, "password", TEST_SECRET):
            assert private not in response.text
