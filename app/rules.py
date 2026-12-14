"""Piazza business rules, free of HTTP and database code."""
from collections.abc import Iterable
from datetime import datetime


class PostExpiredError(Exception):
    """The post no longer accepts interactions."""


class SelfReactionError(Exception):
    """Authors cannot react to their own posts."""


def is_expired(expires_at: datetime, now: datetime) -> bool:
    return now >= expires_at


def post_status(expires_at: datetime, now: datetime) -> str:
    return "Expired" if is_expired(expires_at, now) else "Live"


def count_reactions(values: Iterable[str]) -> tuple[int, int]:
    values = list(values)
    return values.count("like"), values.count("dislike")


def check_can_interact(expires_at: datetime, now: datetime) -> None:
    if is_expired(expires_at, now):
        raise PostExpiredError


def check_can_react(author_id: int, user_id: int, expires_at: datetime, now: datetime) -> None:
    # Expiry is checked first, so an author gets the expiry error on an expired post.
    check_can_interact(expires_at, now)
    if author_id == user_id:
        raise SelfReactionError


def most_active(posts: Iterable):
    """Highest likes + dislikes, then newest, then lowest id."""
    return max(
        posts,
        key=lambda post: (post.likes + post.dislikes, post.created_at, -post.id),
        default=None,
    )
