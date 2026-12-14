from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session, joinedload, selectinload

from app import rules
from app.dependencies import CurrentUser, Database, Now
from app.models import Comment, Post, PostTopic, Reaction
from app.schemas import (
    CommentCreate,
    CommentResponse,
    PostCreate,
    PostResponse,
    ReactionRequest,
    ReactionResponse,
    Status,
    Topic,
    UserPublic,
)

router = APIRouter(tags=["posts"])

LOAD_DETAILS = (
    joinedload(Post.author),
    selectinload(Post.topic_links),
    selectinload(Post.reactions),
    selectinload(Post.comments).joinedload(Comment.author),
)


def to_response(post: Post, now: datetime) -> PostResponse:
    return PostResponse(
        id=post.id,
        author=UserPublic.model_validate(post.author),
        title=post.title,
        body=post.body,
        topics=post.topics,
        created_at=post.created_at,
        expires_at=post.expires_at,
        status=rules.post_status(post.expires_at, now),
        likes=post.likes,
        dislikes=post.dislikes,
        comments=[CommentResponse.model_validate(comment) for comment in post.comments],
    )


def find_posts(db: Session, now: datetime, topic: Topic | None, status: Status | None) -> list[Post]:
    query = select(Post).options(*LOAD_DETAILS).order_by(Post.created_at.desc(), Post.id.desc())
    if topic is not None:
        query = query.where(Post.topic_links.any(PostTopic.topic == topic.value))
    if status is Status.LIVE:
        query = query.where(Post.expires_at > now)
    elif status is Status.EXPIRED:
        query = query.where(Post.expires_at <= now)
    return list(db.scalars(query))


def get_post_or_404(db: Session, post_id: int) -> Post:
    # SQLite integers are 64-bit, so a larger id cannot exist.
    post = db.get(Post, post_id, options=LOAD_DETAILS) if abs(post_id) < 2**63 else None
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.post("/posts", response_model=PostResponse, status_code=201)
def create_post(details: PostCreate, db: Database, user: CurrentUser, now: Now):
    if rules.is_expired(details.expires_at, now):
        raise HTTPException(status_code=422, detail="expires_at must be later than the creation time")
    post = Post(
        author=user,
        title=details.title,
        body=details.body,
        created_at=now,
        expires_at=details.expires_at,
        topic_links=[PostTopic(topic=name) for name in sorted({t.value for t in details.topics})],
    )
    db.add(post)
    db.commit()
    return to_response(post, now)


@router.get("/posts", response_model=list[PostResponse])
def browse_posts(
    db: Database,
    user: CurrentUser,
    now: Now,
    topic: Topic | None = None,
    status: Status | None = None,
):
    return [to_response(post, now) for post in find_posts(db, now, topic, status)]


@router.get("/posts/{post_id}", response_model=PostResponse)
def read_post(post_id: int, db: Database, user: CurrentUser, now: Now):
    return to_response(get_post_or_404(db, post_id), now)


@router.put("/posts/{post_id}/reaction", response_model=ReactionResponse)
def set_reaction(
    post_id: int, details: ReactionRequest, db: Database, user: CurrentUser, now: Now
):
    post = get_post_or_404(db, post_id)
    try:
        rules.check_can_react(post.author_id, user.id, post.expires_at, now)
    except rules.PostExpiredError:
        raise HTTPException(status_code=409, detail="Post has expired") from None
    except rules.SelfReactionError:
        raise HTTPException(status_code=403, detail="You cannot react to your own post") from None

    # A single upsert keeps one row per user even if requests arrive together.
    statement = insert(Reaction).values(
        post_id=post.id, user_id=user.id, value=details.value.value
    )
    db.execute(
        statement.on_conflict_do_update(
            index_elements=["post_id", "user_id"], set_={"value": statement.excluded.value}
        )
    )
    db.commit()
    db.refresh(post, ["reactions"])
    return ReactionResponse(
        post_id=post.id, value=details.value, likes=post.likes, dislikes=post.dislikes
    )


@router.post("/posts/{post_id}/comments", response_model=CommentResponse, status_code=201)
def add_comment(post_id: int, details: CommentCreate, db: Database, user: CurrentUser, now: Now):
    post = get_post_or_404(db, post_id)
    try:
        rules.check_can_interact(post.expires_at, now)
    except rules.PostExpiredError:
        raise HTTPException(status_code=409, detail="Post has expired") from None
    comment = Comment(post_id=post.id, author=user, body=details.body, created_at=now)
    db.add(comment)
    db.commit()
    return comment


@router.get("/topics/{topic}/most-active", response_model=list[PostResponse])
def most_active_post(topic: Topic, db: Database, user: CurrentUser, now: Now):
    winner = rules.most_active(find_posts(db, now, topic, Status.LIVE))
    return [] if winner is None else [to_response(winner, now)]
