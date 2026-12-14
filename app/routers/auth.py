from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import Database, Now
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserCreate, UserPublic
from app.security import DUMMY_HASH, create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=201)
def register(details: UserCreate, db: Database):
    user = User(email=details.email, password_hash=hash_password(details.password))
    db.add(user)
    try:
        # The unique constraint also covers two simultaneous registrations.
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from None
    return user


@router.post("/login", response_model=TokenResponse)
def login(details: LoginRequest, request: Request, db: Database, now: Now):
    user = db.scalar(select(User).where(User.email == details.email))
    matches = verify_password(details.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not matches:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(user.id, request.app.state.jwt_secret, now)
    return TokenResponse(access_token=token)
