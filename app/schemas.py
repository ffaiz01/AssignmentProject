from datetime import datetime, timezone
from enum import Enum
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)


class Topic(str, Enum):
    POLITICS = "Politics"
    HEALTH = "Health"
    SPORT = "Sport"
    TECH = "Tech"


class Status(str, Enum):
    LIVE = "Live"
    EXPIRED = "Expired"


class ReactionValue(str, Enum):
    LIKE = "like"
    DISLIKE = "dislike"


def _reject_unix_time(value: object) -> object:
    # Pydantic would read a bare number as Unix time, which states no timezone.
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or value.strip().lstrip("+-").replace(".", "", 1).isdigit():
        raise ValueError("timestamp must be ISO 8601 text with a timezone")
    return value


def _to_utc(value: datetime) -> datetime:
    try:
        return value.astimezone(timezone.utc)
    except OverflowError as error:
        raise ValueError("timestamp is out of range") from error


Email = Annotated[EmailStr, AfterValidator(str.lower)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)]
UTCTimestamp = Annotated[
    AwareDatetime, BeforeValidator(_reject_unix_time), AfterValidator(_to_utc)
]


class UserCreate(BaseModel):
    email: Email
    password: str = Field(min_length=8, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"email": "olga@example.com", "password": "example-test-password"}
        }
    )


class LoginRequest(BaseModel):
    email: Email
    password: str = Field(max_length=128)


class PostCreate(BaseModel):
    title: Title
    body: Text
    topics: list[Topic] = Field(min_length=1)
    expires_at: UTCTimestamp

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Cloud computing discussion",
                "body": "What are the advantages of containers?",
                "topics": ["Tech"],
                "expires_at": "2027-06-01T12:00:00Z",
            }
        }
    )


class ReactionRequest(BaseModel):
    value: ReactionValue


class CommentCreate(BaseModel):
    body: Text


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author: UserPublic
    body: str
    created_at: datetime


class PostResponse(BaseModel):
    id: int
    author: UserPublic
    title: str
    body: str
    topics: list[Topic]
    created_at: datetime
    expires_at: datetime
    status: Status
    likes: int
    dislikes: int
    comments: list[CommentResponse]


class ReactionResponse(BaseModel):
    post_id: int
    value: ReactionValue
    likes: int
    dislikes: int


class HealthResponse(BaseModel):
    status: str
    version: str
