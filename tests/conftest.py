"""Shared fixtures. Every test gets its own SQLite file and its own clock."""
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.application import create_app

TEST_SECRET = "test-only-secret-not-for-deployment-123456789"
PASSWORD = "example-test-password"


class Clock:
    """A clock that only moves when a test moves it."""

    def __init__(self):
        self.now = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta) -> None:
        self.now += timedelta(**delta)


@dataclass
class Account:
    id: int
    email: str
    headers: dict


class Piazza:
    """Short helpers around TestClient; each one checks its own success."""

    def __init__(self, client, clock, db_path):
        self.client, self.clock, self.db_path = client, clock, db_path

    def user(self, name: str) -> Account:
        credentials = {"email": f"{name}@example.com", "password": PASSWORD}
        registered = self.client.post("/auth/register", json=credentials)
        assert registered.status_code == 201, registered.text
        return Account(**registered.json(), headers=self.login(credentials["email"]))

    def login(self, email: str, password: str = PASSWORD) -> dict:
        response = self.client.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def payload(self, **changes) -> dict:
        return {
            "title": "Cloud computing discussion",
            "body": "What are the advantages of containers?",
            "topics": ["Tech"],
            "expires_at": (self.clock.now + timedelta(minutes=20)).isoformat(),
            **changes,
        }

    def post(self, user: Account, minutes: int = 20, **changes) -> dict:
        changes.setdefault("expires_at", (self.clock.now + timedelta(minutes=minutes)).isoformat())
        response = self.client.post("/posts", json=self.payload(**changes), headers=user.headers)
        assert response.status_code == 201, response.text
        return response.json()

    def try_react(self, user: Account, post_id: int, value: str = "like"):
        return self.client.put(
            f"/posts/{post_id}/reaction", json={"value": value}, headers=user.headers
        )

    def react(self, user: Account, post_id: int, value: str = "like") -> dict:
        response = self.try_react(user, post_id, value)
        assert response.status_code == 200, response.text
        return response.json()

    def try_comment(self, user: Account, post_id: int, body: str = "A comment"):
        return self.client.post(
            f"/posts/{post_id}/comments", json={"body": body}, headers=user.headers
        )

    def comment(self, user: Account, post_id: int, body: str = "A comment") -> dict:
        response = self.try_comment(user, post_id, body)
        assert response.status_code == 201, response.text
        return response.json()

    def get(self, user: Account, path: str, **params):
        response = self.client.get(path, params=params, headers=user.headers)
        assert response.status_code == 200, response.text
        return response.json()

    def read(self, user: Account, post_id: int) -> dict:
        return self.get(user, f"/posts/{post_id}")

    def browse_ids(self, user: Account, **params) -> list[int]:
        """Sorted, because the brief does not fix a list order."""
        return sorted(post["id"] for post in self.get(user, "/posts", **params))

    def rows(self, table: str) -> int:
        """Count rows directly in the database file."""
        with closing(sqlite3.connect(self.db_path)) as connection:
            return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "piazza-test.db"


@pytest.fixture
def make_app(db_path, clock):
    """Build an app on this test's database; call again to simulate a restart."""

    def build():
        return create_app(
            database_url=f"sqlite:///{db_path.as_posix()}", jwt_secret=TEST_SECRET, clock=clock
        )

    return build


@pytest.fixture
def api(make_app, clock, db_path):
    with TestClient(make_app()) as client:
        yield Piazza(client, clock, db_path)


@pytest.fixture
def olga(api):
    return api.user("olga")


@pytest.fixture
def nick(api):
    return api.user("nick")


@pytest.fixture
def mary(api):
    return api.user("mary")


@pytest.fixture
def nestor(api):
    return api.user("nestor")
