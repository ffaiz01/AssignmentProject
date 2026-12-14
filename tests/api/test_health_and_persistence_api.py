from fastapi.testclient import TestClient

from app import __version__
from tests.conftest import Piazza


def test_health_is_public(api):
    response = api.client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_api_documentation_is_public(api):
    assert api.client.get("/docs").status_code == 200
    assert "/posts/{post_id}/reaction" in api.client.get("/openapi.json").json()["paths"]


def test_data_survives_closing_and_reopening_the_application(make_app, clock, db_path):
    with TestClient(make_app()) as client:
        first = Piazza(client, clock, db_path)
        olga, nick = first.user("olga"), first.user("nick")
        expired = first.post(olga, topics=["Health", "Sport"], minutes=5)["id"]
        live = first.post(olga)["id"]
        for post_id in (expired, live):
            first.react(nick, post_id, "dislike")
            first.comment(nick, post_id, "Still here?")
        clock.advance(minutes=5)
        before = {post["id"]: post for post in first.get(olga, "/posts")}
        assert before[expired]["status"] == "Expired"
        assert before[live]["status"] == "Live"

    with TestClient(make_app()) as client:
        second = Piazza(client, clock, db_path)
        assert {post["id"]: post for post in second.get(olga, "/posts")} == before  # old token
        nick.headers = second.login(nick.email)  # the stored password hash still works
        changed = second.react(nick, live, "like")  # switches the stored reaction
        assert (changed["likes"], changed["dislikes"]) == (1, 0)
        assert second.post(nick)["id"] not in before
