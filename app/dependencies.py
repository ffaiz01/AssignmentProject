from datetime import datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.models import User
from app.security import TokenError, decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_db(request: Request):
    with request.app.state.sessions() as session:
        yield session


def get_now(request: Request) -> datetime:
    """One timestamp per request, so every rule in it sees the same time."""
    return request.app.state.clock()


Database = Annotated[Session, Depends(get_db)]
Now = Annotated[datetime, Depends(get_now)]


def get_current_user(
    request: Request,
    db: Database,
    now: Now,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    unauthorised = HTTPException(
        status_code=401,
        detail="Missing, invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorised
    try:
        user_id = decode_access_token(credentials.credentials, request.app.state.jwt_secret, now)
    except TokenError:
        raise unauthorised from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorised
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
