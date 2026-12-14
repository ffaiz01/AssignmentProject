from datetime import datetime, timedelta

import jwt
from pwdlib import PasswordHash

ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30
MIN_SECRET_LENGTH = 32

_password_hash = PasswordHash.recommended()
# Verified when the email is unknown, so both login failures take similar time.
DUMMY_HASH = _password_hash.hash("unused-dummy-password")


class TokenError(Exception):
    """The access token is malformed, forged or expired."""


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hash.verify(password, password_hash)


def create_access_token(user_id: int, secret: str, now: datetime) -> str:
    expires = now + timedelta(minutes=ACCESS_TOKEN_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": int(expires.timestamp())}, secret, algorithm=ALGORITHM
    )


def decode_access_token(token: str, secret: str, now: datetime) -> int:
    try:
        # exp is compared below using the application clock.
        payload = jwt.decode(
            token,
            secret,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"], "verify_exp": False},
        )
        if now.timestamp() >= int(payload["exp"]):
            raise TokenError("Token expired")
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError) as error:
        raise TokenError("Invalid token") from error
