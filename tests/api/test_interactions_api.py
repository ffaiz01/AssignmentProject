from datetime import datetime, timedelta

import pytest

TICK = timedelta(microseconds=1)


def test_tc08_tc09_tc10_reaction_counts(api, olga, nick, mary, nestor):
    nicks, marys = api.post(nick)["id"], api.post(mary)["id"]
    steps = [
        (nick, marys, "like", 1, 0),
        (olga, marys, "like", 2, 0),
        (nestor, nicks, "like", 1, 0),
        (nestor, marys, "dislike", 2, 1),
    ]
    for user, post_id, value, likes, dislikes in steps:
        assert api.react(user, post_id, value) == {
            "post_id": post_id, "value": value, "likes": likes, "dislikes": dislikes
        }

    counts = {p["id"]: (p["likes"], p["dislikes"]) for p in api.get(olga, "/posts", topic="Tech")}
    assert counts == {marys: (2, 1), nicks: (1, 0)}


@pytest.mark.parametrize("value", ["like", "dislike"])
def test_tc11_mary_cannot_react_to_her_own_post(api, mary, value):
    post = api.post(mary)
    assert api.try_react(mary, post["id"], value).status_code == 403
    assert api.read(mary, post["id"]) == post
    assert api.rows("reactions") == 0


def test_tc12_tc13_comments_and_counts_when_browsing(api, olga, nick, mary):
    post = api.post(mary)
    api.react(olga, post["id"])
    api.react(nick, post["id"], "dislike")
    sent = []
    for user, text in [(nick, "Nick 1"), (olga, "Olga 1"), (nick, "Nick 2"), (olga, "Olga 2")]:
        api.clock.advance(seconds=1)
        comment = api.comment(user, post["id"], text)
        assert set(comment) == {"id", "author", "body", "created_at"}
        assert comment["author"] == {"id": user.id, "email": user.email}
        assert comment["body"] == text
        assert datetime.fromisoformat(comment["created_at"]) == api.clock.now
        sent.append(comment)

    (browsed,) = api.get(mary, "/posts", topic="Tech")
    assert (browsed["likes"], browsed["dislikes"]) == (1, 1)
    assert sorted(browsed["comments"], key=lambda comment: comment["id"]) == sent
    assert api.read(mary, post["id"]) == browsed


def test_tc16_mary_comments_on_nestors_live_health_post(api, mary, nestor):
    post = api.post(nestor, topics=["Health"])
    comment = api.comment(mary, post["id"], "Good advice")
    assert comment["author"]["id"] == mary.id
    assert api.read(nestor, post["id"])["comments"] == [comment]


def test_tc17_mary_cannot_react_after_expiry(api, mary, nestor):
    post = api.post(nestor, topics=["Health"], minutes=5)
    api.clock.advance(minutes=5)
    assert api.try_react(mary, post["id"], "dislike").status_code == 409
    assert api.read(mary, post["id"]) == {**post, "status": "Expired"}
    assert api.rows("reactions") == 0


def test_expired_post_rejects_comments_and_repeated_or_switched_reactions(api, mary, nestor):
    post = api.post(nestor, minutes=5)
    api.react(mary, post["id"])
    api.clock.advance(minutes=5)
    before = api.read(mary, post["id"])
    assert api.try_react(mary, post["id"], "like").status_code == 409
    assert api.try_react(mary, post["id"], "dislike").status_code == 409
    assert api.try_comment(mary, post["id"]).status_code == 409
    assert api.try_comment(nestor, post["id"]).status_code == 409
    assert api.read(mary, post["id"]) == before
    assert (before["likes"], before["dislikes"], before["comments"]) == (1, 0, [])


def test_interactions_at_the_expiry_boundary(api, mary, nestor):
    post = api.post(nestor, minutes=10)
    expiry = datetime.fromisoformat(post["expires_at"])
    api.clock.now = expiry - TICK
    assert api.try_react(mary, post["id"]).status_code == 200
    assert api.try_comment(mary, post["id"]).status_code == 201
    for now in (expiry, expiry + TICK):
        api.clock.now = now
        assert api.try_react(mary, post["id"], "dislike").status_code == 409
        assert api.try_comment(mary, post["id"]).status_code == 409
    stored = api.read(mary, post["id"])
    assert (stored["likes"], stored["dislikes"], len(stored["comments"])) == (1, 0, 1)


def test_checks_run_in_order_404_then_409_then_403(api, mary):
    post_id = api.post(mary, minutes=5)["id"]
    assert api.try_react(mary, post_id + 1).status_code == 404
    assert api.try_react(mary, post_id).status_code == 403
    api.clock.advance(minutes=5)
    assert api.try_react(mary, post_id).status_code == 409


@pytest.mark.parametrize("value, counts", [("like", (1, 0)), ("dislike", (0, 1))])
def test_repeated_reaction_counts_once(api, olga, mary, value, counts):
    post_id = api.post(mary)["id"]
    first = api.react(olga, post_id, value)
    assert api.react(olga, post_id, value) == first
    assert (first["likes"], first["dislikes"]) == counts
    assert api.rows("reactions") == 1


def test_switched_reaction_replaces_the_previous_one(api, olga, nick, mary):
    post_id = api.post(mary)["id"]
    api.react(nick, post_id, "like")
    for value, counts in [("like", (2, 0)), ("dislike", (1, 1)), ("like", (2, 0))]:
        result = api.react(olga, post_id, value)
        assert result["value"] == value
        assert (result["likes"], result["dislikes"]) == counts
        stored = api.read(olga, post_id)
        assert (stored["likes"], stored["dislikes"]) == counts
    assert api.rows("reactions") == 2


def test_author_can_comment_on_own_live_post(api, mary):
    post_id = api.post(mary)["id"]
    comment = api.comment(mary, post_id, "More detail")
    assert api.read(mary, post_id)["comments"] == [comment]


def test_comment_and_reaction_user_come_from_the_token(api, olga, nick, mary):
    post_id = api.post(mary)["id"]
    forged = {"author_id": nick.id, "user_id": nick.id}
    comment = api.client.post(
        f"/posts/{post_id}/comments", json={"body": "Hi", **forged}, headers=olga.headers
    )
    assert comment.status_code == 201
    assert comment.json()["author"]["id"] == olga.id
    reaction = api.client.put(
        f"/posts/{post_id}/reaction", json={"value": "like", **forged}, headers=olga.headers
    )
    assert reaction.status_code == 200
    assert api.react(nick, post_id)["likes"] == 2  # Nick had not reacted yet


@pytest.mark.parametrize(
    "body", [{"body": ""}, {"body": " \t\n"}, {"body": None}, {}],
    ids=["empty", "whitespace", "null", "missing"],
)
def test_empty_comment_is_rejected(api, olga, mary, body):
    post_id = api.post(mary)["id"]
    response = api.client.post(f"/posts/{post_id}/comments", json=body, headers=olga.headers)
    assert response.status_code == 422
    assert api.rows("comments") == 0


@pytest.mark.parametrize(
    "body", [{"value": "love"}, {"value": "Like"}, {"value": None}, {}],
    ids=["unknown", "wrong-case", "null", "missing"],
)
def test_invalid_reaction_is_rejected(api, olga, mary, body):
    post_id = api.post(mary)["id"]
    response = api.client.put(f"/posts/{post_id}/reaction", json=body, headers=olga.headers)
    assert response.status_code == 422
    assert api.rows("reactions") == 0
