from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app import security

SECRET = "unit-test-secret-not-for-deployment-123456789"
OTHER_SECRET = "another-unit-test-secret-not-for-deployment-99"
NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
FAR_FUTURE = 4102444800  # 2100-01-01


def test_password_is_hashed_and_verified():
    hashed = security.hash_password("example-test-password")
    assert "example-test-password" not in hashed
    assert security.verify_password("example-test-password", hashed) is True
    assert security.verify_password("wrong-password", hashed) is False


def test_same_password_gets_a_different_hash_each_time():
    assert security.hash_password("same-password") != security.hash_password("same-password")


def test_token_round_trip_and_claims():
    token = security.create_access_token(42, SECRET, NOW)
    claims = jwt.decode(token, SECRET, algorithms=["HS256"], options={"verify_exp": False})
    assert security.ACCESS_TOKEN_MINUTES == 30
    assert claims["sub"] == "42"
    assert claims["exp"] == (NOW + timedelta(minutes=30)).timestamp()
    assert security.decode_access_token(token, SECRET, NOW) == 42


def test_token_expires_by_the_supplied_clock():
    token = security.create_access_token(42, SECRET, NOW)
    expiry = NOW + timedelta(minutes=30)
    assert security.decode_access_token(token, SECRET, expiry - timedelta(seconds=1)) == 42
    for late in (expiry, expiry + timedelta(seconds=1)):
        with pytest.raises(security.TokenError):
            security.decode_access_token(token, SECRET, late)


def test_token_with_wrong_signature_is_rejected():
    token = security.create_access_token(42, OTHER_SECRET, NOW)
    with pytest.raises(security.TokenError):
        security.decode_access_token(token, SECRET, NOW)


@pytest.mark.parametrize("token", ["", "garbage", "a.b.c"])
def test_malformed_token_is_rejected(token):
    with pytest.raises(security.TokenError):
        security.decode_access_token(token, SECRET, NOW)


@pytest.mark.parametrize(
    "claims",
    [{"sub": "42"}, {"exp": FAR_FUTURE}, {"sub": "olga", "exp": FAR_FUTURE}],
    ids=["no-exp", "no-sub", "non-numeric-sub"],
)
def test_token_with_bad_claims_is_rejected(claims):
    token = jwt.encode(claims, SECRET, algorithm="HS256")
    with pytest.raises(security.TokenError):
        security.decode_access_token(token, SECRET, NOW)


def test_unsigned_token_is_rejected():
    token = jwt.encode({"sub": "42", "exp": FAR_FUTURE}, None, algorithm="none")
    with pytest.raises(security.TokenError):
        security.decode_access_token(token, SECRET, NOW)
