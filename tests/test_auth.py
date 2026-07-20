import pytest

from app.auth import hash_password, verify_password, create_access_token
from app.config import settings
from app.models import User, Role

from jose import jwt, ExpiredSignatureError, JWTError



def test_create_access_token():
    token = create_access_token("testtest64@example.com")
    payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    assert payload["sub"] == "testtest64@example.com"


def test_expired_token_rejected():
    token = create_access_token("testtest64@example.com", expiring_minutes=-1)

    with pytest.raises(ExpiredSignatureError):
        jwt.decode(token, settings.secret_key, algorithms=["HS256"])

def test_token_with_wrong_secret_rejected():
    token = create_access_token("testtest64@example.com")
    with pytest.raises(JWTError):
        jwt.decode(token, "Highgarden", algorithms=["HS256"])

def test_password_hash_and_verify():
    hashed = hash_password("KingsLanding")
    assert hashed != "KingsLanding"
    assert verify_password("KingsLanding", hashed) is True
    assert verify_password("Winterfell", hashed) is False

