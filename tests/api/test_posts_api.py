from datetime import datetime, timedelta, timezone

import pytest

TICK = timedelta(microseconds=1)


def test_tc04_olga_creates_a_tech_post(api, olga):
    expires_at = api.clock.now + timedelta(minutes=20)
    post = api.post(olga, title="Olga's post", body="Hello", topics=["Tech"])
    assert datetime.fromisoformat(post.pop("created_at")) == api.clock.now
    assert datetime.fromisoformat(post.pop("expires_at")) == expires_at
    assert isinstance(post["id"], int)
    assert post == {
        "id": post["id"],
        "author": {"id": olga.id, "email": olga.email},
        "title": "Olga's post",
        "body": "Hello",
        "topics": ["Tech"],
        "status": "Live",
        "likes": 0,
        "dislikes": 0,
        "comments": [],
    }


def test_tc05_tc06_tc07_tech_browsing_returns_three_new_posts(api, olga, nick, mary):
    created = {user.id: api.post(user) for user in (olga, nick, mary)}
    assert created[nick.id]["author"]["email"] == nick.email
    assert created[mary.id]["author"]["email"] == mary.email

    posts = api.get(olga, "/posts", topic="Tech")
    assert len(posts) == 3
    assert {post["author"]["id"]: post for post in posts} == created
    for post in posts:
        assert (post["likes"], post["dislikes"], post["comments"]) == (0, 0, [])


def test_tc14_tc15_health_browsing_returns_only_the_health_post(api, olga, nestor):
    api.post(olga)
    health = api.post(nestor, topics=["Health"])
    assert health["author"]["id"] == nestor.id
    assert health["topics"] == ["Health"]
    assert api.get(olga, "/posts", topic="Health") == [health]


def test_tc18_expired_health_post_keeps_its_history(api, olga, mary, nestor):
    health = api.post(nestor, topics=["Health"], minutes=5)
    api.react(olga, health["id"], "dislike")
    comment = api.comment(mary, health["id"], "Useful, thanks")
    api.clock.advance(minutes=5)

    post = api.read(mary, health["id"])
    assert post == {**health, "status": "Expired", "dislikes": 1, "comments": [comment]}
    assert api.get(mary, "/posts", topic="Health", status="Expired") == [post]


def test_tc19_expired_sport_browsing_is_empty(api, olga):
    api.post(olga, topics=["Sport"])  # live, so not a match
    api.post(olga, topics=["Health"], minutes=5)
    api.clock.advance(minutes=5)
    assert api.get(olga, "/posts", topic="Sport", status="Expired") == []


def test_browsing_filters_by_topic_and_status(api, olga):
    old_tech = api.post(olga, minutes=5)["id"]
    old_sport = api.post(olga, minutes=5, topics=["Sport"])["id"]
    live_tech = api.post(olga)["id"]
    api.clock.advance(minutes=5)
    assert api.browse_ids(olga) == sorted([old_tech, old_sport, live_tech])
    assert api.browse_ids(olga, topic="Tech") == sorted([old_tech, live_tech])
    assert api.browse_ids(olga, status="Live") == [live_tech]
    assert api.browse_ids(olga, status="Expired") == sorted([old_tech, old_sport])
    assert api.browse_ids(olga, topic="Tech", status="Expired") == [old_tech]
    assert api.browse_ids(olga, topic="Tech", status="Live") == [live_tech]


def test_browsing_with_no_posts_is_empty(api, olga):
    assert api.get(olga, "/posts") == []


def test_multi_topic_post_appears_once_under_each_topic(api, olga):
    post = api.post(olga, topics=["Tech", "Health"])
    assert sorted(post["topics"]) == ["Health", "Tech"]
    assert api.browse_ids(olga, topic="Tech") == [post["id"]]
    assert api.browse_ids(olga, topic="Health") == [post["id"]]
    assert api.browse_ids(olga, topic="Sport") == []
    assert api.browse_ids(olga) == [post["id"]]


def test_repeated_topic_is_stored_once(api, olga):
    assert api.post(olga, topics=["Tech", "Tech"])["topics"] == ["Tech"]
    assert api.rows("post_topics") == 1


