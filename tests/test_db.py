# tests/db_test.py
import pytest
from sqlalchemy.exc import IntegrityError

from app.models import User, Property, Role
from app.auth import hash_password


def test_create_user_and_property(db_session):
    hashed_password = hash_password("CasterlyRock")
    user = User(email="testtest64@example.com", hashed_password=hashed_password, role=Role.user)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.role == Role.user

    prop = Property(address="4 Front Street", postcode="SA72 6YP", city="Pembroke Dock", num_rooms=3, created_by_id=user.id)
    db_session.add(prop)
    db_session.commit()
    db_session.refresh(prop)

    assert prop.created_by.email == "testtest64@example.com"


def test_duplicate_email_rejected(db_session):
    hashed_password = hash_password("StormsEnd")
    db_session.add(User(email="duplicate@example.com", hashed_password=hashed_password, role=Role.user))
    db_session.commit()

    db_session.add(User(email="duplicate@example.com", hashed_password="x", role=Role.user))
    with pytest.raises(IntegrityError):
        db_session.commit()