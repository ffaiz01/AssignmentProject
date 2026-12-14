import pytest


def most_active(api, user, topic="Tech"):
    return api.get(user, f"/topics/{topic}/most-active")


def test_tc20_marys_post_is_the_most_active_tech_post(api, olga, nick, mary, nestor):
    marys, nicks = api.post(mary)["id"], api.post(nick)["id"]
    api.clock.advance(minutes=1)
    api.post(olga)  # newest, so Mary can only win on reactions
    health = api.post(nestor, topics=["Health"], minutes=5)["id"]
    for user in (olga, nick):
        api.react(user, marys)
    api.react(nestor, marys, "dislike")
    api.react(nestor, nicks)
    api.clock.advance(minutes=5)  # the Health post expires, the Tech posts do not
    assert api.read(olga, health)["status"] == "Expired"
    assert len(api.browse_ids(olga, topic="Tech", status="Live")) == 3

    result = most_active(api, olga)
    assert result == [api.read(olga, marys)]
    assert result[0]["status"] == "Live"
    assert (result[0]["likes"], result[0]["dislikes"]) == (2, 1)


def test_empty_ranking_without_posts_in_the_topic(api, olga):
    api.post(olga, topics=["Health"])
    assert most_active(api, olga) == []


def test_empty_ranking_when_every_post_has_expired(api, olga, nick):
    api.react(nick, api.post(olga, minutes=5)["id"])
    api.clock.advance(minutes=5)
    assert most_active(api, olga) == []


def test_live_post_without_reactions_beats_a_busier_expired_post(api, olga, nick):
    api.react(nick, api.post(olga, minutes=5)["id"])
    quiet = api.post(olga)
    api.clock.advance(minutes=5)
    assert most_active(api, olga) == [quiet]


@pytest.mark.parametrize("value", ["like", "dislike"])
def test_either_reaction_beats_a_newer_post(api, olga, nick, value):
    older = api.post(olga)["id"]
    api.clock.advance(minutes=1)
    api.post(olga)
    api.react(nick, older, value)
    assert [post["id"] for post in most_active(api, olga)] == [older]


def test_ranking_tie_goes_to_the_newest_post(api, olga, nick):
    older = api.post(olga)["id"]
    api.clock.advance(minutes=1)
    newer = api.post(olga)["id"]
    api.react(nick, older, "like")
    api.react(nick, newer, "dislike")
    assert [post["id"] for post in most_active(api, olga)] == [newer]


def test_ranking_full_tie_goes_to_the_lowest_id(api, olga):
    ids = [api.post(olga)["id"] for _ in range(3)]  # the clock does not move
    assert [post["id"] for post in most_active(api, olga)] == [min(ids)]


def test_comments_do_not_affect_the_ranking(api, olga, nick):
    discussed = api.post(olga)["id"]
    api.clock.advance(minutes=1)
    newer = api.post(olga)["id"]
    for _ in range(3):
        api.comment(nick, discussed)
    assert [post["id"] for post in most_active(api, olga)] == [newer]


def test_multi_topic_post_is_ranked_in_each_topic(api, olga):
    post = api.post(olga, topics=["Tech", "Politics"])
    assert most_active(api, olga, "Tech") == most_active(api, olga, "Politics") == [post]
    assert most_active(api, olga, "Sport") == []