def test_status_at_the_expiry_boundary(api, olga):
    post = api.post(olga, minutes=10)
    expiry = datetime.fromisoformat(post["expires_at"])
    for now, status in [(expiry - TICK, "Live"), (expiry, "Expired"), (expiry + TICK, "Expired")]:
        api.clock.now = now
        current = {**post, "status": status}
        other = "Live" if status == "Expired" else "Expired"
        assert api.read(olga, post["id"]) == current
        assert api.get(olga, "/posts", status=status) == [current]
        assert api.get(olga, "/posts", status=other) == []
        ranking = [current] if status == "Live" else []
        assert api.get(olga, "/topics/Tech/most-active") == ranking


def test_expiry_with_an_offset_is_converted_to_utc(api, olga):
    local = (api.clock.now + timedelta(minutes=10)).astimezone(timezone(timedelta(hours=5)))
    returned = datetime.fromisoformat(api.post(olga, expires_at=local.isoformat())["expires_at"])
    assert returned == local
    assert returned.utcoffset() == timedelta(0)


def test_author_comes_from_the_token_not_the_request(api, olga, nick):
    forged = {"id": 777, "author_id": nick.id, "author": {"id": nick.id}, "likes": 50,
              "created_at": "2001-01-01T00:00:00Z"}
    post = api.post(olga, **forged)
    assert post["author"] == {"id": olga.id, "email": olga.email}
    assert post["id"] != 777
    assert post["likes"] == 0
    assert datetime.fromisoformat(post["created_at"]) == api.clock.now


@pytest.mark.parametrize(
    "changes",
    [
        {"title": ""},
        {"title": " \t\n"},
        {"body": ""},
        {"body": "   "},
        {"topics": []},
        {"topics": ["Music"]},
        {"topics": ["tech"]},
        {"topics": ["Tech", "Music"]},
        {"topics": "Tech"},
        {"expires_at": "2030-01-01T12:20:00"},
        {"expires_at": "2030-01-02"},
        {"expires_at": "tomorrow"},
        {"expires_at": None},
        {"expires_at": "2030-01-01T11:59:59Z"},
        {"expires_at": "2030-01-01T12:00:00Z"},
        {"expires_at": "2030-01-01T13:00:00+05:00"},
    ],
    ids=["no-title", "space-title", "no-body", "space-body", "no-topics", "unknown-topic",
         "lowercase-topic", "one-bad-topic", "topics-not-a-list", "naive-expiry", "date-only",
         "text-expiry", "null-expiry", "past-expiry", "expiry-equals-creation",
         "offset-hides-past-expiry"],
)
def test_invalid_post_is_rejected_and_not_stored(api, olga, changes):
    response = api.client.post("/posts", json=api.payload(**changes), headers=olga.headers)
    assert response.status_code == 422
    assert response.json()["detail"]
    assert api.rows("posts") == api.rows("post_topics") == 0


def test_unix_number_expiry_has_no_explicit_timezone_and_is_rejected(api, olga):
    later = int((api.clock.now + timedelta(minutes=20)).timestamp())
    for value in (later, str(later)):
        response = api.client.post(
            "/posts", json=api.payload(expires_at=value), headers=olga.headers
        )
        assert response.status_code == 422
    assert api.rows("posts") == 0


@pytest.mark.parametrize("field", ["title", "body", "topics", "expires_at"])
def test_missing_post_field_is_rejected(api, olga, field):
    payload = api.payload()
    del payload[field]
    response = api.client.post("/posts", json=payload, headers=olga.headers)
    assert response.status_code == 422
    assert api.rows("posts") == 0


def test_expiry_one_microsecond_after_creation_is_accepted(api, olga):
    post = api.post(olga, expires_at=(api.clock.now + TICK).isoformat())
    assert post["status"] == "Live"


@pytest.mark.parametrize(
    "path",
    ["/posts?topic=Music", "/posts?topic=tech", "/posts?status=Old", "/posts?status=live",
     "/posts/abc", "/topics/Music/most-active"],
)
def test_invalid_filter_topic_or_id_is_rejected(api, olga, path):
    assert api.client.get(path, headers=olga.headers).status_code == 422


def test_missing_post_returns_404(api, olga):
    assert api.client.get("/posts/999", headers=olga.headers).status_code == 404
    assert api.try_react(olga, 999).status_code == 404
    assert api.try_comment(olga, 999).status_code == 404
    assert api.rows("reactions") == api.rows("comments") == 0


def test_post_id_too_large_for_sqlite_is_a_client_error(api, olga):
    response = api.client.get(f"/posts/{10**30}", headers=olga.headers)
    assert response.status_code in (404, 422)
