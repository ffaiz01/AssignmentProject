from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app import rules

NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
TICK = timedelta(microseconds=1)


def make_post(id, likes=0, dislikes=0, age=0):
    return SimpleNamespace(
        id=id, likes=likes, dislikes=dislikes, created_at=NOW - timedelta(minutes=age)
    )


@pytest.mark.parametrize(
    "now, expired, status",
    [(NOW - TICK, False, "Live"), (NOW, True, "Expired"), (NOW + TICK, True, "Expired")],
    ids=["just-before", "exactly-at", "just-after"],
)
def test_expiry_boundary(now, expired, status):
    assert rules.is_expired(NOW, now) is expired
    assert rules.post_status(NOW, now) == status


def test_expiry_compares_instants_across_timezones():
    same_instant = NOW.astimezone(timezone(timedelta(hours=5)))
    assert rules.is_expired(same_instant, NOW) is True
    assert rules.is_expired(same_instant, NOW - TICK) is False


@pytest.mark.parametrize(
    "values, expected",
    [
        ([], (0, 0)),
        (["like"], (1, 0)),
        (["dislike"], (0, 1)),
        (["like", "dislike", "like"], (2, 1)),
    ],
)
def test_count_reactions(values, expected):
    assert tuple(rules.count_reactions(values)) == expected


def test_count_reactions_accepts_a_generator():
    assert tuple(rules.count_reactions(v for v in ["like", "dislike", "dislike"])) == (1, 2)


def test_interaction_allowed_until_expiry():
    rules.check_can_interact(NOW, NOW - TICK)
    with pytest.raises(rules.PostExpiredError):
        rules.check_can_interact(NOW, NOW)


def test_other_user_can_react_to_live_post():
    rules.check_can_react(author_id=1, user_id=2, expires_at=NOW, now=NOW - TICK)


def test_author_cannot_react_to_own_live_post():
    with pytest.raises(rules.SelfReactionError):
        rules.check_can_react(author_id=1, user_id=1, expires_at=NOW, now=NOW - TICK)


@pytest.mark.parametrize("user_id", [1, 2], ids=["author", "other-user"])
def test_expiry_is_checked_before_self_reaction(user_id):
    with pytest.raises(rules.PostExpiredError):
        rules.check_can_react(author_id=1, user_id=user_id, expires_at=NOW, now=NOW)


def winner(posts):
    """The winner must not depend on input order."""
    forward, backward = rules.most_active(posts), rules.most_active(posts[::-1])
    assert forward is backward
    return forward.id


def test_most_active_of_nothing_is_none():
    assert rules.most_active([]) is None


def test_most_active_can_have_zero_reactions():
    assert winner([make_post(1)]) == 1


def test_most_active_adds_likes_and_dislikes():
    assert winner([make_post(1, likes=2), make_post(2, likes=1, dislikes=2, age=5)]) == 2


def test_most_active_tie_goes_to_newest():
    assert winner([make_post(1, likes=1, age=9), make_post(2, dislikes=1, age=1)]) == 2


def test_most_active_full_tie_goes_to_lowest_id():
    assert winner([make_post(3, likes=1), make_post(2, dislikes=1), make_post(7, likes=1)]) == 2
