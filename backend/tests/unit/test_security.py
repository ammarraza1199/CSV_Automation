"""
Unit tests for security utilities.
"""
import pytest
from datetime import timedelta

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


def test_hash_and_verify_password():
    password = "SecurePass123!"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)


def test_wrong_password_fails():
    hashed = hash_password("correct")
    assert not verify_password("wrong", hashed)


def test_create_and_decode_access_token():
    token = create_access_token("user-123")
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token():
    token = create_refresh_token("user-456")
    payload = decode_token(token)
    assert payload["sub"] == "user-456"
    assert payload["type"] == "refresh"


def test_token_has_expiry():
    token = create_access_token("user-789")
    payload = decode_token(token)
    assert "exp" in payload
    assert "iat" in payload


def test_access_token_not_same_as_refresh_token():
    access = create_access_token("user-abc")
    refresh = create_refresh_token("user-abc")
    assert access != refresh


def test_decode_invalid_token():
    from jose import JWTError
    with pytest.raises(JWTError):
        decode_token("this-is-not-a-valid-token")
